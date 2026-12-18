\set ON_ERROR_STOP on
CREATE EXTENSION postgis;
CREATE EXTENSION rum;
CREATE EXTENSION pg_trgm;

BEGIN;

-- new accounts/messages get ids far above real twitter ids
CREATE SEQUENCE users_seq START 5000000000000000000;
CREATE SEQUENCE tweets_seq START 5000000000000000000;

CREATE TABLE users (
    id_users BIGINT PRIMARY KEY DEFAULT nextval('users_seq'),
    created_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ,
    urls TEXT,
    friends_count INTEGER,
    listed_count INTEGER,
    favourites_count INTEGER,
    statuses_count INTEGER,
    protected BOOLEAN,
    verified BOOLEAN,
    screen_name TEXT UNIQUE,
    name TEXT,
    location TEXT,
    description TEXT,
    withheld_in_countries VARCHAR(2)[]
);

CREATE TABLE credentials (
    id_users BIGINT PRIMARY KEY REFERENCES users(id_users),
    password TEXT NOT NULL
);

CREATE TABLE tweets (
    id_tweets BIGINT PRIMARY KEY DEFAULT nextval('tweets_seq'),
    id_users BIGINT,
    created_at TIMESTAMPTZ DEFAULT now(),
    in_reply_to_status_id BIGINT,
    in_reply_to_user_id BIGINT,
    quoted_status_id BIGINT,
    retweet_count SMALLINT,
    favorite_count SMALLINT,
    quote_count SMALLINT,
    withheld_copyright BOOLEAN,
    withheld_in_countries VARCHAR(2)[],
    source TEXT,
    text TEXT,
    country_code VARCHAR(2),
    state_code VARCHAR(2),
    lang TEXT,
    place_name TEXT,
    geo geometry,
    tsv tsvector GENERATED ALWAYS AS (to_tsvector('english', coalesce(text, ''))) STORED
);

CREATE TABLE tweet_urls (id_tweets BIGINT, urls TEXT);
CREATE TABLE tweet_mentions (id_tweets BIGINT, id_users BIGINT);
CREATE TABLE tweet_tags (id_tweets BIGINT, tag TEXT);
CREATE TABLE tweet_media (id_tweets BIGINT, urls TEXT, type TEXT);

CREATE TABLE words (word TEXT PRIMARY KEY);

-- indexes for the routes
CREATE INDEX tweets_created_at_id_idx ON tweets (created_at DESC, id_tweets DESC); -- / (keyset)
CREATE INDEX tweets_id_users_idx  ON tweets (id_users);                   -- joins
CREATE INDEX tweets_tsv_rum_idx   ON tweets USING rum (tsv rum_tsvector_ops); -- /search
CREATE INDEX words_trgm_idx       ON words USING gin (word gin_trgm_ops); -- spelling

COMMIT;
