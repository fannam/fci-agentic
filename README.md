# fci-agentic

Practice setup for the [FPT Sovereign LLM Challenge](https://fptsovereignllm.github.io/): measure how well an
open model with fewer than 5B parameters does on coding (35%), math (30%) and tool use (35%), with at most
12,288 generated tokens per case.

**These cases are our own guesses, based on the public description.** The real statement and its 18 practice
cases are only visible after applying, which also starts the seven-day clock. Use scores here to compare
models and settings, not to predict the official result.

## What is here

| Track | Cases | Passing means |
|---|---|---|
| coding | 10 | The function passes all 38 hidden tests, including large inputs |
| math | 20 | The final integer is exactly right |
| tools | 20 | Every claim in the batch has the right decision and reason |

The model gets a `python` tool that runs in a Docker container with no network, a read-only disk and only the
standard library. All turns of a case share one token budget.

## Use

Needs Docker and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest -q
uv run slmbench show --track tools --limit 1                          # read a case
uv run slmbench run --config configs/dory2-4b.toml --limit 2          # quick check
uv run slmbench run --config configs/dory2-4b.toml --repeats 3        # full comparison
uv run slmbench report runs/<file>.jsonl
```

Each line of a run file holds the full conversation, for studying failures. Runs that fail for technical
reasons are reported separately and not scored.

## Serve a model (24 GB GPU)

```bash
scripts/serve.sh qwen3.5-4b
LOOPS=2 scripts/serve.sh dory2-4b      # LOOPS 1-4: higher is slower and usually more accurate
```

Qwen3.5 needs a recent vLLM. Dory2.0 needs the branch named on its
[model card](https://huggingface.co/nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16):

```bash
VLLM_USE_PRECOMPILED=1 VLLM_PRECOMPILED_WHEEL_COMMIT=0b5a44fe08c86883a71223ec2920865ca5c1a227 \
  uv pip install "git+https://github.com/fladhak/vllm.git@dory2-rebase-20261103"
```

These launch commands follow the model cards and have not been run on an L4 yet.

## Candidate models

Parameter counts come from the Hugging Face files, checked 2027-01-01.

| Model | Parameters | License | Note |
|---|---|---|---|
| NVIDIA Dory2.0-4B | 4.12B | OpenMDW-1.1 | Top candidate on its maker's own benchmarks |
| Qwen3.5-4B | 4.66B | Apache-2.0 | Well-supported baseline |
| Ministral-3-3B-Reasoning | 3.85B | Apache-2.0 | Not configured yet |
| Granite-4.2-3B | 3.66B | Apache-2.0 | Not configured yet |
| SmolLM3-3B | 3.08B | Apache-2.0 | Not configured yet |
| K2-Horizon-3.7B | 5.06B | Apache-2.0 | Probably over the limit: the name leaves out embeddings |
| Gemma 4 E4B | 8.00B | Apache-2.0 | Probably over the limit |
