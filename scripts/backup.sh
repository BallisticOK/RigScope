#!/bin/sh
# Dump the database, verify the archive and keep the newest copies.
#   BACKUP_DIR=/srv/backups KEEP=14 scripts/backup.sh
set -eu
umask 077
cd "$(dirname "$0")/.."
dir=${BACKUP_DIR:-./backups}
keep=${KEEP:-14}
mkdir -p "$dir"
file="$dir/rigscope-$(date -u +%Y%m%dT%H%M%SZ).dump"
trap 'rm -f "$file.part"' EXIT
docker compose exec -T db pg_dump -U rigscope -Fc rigscope > "$file.part"
docker compose exec -T db pg_restore --list < "$file.part" > /dev/null
mv "$file.part" "$file"
sha256sum "$file" > "$file.sha256"
ls -1t "$dir"/rigscope-*.dump | tail -n "+$((keep + 1))" | while read -r old; do
  rm -f "$old" "$old.sha256"
done
echo "Saved $file"
echo "MFA_KEY is not in this file. Keep it separately."
