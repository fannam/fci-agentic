#!/usr/bin/env bash
# Install, check with a few cases, then run the full Vietnamese test at 2 and 4 loops. Stops at the first failure.
# Run it again to continue.
set -euo pipefail
cd "$(dirname "$0")"
trap 'echo "STOPPED: a step failed. The reason is above."' ERR
./setup.sh
./run_vi.sh quick
LOOPS=2 ./run_vi.sh full
LOOPS=4 ./run_vi.sh full
echo "ALL DONE. Reports are in runs/*.txt"
