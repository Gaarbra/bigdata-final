#!/bin/sh
# usage: ./load_data.sh data/*.zip          (small debug set)
#        ./load_data.sh /data/tweets/*.zip  (full set on lambda)
# loads one file at a time: parallel loads deadlock on the UNIQUE/PK indexes
DB=${DB:-postgresql://postgres:pass@localhost:15471/}
for f in "$@"; do
    python3 -u load_tweets_batch.py --db="$DB" --inputs "$f" > /dev/null
    echo "loaded $f"
done
# dictionary of real words for /search spelling suggestions (pg_trgm)
docker compose exec -T postgres psql -U postgres -c "
INSERT INTO words
SELECT DISTINCT lower(w)
FROM tweets, regexp_split_to_table(text, '[^[:alpha:]]+') w
WHERE length(w) BETWEEN 3 AND 20
ON CONFLICT DO NOTHING;"
docker compose exec -T postgres psql -U postgres -c "ANALYZE;"
