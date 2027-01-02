"""Does LoRA training of Dory2.0 fit on this GPU? Runs a few real training steps at several lengths; saves nothing.

Each setting runs in its own process, because one that runs out of memory can leave some behind.
"""
import argparse
import json
import subprocess
import sys
import time

import torch
import torch.nn.functional as F
from torch.utils.checkpoint import checkpoint

MODEL = "nvidia/NVIDIA-Nemotron-Labs-Dory2.0-4B-BF16"
TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "out_proj"]  # AlignTune's defaults: attention layers, never the loop modules
GIB = 1 << 30


def add_lora(model, rank=16):
    from peft import LoraConfig, get_peft_model
    model = get_peft_model(model, LoraConfig(r=rank, lora_alpha=2 * rank, target_modules=TARGETS, task_type="CAUSAL_LM"))
    for p in model.parameters():
        if p.requires_grad:
            p.data = p.data.float()  # small updates get lost in bf16
    model.base_model.model.gradient_checkpointing_enable({"use_reentrant": False})
    model.train()
    return model


def chunked_loss(model, ids, labels, loops, chunk=1024):
    """Cross-entropy without ever holding the scores of all 131,072 vocabulary entries for the whole text."""
    causal = model.base_model.model
    hidden = causal.model(input_ids=ids, num_loops=loops).last_hidden_state[0, :-1]
    target = labels[0, 1:]
    keep = target != -100
    hidden, target = hidden[keep], target[keep]

    def part(h, t):
        return F.cross_entropy(causal.lm_head(h).float(), t, reduction="sum")

    return sum(checkpoint(part, h, t, use_reentrant=False) for h, t in zip(hidden.split(chunk), target.split(chunk))) / len(target)


def one(length, loops, steps=3):
    from aligntune.third_party.dory2 import Dory2ForCausalLM
    model = add_lora(Dory2ForCausalLM.from_pretrained(MODEL, dtype=torch.bfloat16).cuda())
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=1.5e-5)
    torch.manual_seed(0)
    torch.cuda.reset_peak_memory_stats()
    losses, times = [], []
    for _ in range(steps):
        t0 = time.time()
        ids = torch.randint(1000, 100_000, (1, length), device="cuda")  # random text needs as much memory as real text
        loss = chunked_loss(model, ids, ids, loops)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        opt.step()
        opt.zero_grad(set_to_none=True)
        losses.append(loss.item())
        times.append(time.time() - t0)
    return {"peak": torch.cuda.max_memory_reserved() / GIB, "total": torch.cuda.get_device_properties(0).total_memory / GIB,
            "seconds": min(times[1:]), "trained": sum(p.numel() for p in params), "finite": all(x == x and abs(x) < 1e4 for x in losses)}


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--one", nargs=2, type=int, metavar=("LENGTH", "LOOPS"))
    a = a.parse_args()
    if a.one:
        try:
            print("RESULT " + json.dumps(one(*a.one)))
        except torch.cuda.OutOfMemoryError:
            print('RESULT {"oom": true}')
        return
    print(f"{'tokens':>7}{'loops':>7}{'peak memory':>16}{'s/example':>11}{'1,000 examples x 2':>20}", flush=True)
    good = 0
    for length, loops in ((4096, 2), (8192, 2), (12288, 2), (12288, 4)):
        p = subprocess.run([sys.executable, __file__, "--one", str(length), str(loops)], capture_output=True, text=True)
        found = [x for x in p.stdout.splitlines() if x.startswith("RESULT ")]
        r = json.loads(found[-1][7:]) if found else None
        if r is None:
            text = "failed: " + ((p.stderr.strip().splitlines() or ["no message"])[-1])[:150]
            print(p.stderr[-3000:], file=sys.stderr)
        elif r.get("oom"):
            text = "OUT OF MEMORY"
        else:
            good += r["finite"]
            text = f"{r['peak']:.1f} of {r['total']:.1f} GiB{r['seconds']:>11.1f}{r['seconds'] * 2000 / 3600:>18.1f} h" + ("" if r["finite"] else "  BAD LOSS")
        print(f"{length:>7}{loops:>7}  {text}", flush=True)
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
