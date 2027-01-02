#!/usr/bin/env bash
# Vietnamese vs English test of Dory2.0-4B: starts the server, runs every case, prints the report.
# Usage: scripts/run_vi.sh [quick|full|popular|hard|tune|confirm]
#   quick  a few cases, to check that everything works
#   full   our first cases, PolyMath and HumanEval-XL
#   popular  AIME 2026 and 2024, hard LiveCodeBench problems and tau2-bench (only AIME 2024 has Vietnamese)
#   hard   how limits such as "at most 7 days" are understood, and harder cases for all three tracks
#   tune, confirm  the cases for comparing settings; SETTING=base|prompt|limit picks configs/tune/$SETTING.toml
# Settings: LOOPS=1-4 (default 2), REPEATS (default 3, quick 1), CONCURRENCY (default 16). Run it again to continue after an interruption.
set -euo pipefail
cd "$(dirname "$0")/.."
unset VIRTUAL_ENV PYTHONPATH
export PATH="$HOME/.local/bin:$PATH" LOOPS="${LOOPS:-2}"
size="${1:-full}"
config=configs/dory2-4b.toml name="vi-dory2-loops$LOOPS-$size"
suites=(--suite ours --suite polymath --suite humaneval)
case "$size" in
  quick) limit=(--limit 2); repeats=1 ;;
  full) limit=(); repeats=3 ;;
  tune|confirm) limit=(); repeats=1; suites=(--suite "$size"); config="configs/tune/${SETTING:=base}.toml"; name="$size-$SETTING-loops$LOOPS"
    grep -q thinking_token_budget "$config" && export THINK_END=1
    if [ "$size-$SETTING-$LOOPS" = tune-base-2 ]; then  # the same settings already ran these cases
      for f in popular hard full; do suites+=(--reuse "runs/vi-dory2-loops2-$f.jsonl"); done
    fi ;;
  hard) limit=(); repeats=1; suites=(--suite phrasing --suite wording --suite hard) ;;
  popular) limit=(); repeats=1; suites=(--suite popular --suite aime24); scripts/get_popular.sh ;;
  *) echo "usage: $0 [quick|full|popular|hard|tune|confirm]"; exit 2 ;;
esac
mkdir -p logs runs
log="logs/server-loops$LOOPS.log"

if curl -sf http://127.0.0.1:8000/health >/dev/null; then
  echo "Port 8000 already has a server. Stop it first, so this run uses the settings above."; exit 1
fi
out="runs/$name.jsonl"
report="${out%.jsonl}.txt"
if [[ "$size" =~ ^(quick|tune|confirm)$ ]] && grep -q weighted "$report" 2>/dev/null && ! grep -q WARNING "$report"; then
  echo "$name is already finished: skipping it"; exit 0
fi

# A model that just stopped can hold GPU memory for a while, and the next one fails if it starts too early.
for i in $(seq 60); do
  IFS=', ' read -r free total < <(nvidia-smi --query-gpu=memory.free,memory.total --format=csv,noheader,nounits | head -1)
  [ $((free * 100)) -ge $((total * 91)) ] && break
  [ "$i" = 1 ] && echo "Waiting for GPU memory: $free of $total MiB is free"
  [ "$i" = 60 ] && { echo "Another program is still using the GPU:"; nvidia-smi; exit 1; }
  sleep 3
done

echo "Starting the model (the first time downloads about 8 GB). Log: $log"
setsid scripts/serve.sh dory2-4b >"$log" 2>&1 &
server=$!
stop_server() {
  kill -- -$server 2>/dev/null || return 0
  for _ in $(seq 30); do kill -0 -- -$server 2>/dev/null || return 0; sleep 1; done
  kill -KILL -- -$server 2>/dev/null || true
}
trap stop_server EXIT
for _ in $(seq 360); do
  curl -sf http://127.0.0.1:8000/health >/dev/null && break
  kill -0 $server 2>/dev/null || { echo "The server stopped. Errors in $log:"
    grep -aE '(Error|Exception):|out of memory' "$log" | sort -u | tail -n 15; echo "Last lines:"; tail -n 15 "$log"; exit 1; }
  sleep 5
done
curl -sf http://127.0.0.1:8000/health >/dev/null || { echo "The server was not ready after 30 minutes. See $log"; exit 1; }

if [ -n "${THINK_END:-}" ]; then
  echo "Checking that the thinking limit works"
  curl -sf -m 300 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' -d '{"model": "nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16",
    "messages": [{"role": "user", "content": "How many primes are there below 1000 whose digits add up to a prime? Think carefully."}], "max_tokens": 3000, "thinking_token_budget": 100}' \
    | python3 -c 'import json, sys; m = json.load(sys.stdin)["choices"][0]["message"]; t = m.get("reasoning") or m.get("reasoning_content") or ""; print("thoughts end with:", t[-90:].strip()); sys.exit("must stop thinking" not in t or len(t) > 1500)' \
    || { echo "The thinking limit does not work with this server"; exit 1; }
fi

start=$SECONDS
uv run slmbench run --config $config "${suites[@]}" \
  --lang en --lang vi "${limit[@]}" --repeats "${REPEATS:-$repeats}" --concurrency "${CONCURRENCY:-16}" --out "$out" --resume \
  | tee "$report"
echo "Took $(((SECONDS - start) / 60)) min. Report saved to $report"
