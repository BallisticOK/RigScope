#!/bin/sh
# Rehearse a restore in a scratch database, or replace the live one.
#   scripts/restore.sh backups/FILE.dump          rehearse, live data untouched
#   scripts/restore.sh backups/FILE.dump --live   replace live data
set -eu
file=$(realpath "$1")
cd "$(dirname "$0")/.."
[ ! -f "$file.sha256" ] || sha256sum -c "$file.sha256"
sql() { docker compose exec -T db psql -v ON_ERROR_STOP=1 -U rigscope -d "$1" -Atc "$2"; }
load() { docker compose exec -T db pg_restore -U rigscope --no-owner --exit-on-error -d "$1" < "$file"; }

sql postgres "DROP DATABASE IF EXISTS rigscope_check"
sql postgres "CREATE DATABASE rigscope_check"
load rigscope_check
echo "Backup holds $(sql rigscope_check 'SELECT count(*) FROM users') accounts," \
  "$(sql rigscope_check 'SELECT count(*) FROM versions') PC versions," \
  "schema $(sql rigscope_check 'SELECT version_num FROM alembic_version')"

if [ "${2:-}" != "--live" ]; then
  sql postgres "DROP DATABASE rigscope_check"
  echo "Rehearsal passed. Live data was not touched."
  exit 0
fi
printf 'Type REPLACE to swap the live database for this backup: '
read -r answer
[ "$answer" = REPLACE ] || { sql postgres "DROP DATABASE rigscope_check"; exit 1; }
docker compose stop app worker
old="rigscope_before_$(date -u +%Y%m%d%H%M%S)"
sql postgres "ALTER DATABASE rigscope RENAME TO $old"
sql postgres "ALTER DATABASE rigscope_check RENAME TO rigscope"
docker compose up -d --wait app worker
echo "Restored. The previous database is kept as $old."
