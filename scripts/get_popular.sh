#!/usr/bin/env bash
# Get the popular hard benchmarks: tau2-bench (in its own environment, without voice files), LiveCodeBench and AIME.
# About 450 MB. Does nothing when everything is already here.
set -euo pipefail
cd "$(dirname "$0")/.."
unset VIRTUAL_ENV PYTHONPATH
export PATH="$HOME/.local/bin:$PATH"
commit=9826b62bc1ef4d00e70339c0d84a083d7e35ec79
dir=data/tau2-bench
get_tau() {
  mkdir -p data
  [ -d "$dir/.git" ] || git init -q "$dir"
  cd "$dir"
  git sparse-checkout set --no-cone /pyproject.toml /uv.lock /README.md /LICENSE /src/ /data/tau2/domains/telecom/ \
    '!/data/tau2/domains/telecom/tasks_voice.json' '!/data/tau2/domains/telecom/audio_difficulty.json'
  git fetch -q --depth 1 --filter=blob:none https://github.com/sierra-research/tau2-bench.git "$commit"
  git remote add origin https://github.com/sierra-research/tau2-bench.git 2>/dev/null || true
  git config remote.origin.promisor true
  git config remote.origin.partialclonefilter blob:none
  git checkout -q FETCH_HEAD
  uv sync -q --frozen --no-dev --python 3.12  # 3.13 dropped a module that tau2 imports
  n=$(echo '{"do": "listing"}' | TAU2_DATA_DIR="$PWD/data" .venv/bin/python ../../src/slmbench/tau_server.py | grep -c '"golden"' || true)
  [ "$n" = 1 ] || { echo "tau2-bench was installed but does not start"; exit 1; }
  touch .ready
}
[ -e "$dir/.ready" ] || { echo "Installing tau2-bench"; (get_tau); }
for track in math coding tools; do
  echo "Checking popular $track cases"
  uv run slmbench show --suite popular --track $track >/dev/null
done
uv run slmbench show --suite aime24 --track math --lang vi >/dev/null
echo "Popular benchmarks are ready"
