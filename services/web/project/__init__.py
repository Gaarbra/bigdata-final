import html
import os
from datetime import datetime

import sqlalchemy
from flask import Flask, redirect, render_template, request, session
from markupsafe import Markup
from sqlalchemy import text
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev")
engine = sqlalchemy.create_engine(os.getenv("DATABASE_URL"))


def page():
    p = request.args.get("page", "1")
    return max(int(p), 1) if p.isdigit() else 1


@app.route("/")
def root():
    # keyset pagination: "older" = rows strictly before the last row shown,
    # (created_at, id_tweets) so ties on the timestamp are never skipped or repeated;
    # {where} is one of two fixed strings, user values are always bound params
    c, i = request.args.get("c", ""), request.args.get("i", "")
    try:
        after = (datetime.fromisoformat(c), int(i))
    except ValueError:
        after = None
    sql = """
        SELECT t.id_tweets, coalesce(u.screen_name, t.id_users::text) AS author,
               t.created_at, t.text
        FROM tweets t LEFT JOIN users u USING (id_users)
        {where}
        ORDER BY t.created_at DESC, t.id_tweets DESC
        LIMIT 20
    """
    with engine.connect() as conn:
        if after:
            rows = conn.execute(text(sql.format(
                where="WHERE (t.created_at, t.id_tweets) < (:c, :i)")),
                {"c": after[0], "i": after[1]}).fetchall()
        else:
            rows = conn.execute(text(sql.format(where=""))).fetchall()
    return render_template("messages.html", rows=rows, q=None,
                           keyset=after is not None, page=1)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u, p = request.form["username"], request.form["password"]
        with engine.connect() as conn:
            row = conn.execute(text("""
                SELECT id_users, password
                FROM users JOIN credentials USING (id_users)
                WHERE screen_name = :u
            """), {"u": u}).fetchone()
        if row and check_password_hash(row.password, p):
            session["id_users"], session["username"] = row.id_users, u
            return redirect("/")
        error = "Incorrect username or password."
    return render_template("form.html", title="Login", error=error,
                           fields=[("username", "text"), ("password", "password")])


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


@app.route("/create_account", methods=["GET", "POST"])
def create_account():
    error = None
    if request.method == "POST":
        u, p, p2 = (request.form[k] for k in ("username", "password", "password2"))
        if not u or not p:
            error = "Username and password are required."
        elif p != p2:
            error = "Passwords do not match."
        else:
            try:
                with engine.begin() as conn:
                    uid = conn.execute(text("""
                        INSERT INTO users (screen_name, created_at)
                        VALUES (:u, now()) RETURNING id_users
                    """), {"u": u}).scalar()
                    conn.execute(text("""
                        INSERT INTO credentials (id_users, password) VALUES (:id, :pw)
                    """), {"id": uid, "pw": generate_password_hash(p)})
                session["id_users"], session["username"] = uid, u
                return redirect("/")
            except sqlalchemy.exc.IntegrityError:
                error = "That username already exists."
    return render_template("form.html", title="Create Account", error=error,
                           fields=[("username", "text"), ("password", "password"),
                                   ("password2", "password")])


@app.route("/create_message", methods=["GET", "POST"])
def create_message():
    if "id_users" not in session:
        return redirect("/login")
    if request.method == "POST" and request.form["message"].strip():
        with engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO tweets (id_users, text, created_at) VALUES (:id, :m, now())
            """), {"id": session["id_users"], "m": request.form["message"]})
        return redirect("/")
    return render_template("form.html", title="New Message", error=None,
                           fields=[("message", "text")])


@app.route("/search")
def search():
    q = request.args.get("q", "").strip()
    rows, suggestion = [], None
    if q:
        with engine.connect() as conn:
            # RUM index finds + ranks one page; ts_headline only runs on those 20 rows
            result = conn.execute(text("""
                SELECT author, created_at,
                       ts_headline('english', text, query,
                                   'StartSel=[[[, StopSel=]]], HighlightAll=true') AS text
                FROM (
                    SELECT coalesce(u.screen_name, t.id_users::text) AS author,
                           t.created_at, t.text, query, t.tsv <=> query AS rank
                    FROM tweets t LEFT JOIN users u USING (id_users),
                         websearch_to_tsquery('english', :q) query
                    WHERE t.tsv @@ query
                    ORDER BY t.tsv <=> query
                    LIMIT 20 OFFSET :off
                ) p
                ORDER BY rank
            """), {"q": q, "off": (page() - 1) * 20})
            # escape tweet html first, then add our <mark> tags
            rows = [{"author": r.author, "created_at": r.created_at,
                     "text": Markup(html.escape(r.text).replace("[[[", "<mark>")
                                    .replace("]]]", "</mark>"))} for r in result]
            # closest dictionary word for each search word (pg_trgm), one query
            fixed = conn.execute(text("""
                SELECT string_agg(coalesce(s.word, w), ' ' ORDER BY n)
                FROM unnest(regexp_split_to_array(lower(:q), '\\s+')) WITH ORDINALITY AS x(w, n)
                LEFT JOIN LATERAL (
                    SELECT word FROM words WHERE word % w
                    ORDER BY similarity(word, w) DESC LIMIT 1
                ) s ON true
            """), {"q": q}).scalar()
            if fixed != " ".join(q.lower().split()):
                suggestion = fixed
    return render_template("messages.html", rows=rows, page=page(), q=q,
                           suggestion=suggestion)
