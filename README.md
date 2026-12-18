# CSCI 143 Final Project: Twitter Clone

![build](https://github.com/Gaarbra/bigdata-final/actions/workflows/dev-build.yml/badge.svg)

A simple Twitter clone. You can read tweets, search them, make an account, log in, and post your own messages.

It uses three tools, each running in its own Docker container:

- **Flask** (Python) runs the website
- **PostgreSQL** stores the users and tweets
- **nginx** sits in front of Flask in production and passes visitors' requests to it

Docker Compose starts all of them together. There are two setups:

- **Development** (`docker-compose.yml`): Flask's built-in server, so code changes show up right away
- **Production** (`docker-compose.prod.yml`): Gunicorn behind nginx, and only nginx is open to the outside

## Setup

Clone the repo, then create the two secret files that are kept out of git.

`.env.prod.db` (database login):

```
POSTGRES_USER=postgres
POSTGRES_PASSWORD={your password}
```

`.env.prod` (app settings):

```
FLASK_APP=project/__init__.py
FLASK_DEBUG=0
DATABASE_URL=postgresql+psycopg2://postgres:{your password}@postgres:5432/postgres
SQL_HOST=postgres
SQL_PORT=5432
DATABASE=postgres
APP_FOLDER=/home/app/web
SECRET_KEY={any random string}
```

`.env.dev` is already in the repo.

The database tables and indexes are in `services/postgres/schema.sql`. They load automatically the first time the database starts.

## Running it

### Development

```
$ docker compose up -d --build
```

The site runs at `http://localhost:15472`.

### Loading data

With the development setup running, load the tweets one file at a time:

```
$ ./load_data.sh data/*.zip
```

This also builds the word list used for spelling suggestions.

### Production

Development and production share the same database, so load the data first, then switch:

```
$ docker compose down
$ docker compose -f docker-compose.prod.yml up -d --build
```

The site runs at `http://localhost:15473`.

## Pages

- `/` shows the 20 newest messages, with links to older ones
- `/login`, `/logout`, `/create_account` handle accounts
- `/create_message` posts a new message (you must be logged in)
- `/search` searches all messages, ranks the best matches first, highlights the matching words, and suggests spellings for typos

## Shutting down

```
$ docker compose down
```

Add `-f docker-compose.prod.yml` to stop production instead. Adding `-v` also deletes the database, so only do that if you want to start over.
