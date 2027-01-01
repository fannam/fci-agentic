#!/usr/bin/env bash
# Vietnamese vs English test of Dory2.0-4B: starts the server, runs every case, prints the report.
# Usage: scripts/run_vi.sh [quick|full]     quick = a few cases, to check that everything works
# Settings: LOOPS=1-4 (default 2), REPEATS (default 3, quick 1), CONCURRENCY (default 16). Run it again to continue after an interruption.
set -euo pipefail
cd "$(dirname "$0")/.."
unset VIRTUAL_ENV PYTHONPATH
export PATH="$HOME/.local/bin:$PATH" LOOPS="${LOOPS:-2}"
size="${1:-full}"
case "$size" in quick) limit=(--limit 2); repeats=1 ;; full) limit=(); repeats=3 ;; *) echo "usage: $0 [quick|full]"; exit 2 ;; esac
mkdir -p logs runs
log="logs/server-loops$LOOPS.log"

if curl -sf http://127.0.0.1:8000/health >/dev/null; then
  echo "Port 8000 already has a server. Stop it first, so this run uses the settings above."; exit 1
fi
echo "Starting the model (the first time downloads about 8 GB). Log: $log"
setsid scripts/serve.sh dory2-4b >"$log" 2>&1 &
server=$!
trap 'kill -- -$server 2>/dev/null || true' EXIT
for _ in $(seq 360); do
  curl -sf http://127.0.0.1:8000/health >/dev/null && break
  kill -0 $server 2>/dev/null || { echo "The server stopped. Last lines of $log:"; tail -n 30 "$log"; exit 1; }
  sleep 5
done
curl -sf http://127.0.0.1:8000/health >/dev/null || { echo "The server was not ready after 30 minutes. See $log"; exit 1; }

out="runs/vi-dory2-loops$LOOPS-$size.jsonl"
start=$SECONDS
uv run slmbench run --config configs/dory2-4b.toml --suite ours --suite polymath --suite humaneval \
  --lang en --lang vi "${limit[@]}" --repeats "${REPEATS:-$repeats}" --concurrency "${CONCURRENCY:-16}" --out "$out" --resume \
  | tee "${out%.jsonl}.txt"
echo "Took $(((SECONDS - start) / 60)) min. Report saved to ${out%.jsonl}.txt"
