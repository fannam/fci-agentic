import argparse
import json
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .agent import TOKEN_BUDGET, run_episode
from .client import Client
from .report import render
from .tracks import WEIGHTS, load


def _one(client, case, cfg, rep):
    row = {"id": case.id, "track": case.track, "repeat": rep}
    t0 = time.time()
    try:
        tools, handlers, grade = case.start()
        system = cfg.get("system", {})
        ep = run_episode(client, case.prompt, system.get(case.track, system.get("default", "")), tools, handlers,
                         cfg.get("token_budget", TOKEN_BUDGET), cfg.get("max_turns", 40), seed=rep)
        row |= {"grade": grade(ep.answer), "stop": ep.stop, "tokens": ep.tokens, "turns": ep.turns,
                "messages": ep.messages}
    except Exception as e:  # keep the run going, but record this apart from wrong answers
        row["error"] = f"{type(e).__name__}: {e}"
    return row | {"seconds": round(time.time() - t0, 1)}


def cmd_run(a):
    cfg = tomllib.loads(Path(a.config).read_text())
    client = Client(a.base_url or cfg["base_url"], cfg["model"], cfg.get("sampling", {}))
    picked = [c for t in (a.track or WEIGHTS) for c in load(t)[: a.limit]]
    out = Path(a.out or f"runs/{Path(a.config).stem}-{time.strftime('%Y%m%d-%H%M%S')}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    jobs = [(c, r) for r in range(a.repeats) for c in picked]
    with out.open("w") as f, ThreadPoolExecutor(a.concurrency) as pool:
        futures = [pool.submit(_one, client, c, cfg, r) for c, r in jobs]
        for i, fut in enumerate(as_completed(futures), 1):
            row = fut.result()
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            mark = "ERROR " + row["error"][:160] if "error" in row else "pass" if row["grade"]["ok"] else "fail"
            print(f"[{i}/{len(jobs)}] {row['id']} #{row['repeat']} {mark} ({row['seconds']}s)", file=sys.stderr)
    print(render(out))


def cmd_show(a):
    for c in load(a.track)[: a.limit]:
        print(f"=== {c.id}\n{c.prompt}\n")


def main():
    p = argparse.ArgumentParser(prog="slmbench")
    sub = p.add_subparsers(required=True)
    r = sub.add_parser("run", help="run practice cases against a model server")
    r.add_argument("--config", required=True)
    r.add_argument("--base-url")
    r.add_argument("--track", action="append", choices=list(WEIGHTS))
    r.add_argument("--limit", type=int, help="first N cases of each track")
    r.add_argument("--repeats", type=int, default=1)
    r.add_argument("--concurrency", type=int, default=4)
    r.add_argument("--out")
    r.set_defaults(func=cmd_run)
    s = sub.add_parser("show", help="print case prompts")
    s.add_argument("--track", required=True, choices=list(WEIGHTS))
    s.add_argument("--limit", type=int)
    s.set_defaults(func=cmd_show)
    q = sub.add_parser("report", help="score a saved run")
    q.add_argument("path", type=Path)
    q.set_defaults(func=lambda a: print(render(a.path)))
    a = p.parse_args()
    a.func(a)
