#!/usr/bin/env bash
# Start a model server on a 24 GB GPU. Usage: scripts/serve.sh dory2-4b|qwen3.5-4b
# Flags come from the model cards; context is cut to 32K to leave memory for parallel cases.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.venv-vllm/bin:$PATH"
# CUDA graphs take about 2 GB on top of the GPU_MEM share, so 0.9 runs out of memory on an L4.
common=(--host 127.0.0.1 --port 8000 --max-model-len "${MAX_LEN:-32768}" --gpu-memory-utilization "${GPU_MEM:-0.82}" --max-num-seqs 32 --enable-auto-tool-choice --tool-call-parser qwen3_coder)
think=()  # with a thinking limit, Dory ends its thoughts with this sentence when the limit is reached
[ -n "${THINK_END:-}" ] && think=(--reasoning-config '{"reasoning_start_str": "<think>", "reasoning_end_str": "I am running out of tokens, so I must stop thinking now and act on what I have.\n</think>"}')
case "${1:-}" in
  dory2-4b)
    draft=()  # drafting at 1 loop speeds up runs with 2 or more loops
    [ "${LOOPS:-2}" -gt 1 ] && draft=(--speculative-config '{"method": "loop_draft", "num_speculative_tokens": 3, "draft_loops": 1}')
    exec vllm serve "${MODEL_PATH:-nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16}" --served-model-name nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16 "${common[@]}" \
      --dtype bfloat16 --reasoning-parser nemotron_v3 --enable-prefix-caching \
      --attention-config '{"backend": "FLASH_ATTN"}' \
      --hf-overrides "{\"n_recurrent_loops\": ${LOOPS:-2}, \"recurrent_kv_cache_mode\": \"per_loop\"}" "${draft[@]}" "${think[@]}" ;;
  qwen3.5-4b)
    exec vllm serve Qwen/Qwen3.5-4B "${common[@]}" --reasoning-parser qwen3 --language-model-only ;;
  *) echo "usage: $0 dory2-4b|qwen3.5-4b" >&2; exit 2 ;;
esac
