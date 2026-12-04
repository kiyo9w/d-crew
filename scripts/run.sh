#!/usr/bin/env bash
# Seed (if needed) and serve R-Shift. Tenants are subdomains: http://demo.localhost:8077/ , http://kita.localhost:8077/
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
export RSHIFT_DB="${RSHIFT_DB:-$PWD/data/rshift.sqlite}"
PORT="${PORT:-8077}"
if [[ ! -f "$RSHIFT_DB" || "${RESEED:-0}" == "1" ]]; then
  rm -f "$RSHIFT_DB" "$RSHIFT_DB-wal" "$RSHIFT_DB-shm"
  (cd server && ../$PY -c "from rshift import seed; print(seed.demo())")
fi
cd server && exec ../$PY -m uvicorn rshift.app:app --host 127.0.0.1 --port "$PORT" ${RELOAD:+--reload}
