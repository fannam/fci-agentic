#!/usr/bin/env bash
# Pause a running benchmark, run the limit-wording and harder cases first, then continue where it stopped.
set -euo pipefail
cd "$(dirname "$0")"
trap 'echo "STOPPED: a step failed. The reason is above."' ERR
if pkill -u "$(id -u)" -f 'slmbench run'; then
  echo "Pausing the current run (its finished answers are kept)"
  for _ in $(seq 60); do curl -s -m 2 http://127.0.0.1:8000/health >/dev/null || break; sleep 2; done
fi
./run_vi.sh hard
echo "HARD SET DONE. Report: runs/vi-dory2-loops${LOOPS:-2}-hard.txt. Continuing the earlier run."
exec ./all.sh
