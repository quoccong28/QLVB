#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose version >/dev/null
docker info >/dev/null 2>&1 || { echo 'Hay khoi dong Docker Desktop truoc.'; exit 1; }
if [ ! -e .env ]; then
  umask 077
  command -v openssl >/dev/null || { echo 'Can openssl de tao khoa bao mat.'; exit 1; }
  (
    set -C
    printf 'DB_PASSWORD=%s\nAPP_SECRET=%s\nADMIN_EMAIL=admin@qlvb.local\nADMIN_PASSWORD=%s\nALLOW_EXTERNAL_AI=no\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" "$(openssl rand -hex 24)" > .env
  )
  echo 'Da tao .env. Luu mat khau ADMIN_PASSWORD trong file .env o noi an toan.'
fi
docker compose up -d --build
i=0
until curl -fsS http://127.0.0.1:8000/ >/dev/null 2>&1; do
  i=$((i+1))
  if [ "$i" -ge 60 ]; then
    docker compose ps
    docker compose logs --tail=50 web
    exit 1
  fi
  sleep 2
done
echo 'QLVB: http://localhost:8000'
echo 'Tai khoan khoi tao: xem ADMIN_EMAIL va ADMIN_PASSWORD trong .env (neu DB moi).'
if command -v open >/dev/null 2>&1; then open http://localhost:8000 || true
elif command -v xdg-open >/dev/null 2>&1; then xdg-open http://localhost:8000 || true
fi
