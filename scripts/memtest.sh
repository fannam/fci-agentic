#!/usr/bin/env bash
# Can this GPU train Dory2.0 with LoRA on long examples? Takes about 15 minutes, most of it installing. Saves only a report.
# The GPU must be free. Report: runs/memtest.txt
set -euo pipefail
cd "$(dirname "$0")/.."
unset VIRTUAL_ENV PYTHONPATH
export PATH="$HOME/.local/bin:$PATH" PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True PYTORCH_ALLOC_CONF=expandable_segments:True
mkdir -p runs logs
py=.venv-train/bin/python
if ! [ -e .venv-train/.ready ]; then
  echo "Installing the training tools (several GB)"
  [ -x $py ] || uv venv -q --python 3.12 .venv-train
  uv pip install -q --python $py --torch-backend=auto "aligntune[dory2]==0.3.0" || uv pip install -q --python $py --torch-backend=auto "aligntune[dory2]==0.3.0"
  $py -c 'import torch; from aligntune.third_party.dory2 import Dory2ForCausalLM; from aligntune.third_party.dory2.gdp import fla_available; assert torch.cuda.is_available(), "PyTorch cannot see the GPU"; assert fla_available(), "the fast GDP kernel is missing"'
  touch .venv-train/.ready
fi
echo "Testing training steps. Details of any failure: logs/memtest.log"
$py train/memtest.py 2>logs/memtest.log | tee runs/memtest.txt
