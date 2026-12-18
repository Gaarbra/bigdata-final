FROM postgis/postgis:17-3.7
RUN apt-get update && apt-get install -y postgresql-17-rum
COPY schema.sql /docker-entrypoint-initdb.d/01.sql
