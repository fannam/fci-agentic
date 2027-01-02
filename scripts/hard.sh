#!/usr/bin/env bash
# Pause a running benchmark, run the popular hard benchmarks and then our own hard cases, and continue where it stopped.
set -euo pipefail
cd "$(dirname "$0")"
trap 'echo "STOPPED: a step failed. The reason is above."' ERR
./get_popular.sh  # before pausing, so a failed download changes nothing
if pkill -u "$(id -u)" -f 'slmbench run'; then
  echo "Pausing the current run (its finished answers are kept). The paused script will print STOPPED: that is expected"
  for _ in $(seq 60); do curl -s -m 2 http://127.0.0.1:8000/health >/dev/null || break; sleep 2; done
fi
for size in popular hard; do
  ./run_vi.sh $size
  echo "${size^^} SET DONE. Report: runs/vi-dory2-loops${LOOPS:-2}-$size.txt"
done
echo "Continuing the earlier run"
exec ./all.sh
