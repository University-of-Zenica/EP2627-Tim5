#!/bin/sh
set -eu

: "${POSTGRES_DB:?}"
: "${POSTGRES_USER:?}"
: "${DBT_SCHEMA:?}"
: "${SUPERSET_META_DB:?}"
: "${SUPERSET_META_USER:?}"
: "${SUPERSET_META_PASSWORD:?}"
: "${SUPERSET_READER_USER:?}"
: "${SUPERSET_READER_PASSWORD:?}"

psql --set=ON_ERROR_STOP=1 \
    --set=meta_db="$SUPERSET_META_DB" \
    --set=meta_user="$SUPERSET_META_USER" \
    --set=meta_password="$SUPERSET_META_PASSWORD" \
    --set=reader_user="$SUPERSET_READER_USER" \
    --set=reader_password="$SUPERSET_READER_PASSWORD" \
    --dbname=postgres <<'SQL'
SELECT format(
    'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE',
    :'meta_user',
    :'meta_password'
)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = :'meta_user'
)
\gexec

ALTER ROLE :"meta_user"
    LOGIN PASSWORD :'meta_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE;

SELECT format(
    'CREATE DATABASE %I OWNER %I',
    :'meta_db',
    :'meta_user'
)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_database WHERE datname = :'meta_db'
)
\gexec

ALTER DATABASE :"meta_db" OWNER TO :"meta_user";

SELECT format(
    'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE',
    :'reader_user',
    :'reader_password'
)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles WHERE rolname = :'reader_user'
)
\gexec

ALTER ROLE :"reader_user"
    LOGIN PASSWORD :'reader_password'
    NOSUPERUSER NOCREATEDB NOCREATEROLE;
SQL

psql --set=ON_ERROR_STOP=1 \
    --set=report_db="$POSTGRES_DB" \
    --set=db_owner="$POSTGRES_USER" \
    --set=dbt_schema="$DBT_SCHEMA" \
    --set=reader_user="$SUPERSET_READER_USER" \
    --dbname="$POSTGRES_DB" <<'SQL'
GRANT CONNECT ON DATABASE :"report_db" TO :"reader_user";
CREATE SCHEMA IF NOT EXISTS :"dbt_schema" AUTHORIZATION :"db_owner";
GRANT USAGE ON SCHEMA :"dbt_schema" TO :"reader_user";
GRANT SELECT ON ALL TABLES IN SCHEMA :"dbt_schema" TO :"reader_user";
ALTER DEFAULT PRIVILEGES FOR ROLE :"db_owner"
    IN SCHEMA :"dbt_schema"
    GRANT SELECT ON TABLES TO :"reader_user";
SQL
