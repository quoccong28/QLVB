#!/bin/sh
set -eu
[ "$#" = 2 ] && [ "$2" = '--confirm-replace' ] || { echo 'Usage: restore.sh file.dump --confirm-replace'; exit 1; }
test -s "$1"
docker compose stop web
docker compose exec -T db pg_restore -U document360 -d document360 --clean --if-exists --single-transaction --exit-on-error < "$1"
docker compose start web
