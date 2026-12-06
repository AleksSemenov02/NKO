#!/bin/sh
# Старт контейнера API: миграции -> справочники -> сервер.
set -eu

echo "[entrypoint] применяю миграции Alembic..."
attempt=1
until alembic upgrade head; do
  if [ "$attempt" -ge 15 ]; then
    echo "[entrypoint] БД недоступна, выхожу" >&2
    exit 1
  fi
  attempt=$((attempt + 1))
  echo "[entrypoint] БД ещё не готова, повтор через 2 с (попытка $attempt)"
  sleep 2
done

echo "[entrypoint] загружаю справочники..."
python scripts/seed.py

echo "[entrypoint] запускаю API на ${APP_HOST:-0.0.0.0}:${APP_PORT:-8000}"
exec uvicorn app.main:app \
  --host "${APP_HOST:-0.0.0.0}" \
  --port "${APP_PORT:-8000}" \
  --log-level "${LOG_LEVEL:-info}"
