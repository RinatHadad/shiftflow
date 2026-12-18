#!/bin/sh
set -eu
psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv a APP_USER
\getenv ap APP_PASSWORD
\getenv m MCP_USER
\getenv mp MCP_PASSWORD
CREATE ROLE :"a" LOGIN PASSWORD :'ap';
CREATE ROLE :"m" LOGIN PASSWORD :'mp';
ALTER ROLE :"m" SET default_transaction_read_only = on;
CREATE DATABASE shiftflow_test;
SQL
for db in "$POSTGRES_DB" shiftflow_test; do
  psql -X -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$db" -v db="$db" -v a="$APP_USER" -v m="$MCP_USER" <<'SQL'
REVOKE ALL ON DATABASE :"db" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"db" TO :"a", :"m";
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO :"a", :"m";
SQL
done
