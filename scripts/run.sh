#!/usr/bin/env bash
# Seed (if needed) and serve KumiShift. Tenants are subdomains: http://demo.localhost:8077/ , http://kita.localhost:8077/
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
export KUMI_DB="${KUMI_DB:-$PWD/data/kumishift.sqlite}"
PORT="${PORT:-8077}"
if [[ ! -f "$KUMI_DB" || "${RESEED:-0}" == "1" ]]; then
  rm -f "$KUMI_DB" "$KUMI_DB-wal" "$KUMI_DB-shm"
  (cd server && ../$PY -c "from kumishift import seed; print(seed.demo())")
fi
cd server && exec ../$PY -m uvicorn kumishift.app:app --host 127.0.0.1 --port "$PORT" ${RELOAD:+--reload}
