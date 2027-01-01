#!/usr/bin/env bash
# Start a model server on a 24 GB GPU. Usage: scripts/serve.sh dory2-4b|qwen3.5-4b
# Flags come from the model cards; context is cut to 32K to leave memory for parallel cases.
set -euo pipefail
common=(--host 127.0.0.1 --port 8000 --max-model-len 32768 --enable-auto-tool-choice --tool-call-parser qwen3_coder)
case "${1:-}" in
  dory2-4b)
    # Needs the vLLM branch named on the model card; see README.
    exec vllm serve nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16 "${common[@]}" \
      --dtype bfloat16 --reasoning-parser nemotron_v3 --enable-prefix-caching \
      --attention-config '{"backend": "FLASH_ATTN"}' \
      --hf-overrides "{\"n_recurrent_loops\": ${LOOPS:-2}, \"recurrent_kv_cache_mode\": \"last_loop\"}" ;;
  qwen3.5-4b)
    exec vllm serve Qwen/Qwen3.5-4B "${common[@]}" --reasoning-parser qwen3 --language-model-only ;;
  *) echo "usage: $0 dory2-4b|qwen3.5-4b" >&2; exit 2 ;;
esac
