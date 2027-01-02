#!/usr/bin/env bash
# Test whether this GPU can train Dory on long examples, then compare settings: our usual ones, a prompt, and the prompt
# with a thinking limit, all at 2 loops, and the best of these at 1 and 4 loops. Stops any benchmark that is running.
# About 15 hours on an L4. Run it again to continue. Afterwards: scripts/tune.sh confirm
set -euo pipefail
cd "$(dirname "$0")/.."
trap 'echo "STOPPED: a step failed. The reason is above."' ERR
export PATH="$HOME/.local/bin:$PATH"
runs=()
step() {  # suite, setting, loops. A setting that fails is left out, so the others still run.
  echo "=== $1: $2 at $3 loops"
  if SETTING=$2 LOOPS=$3 scripts/run_vi.sh "$1"; then runs+=("runs/$1-$2-loops$3.jsonl"); else echo "SKIPPED: $2 at $3 loops failed"; fi
}
show() { uv run -q slmbench compare "${runs[@]}" | tee "runs/$1.txt"; }

scripts/get_popular.sh
for suite in tune confirm; do for track in coding math tools; do for lang in en vi; do
  uv run -q slmbench show --suite $suite --track $track --lang $lang >/dev/null
done; done; done
if pkill -u "$(id -u)" -f 'scripts/hard.sh|\./all\.sh|scripts/all\.sh|slmbench run'; then
  echo "Stopping the benchmark that was running (its finished answers are kept)"
  for _ in $(seq 60); do curl -s -m 2 http://127.0.0.1:8000/health >/dev/null || break; sleep 2; done
fi

if [ "${1:-}" = confirm ]; then
  best=$(cat runs/tune-best.txt)
  step confirm base 2
  [ "$best" = "base 2" ] || step confirm ${best}
  show confirm-summary
  echo "CONFIRM DONE. Send runs/confirm-summary.txt"; exit 0
fi

if [ -s runs/memtest.txt ] && ! grep -q failed runs/memtest.txt; then echo "Memory test already done:"; cat runs/memtest.txt
else
  for i in $(seq 30); do [ "$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)" -lt 1500 ] && break; sleep 3; done
  scripts/memtest.sh || echo "The memory test did not work. Continuing with the settings."
fi
step tune base 2
[ ${#runs[@]} = 1 ] || { echo "The baseline failed, so there is nothing to compare with"; exit 1; }
step tune prompt 2
step tune limit 2
show tune-summary
best=$(uv run -q slmbench compare --best "${runs[@]}")
setting=$(echo "$best" | sed -E 's/.*tune-(.*)-loops.*/\1/')
step tune "$setting" 1
step tune "$setting" 4
show tune-summary
uv run -q slmbench compare --best "${runs[@]}" | sed -E 's/.*tune-(.*)-loops([0-9]).*/\1 \2/' > runs/tune-best.txt
echo "TUNING DONE. Best: $(cat runs/tune-best.txt) loops. Send runs/tune-summary.txt and runs/memtest.txt"
