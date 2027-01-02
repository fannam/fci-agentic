# fci-agentic

Practice setup for the [FPT Sovereign LLM Challenge](https://fptsovereignllm.github.io/): measure how well an
open model with fewer than 5B parameters does on coding (35%), math (30%) and tool use (35%), with at most
12,288 generated tokens per case.

**These cases are our own guesses, based on the public description.** The real statement and its 18 practice
cases are only visible after applying, which also starts the seven-day clock. Use scores here to compare
models and settings, not to predict the official result.

## Run the Vietnamese test on Vertex AI

Does Dory2.0-4B do worse in Vietnamese than in English? This runs 241 questions in both languages and
reports the gap. FPT's hidden test is half Vietnamese.

You need a Linux machine with a 24 GB GPU (L4) and 40 GB of free disk, such as a Vertex AI Workbench instance
of type `g2-standard-8`. In its terminal:

```bash
git clone https://github.com/fannam/fci-agentic.git && cd fci-agentic   # private: sign in to GitHub first
nohup scripts/all.sh > all.log 2>&1 &    # does everything, and keeps going if the browser disconnects
tail -f all.log                          # watch it; Ctrl+C only stops watching
```

Or step by step:

```bash
scripts/setup.sh                      # once
tmux new -s eval                      # keeps running if the browser disconnects
scripts/run_vi.sh quick               # a few cases, to check that everything works
scripts/run_vi.sh && LOOPS=4 scripts/run_vi.sh    # the full test, at 2 and then 4 loops
```

`scripts/hard.sh` pauses a run in progress, runs the popular hard benchmarks, then our own limit-wording and harder
cases, and continues the earlier run. The popular ones are AIME 2026 and 2024 (math), the 40 newest hard
[LiveCodeBench](https://livecodebench.github.io) problems (coding) and the 40 telecom test tasks of
[tau2-bench](https://github.com/sierra-research/tau2-bench) in solo mode (tool use). Questions and grading are the
official ones, but the token budget and Python tool are FPT's, so don't compare these scores with public leaderboards.

`scripts/tune.sh` first tests whether the GPU can train Dory with LoRA on examples of up to 12,288 tokens, then compares
settings on the same 164 cases: the usual ones, a prompt, the prompt with a thinking limit, and the best of these at 1
and 4 loops. It stops any benchmark that is running. `scripts/tune.sh confirm` then checks the winner on different cases.
The settings are in `configs/tune/`. The Vietnamese rule cases come from
[vi-rulearena](https://huggingface.co/datasets/IchikaHoshino/vi-rulearena).

If it stops, run the same command again: finished cases are kept. The report is saved in
`runs/vi-dory2-loops2-full.txt` and every conversation in the `.jsonl` file beside it. **Stop the instance
afterwards, because it is billed while it is on.**

| Setting | Default | Meaning |
|---|---|---|
| `LOOPS` | 2 | Dory's thinking depth, 1 to 4: higher is slower and usually more accurate |
| `REPEATS` | 3 | Times each question is asked. The first pass over all questions finishes before the second starts |
| `CONCURRENCY` | 16 | Cases run at once, 32 at most |
| `GPU_MEM` | 0.82 | Share of GPU memory for the model. Lower it if the log says `CUDA out of memory` |

To see the score so far, in a second terminal: `uv run slmbench report runs/vi-dory2-loops2-full.jsonl`

### Sandbox

Code written by the model runs in Docker when it is available. Otherwise it runs as a local process with no
network and limited memory, which can still read files on the machine. If neither works, the run stops and says
so. `SLMBENCH_SANDBOX=unsafe` turns network isolation off: use it only on a machine without anything private.

## What is here

| Track | Cases | Passing means |
|---|---|---|
| coding | 10 | The function passes all 38 hidden tests, including large inputs |
| math | 20 | The final integer is exactly right |
| tools | 20 | Every claim in the batch has the right decision and reason |

These are our own cases, in English and Vietnamese. Two public sets, downloaded when first used, have the same
questions in both languages: [PolyMath](https://huggingface.co/datasets/Qwen/PolyMath) (111 hard math questions
with integer answers) and [HumanEval-XL](https://huggingface.co/datasets/iNeil77/HumanEval-XL) (80 easy Python
functions).

The model gets a `python` tool with no network and only the standard library. All turns of a case share one
token budget.

## Other commands

```bash
uv run pytest -q                                                              # needs Docker
uv run slmbench show --track tools --lang vi --limit 1                        # read a case
LOOPS=2 scripts/serve.sh dory2-4b                                             # only start the model
uv run slmbench run --config configs/dory2-4b.toml --lang vi --repeats 3      # our cases, in Vietnamese
uv run slmbench report runs/<file>.jsonl
```

Runs that fail for technical reasons are reported separately and not scored.

## Candidate models

Parameter counts come from the Hugging Face files, checked 2027-01-01.

| Model | Parameters | License | Note |
|---|---|---|---|
| NVIDIA Dory2.0-4B | 4.12B | OpenMDW-1.1 | Our choice: used by 79 of 84 entries on FPT's leaderboard (2027-01-01) |
| Qwen3.5-4B | 4.66B | Apache-2.0 | Scored 4.4 untouched in FPT's own run, against 24.6 for Dory |
| Ministral-3-3B-Reasoning | 3.85B | Apache-2.0 | Not configured yet |
| Granite-4.2-3B | 3.66B | Apache-2.0 | Not configured yet |
| SmolLM3-3B | 3.08B | Apache-2.0 | Not configured yet |
| K2-Horizon-3.7B | 5.06B | Apache-2.0 | Probably over the limit: the name leaves out embeddings |
| Gemma 4 E4B | 8.00B | Apache-2.0 | Probably over the limit |
