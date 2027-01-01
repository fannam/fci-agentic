#!/usr/bin/env bash
# One-time setup on a Linux GPU machine, such as a Vertex AI Workbench instance with an L4.
set -euo pipefail
cd "$(dirname "$0")/.."
unset VIRTUAL_ENV PYTHONPATH

echo "== GPU"
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
free_gb=$(df --output=avail -BG . | tail -1 | tr -dc 0-9)
[ "$free_gb" -ge 40 ] || { echo "Need about 40 GB of free disk here, found ${free_gb} GB"; exit 1; }

export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh

echo "== Practice harness"
uv sync

echo "== vLLM with Dory2.0 support (pinned; takes several minutes)"
# Dory2.0 is not in a vLLM release yet: https://github.com/vllm-project/vllm/pull/69214
[ -x .venv-vllm/bin/python ] || uv venv --python 3.12 .venv-vllm
install_vllm() {
  VLLM_USE_PRECOMPILED=1 VLLM_PRECOMPILED_WHEEL_COMMIT=0b5a44fe08c86883a71223ec2920865ca5c1a227 \
    uv pip install --python .venv-vllm/bin/python --torch-backend=auto \
    "git+https://github.com/fladhak/vllm.git@ff70447f1857821d232112f52091037130156fb5"
}
install_vllm || { echo "Retrying in 10 s"; sleep 10; install_vllm; } || { echo "Last try in 60 s"; sleep 60; install_vllm; }
.venv-vllm/bin/python -c 'import torch, vllm; assert torch.cuda.is_available(), "PyTorch cannot see the GPU: the driver may be too old"; print("vllm", vllm.__version__, "torch", torch.__version__, torch.cuda.get_device_name(0))'

echo "== Sandbox for code the model writes"
if docker info >/dev/null 2>&1; then
  docker pull -q python:3.12-slim
  echo "using Docker"
elif unshare -rn true 2>/dev/null; then
  echo "Docker is not available: using a local process with no network"
else
  echo "Neither Docker nor network isolation works here. Read 'Sandbox' in the README before running."
fi
echo "== Ready. Next: scripts/run_vi.sh"
