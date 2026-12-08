#!/usr/bin/env bash
# Full parity run: pytest (planes E/D/O/S) → fresh demo seed → live server → shell simulator over HTTP → UI walk (M/S) → clean-room grep.
#   scripts/verify.sh <run-id>      → evidence/verify/run-<run-id>/
set -uo pipefail
cd "$(dirname "$0")/.."
RUN="${1:?usage: verify.sh <run-id>}"
OUT="evidence/verify/run-$RUN"
PY="$PWD/.venv/bin/python"
PORT="${PORT:-8078}"
export RSHIFT_NOW="2026-12-04T12:00:00"          # frozen tenant clock: a Friday noon, outside maintenance
TODAY="${RSHIFT_NOW:0:10}"
rm -rf "$OUT"; mkdir -p "$OUT/ui"
STATUS=0
step() { echo; echo "=== $1"; }

step "1/5 pytest"
(cd tests && "$PY" -m pytest -q -p no:warnings --junitxml="../$OUT/pytest.xml" 2>&1) | tee "$OUT/pytest.txt"
[[ ${PIPESTATUS[0]} -eq 0 ]] || STATUS=1

step "2/5 seed demo data + start server"
TMP="$(mktemp -d)"; export RSHIFT_DB="$TMP/rshift.sqlite"
(cd server && "$PY" -c "import json; from rshift import seed; r = seed.demo(); print(json.dumps(r, ensure_ascii=False, default=str))") > "$OUT/seed.json" || STATUS=1
(cd server && exec "$PY" -m uvicorn rshift.app:app --host 127.0.0.1 --port "$PORT" --log-level warning) > "$OUT/server.log" 2>&1 &
SRV=$!
trap 'kill $SRV 2>/dev/null; rm -rf "$TMP"' EXIT
for _ in $(seq 1 50); do curl -sf -H "Host: demo.localhost" "http://127.0.0.1:$PORT/healthz" >/dev/null && break; sleep 0.2; done
PW="$(cd server && "$PY" -c 'from rshift.seed import PASSWORD; print(PASSWORD)')"

step "3/5 shell simulator over HTTP (E-9)"
"$PY" scripts/shell_sim.py --qr "{\"name\":\"デモリテール株式会社\",\"url\":\"http://demo.localhost:$PORT/\"}" \
  --login s0001 --password "$PW" --connect "http://127.0.0.1:$PORT" > "$OUT/shell-sim.json" || STATUS=1
grep -E '"result_code"|final_url' "$OUT/shell-sim.json"

step "4/5 UI walk (M-1…M-9, S-*)"
"$PY" scripts/verify_ui.py --base "http://demo.localhost:$PORT" --out "$OUT/ui" --password "$PW" --today "$TODAY" 2>&1 | tee "$OUT/ui.txt"
[[ ${PIPESTATUS[0]} -eq 0 ]] || STATUS=1

step "5/5 clean-room hygiene (M-10)"
# The app calls itself D-Crew (owner decision 2026-12-07), so the vendor's product name stays off every screen. Clean room
# also means: no vendor company name, no links to the vendor's domain, and no file copied byte-for-byte from the vendor.
{
  rg -n -i "omnetwork|om network|オーエムネットワーク|rshift\.jp" server/ || true
  rg -n "R-Shift" server/rshift/templates server/rshift/locales server/rshift/static || true
  "$PY" - <<'PYEOF'
import hashlib, pathlib
def h(p): return hashlib.sha256(p.read_bytes()).hexdigest()
exts = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico", ".css", ".js", ".woff", ".woff2", ".ttf", ".otf"}
vendor = {}
for root in ("evidence/public-recon", "artifacts"):
    for f in pathlib.Path(root).rglob("*"):
        if f.is_file() and f.suffix.lower() in exts:
            vendor.setdefault(h(f), f)
for f in pathlib.Path("server").rglob("*"):
    if f.is_file() and f.suffix.lower() in exts and h(f) in vendor:
        print(f"{f}: identical to vendor file {vendor[h(f)]}")
PYEOF
} > "$OUT/hygiene.txt"
if [[ -s "$OUT/hygiene.txt" ]]; then
  echo "FAIL: vendor name, vendor domain or copied vendor file in server/"; cat "$OUT/hygiene.txt"; STATUS=1
else
  echo "clean: no vendor company or product name, vendor-domain link or copied vendor file in server/" | tee "$OUT/hygiene.txt"
fi

{
  echo "run: $RUN"; echo "date: $(date '+%Y-%m-%d %H:%M:%S %Z')"; echo "commit: $(git rev-parse --short HEAD 2>/dev/null)"
  echo "tree: $(git status --porcelain server scripts tests | wc -l | tr -d ' ') uncommitted paths in server/scripts/tests"
  echo "pytest: $(tail -1 "$OUT/pytest.txt")"
  echo "ui: $(tail -1 "$OUT/ui.txt")"
  echo "status: $([[ $STATUS -eq 0 ]] && echo PASS || echo FAIL)"
} > "$OUT/SUMMARY.txt"
echo; cat "$OUT/SUMMARY.txt"
exit $STATUS
