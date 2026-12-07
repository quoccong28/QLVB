#!/bin/sh
set -eu
umask 077
mkdir -p backups
f=backups/document360-$(date -u +%Y%m%dT%H%M%SZ).dump
trap 'rm -f "$f.tmp"' EXIT
 docker compose exec -T db pg_dump -U document360 -Fc document360 > "$f.tmp"
test -s "$f.tmp"
mv "$f.tmp" "$f"
printf '%s\n' "$f"
