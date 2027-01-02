import argparse
import json
import sys
import time
import tomllib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .agent import TOKEN_BUDGET, run_episode
from .client import Client
from .compare import compare
from .report import render
from .tracks import SUITES, WEIGHTS, load


def _one(client, suite, case, cfg, rep):
    row = {"suite": suite, "lang": case.lang, "id": case.id, "track": case.track, "repeat": rep}
    t0 = time.time()
    try:
        tools, handlers, grade = case.start()
        system = cfg.get("system", {})
        ep = run_episode(client, case.prompt, system.get(case.track, system.get("default", "")), tools, handlers,
                         cfg.get("token_budget", TOKEN_BUDGET), cfg.get("max_turns", 200), seed=rep)
        row |= {"grade": grade(ep.answer), "stop": ep.stop, "tokens": ep.tokens, "turns": ep.turns,
                "messages": ep.messages}
    except Exception as e:  # keep the run going, but record this apart from wrong answers
        row["error"] = f"{type(e).__name__}: {e}"
    return row | {"seconds": round(time.time() - t0, 1)}


def cmd_run(a):
    cfg = tomllib.loads(Path(a.config).read_text())
    client = Client(a.base_url or cfg["base_url"], cfg["model"], cfg.get("sampling", {}))
    picked = [(s, c) for s in (a.suite or ["ours"]) for t in SUITES[s] if not a.track or t in a.track
              for lang in (a.lang or ["en"]) for c in load(t, lang, s)[: a.limit]]
    out = Path(a.out or f"runs/{Path(a.config).stem}-{time.strftime('%Y%m%d-%H%M%S')}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    jobs = [(s, c, r) for r in range(a.repeats) for s, c in picked]
    if a.reuse and not out.exists():
        wanted = {(c.track, c.id, c.lang, r): s for s, c, r in jobs}
        found = {}
        for old in a.reuse:
            for line in Path(old).read_text().splitlines() if Path(old).exists() else []:
                row = json.loads(line) if line.endswith("}") else {}
                key = tuple(row.get(k) for k in ("track", "id", "lang", "repeat"))
                if "grade" in row and key in wanted:
                    found.setdefault(key, row | {"suite": wanted[key]})
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found.values()))
        print(f"reusing {len(found)} answers from earlier runs", file=sys.stderr)
    if out.exists():
        if not a.resume:
            sys.exit(f"{out} already exists: add --resume to continue it, or choose another --out")
        rows = [json.loads(line) for line in out.read_text().splitlines() if line.endswith("}")]
        kept = [r for r in rows if "grade" in r]  # failed or half-written rows run again
        out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept))
        done = {(r["suite"], r["id"], r["lang"], r["repeat"]) for r in kept}
        jobs = [(s, c, r) for s, c, r in jobs if (s, c.id, c.lang, r) not in done]
        print(f"resuming: {len(kept)} done, {len(jobs)} to go", file=sys.stderr)
    with out.open("a") as f, ThreadPoolExecutor(a.concurrency) as pool:
        futures = [pool.submit(_one, client, s, c, cfg, r) for s, c, r in jobs]
        for i, fut in enumerate(as_completed(futures), 1):
            row = fut.result()
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            mark = "ERROR " + row["error"][:160] if "error" in row else "pass" if row["grade"]["ok"] else "fail"
            print(f"[{i}/{len(jobs)}] {row['id']} {row['lang']} #{row['repeat']} {mark} ({row['seconds']}s)", file=sys.stderr)
    print(render(out))
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    if sum("error" in r for r in rows) * 2 > len(rows):
        sys.exit("Most runs failed for technical reasons, so this result is not usable")


def cmd_show(a):
    for c in load(a.track, a.lang, a.suite)[: a.limit]:
        print(f"=== {c.id}\n{c.prompt}\n")


def main():
    p = argparse.ArgumentParser(prog="slmbench")
    sub = p.add_subparsers(required=True)
    r = sub.add_parser("run", help="run practice cases against a model server")
    r.add_argument("--config", required=True)
    r.add_argument("--base-url")
    r.add_argument("--track", action="append", choices=list(WEIGHTS))
    r.add_argument("--suite", action="append", choices=list(SUITES), help="default: ours")
    r.add_argument("--lang", action="append", choices=["en", "vi"], help="default: en")
    r.add_argument("--limit", type=int, help="first N cases of each track")
    r.add_argument("--repeats", type=int, default=1)
    r.add_argument("--concurrency", type=int, default=4)
    r.add_argument("--out")
    r.add_argument("--resume", action="store_true", help="continue an interrupted --out file")
    r.add_argument("--reuse", action="append", help="copy matching answers from an earlier run with the same settings")
    r.set_defaults(func=cmd_run)
    s = sub.add_parser("show", help="print case prompts")
    s.add_argument("--track", required=True, choices=list(WEIGHTS))
    s.add_argument("--suite", default="ours", choices=list(SUITES))
    s.add_argument("--lang", default="en", choices=["en", "vi"])
    s.add_argument("--limit", type=int)
    s.set_defaults(func=cmd_show)
    q = sub.add_parser("report", help="score a saved run")
    q.add_argument("path", type=Path)
    q.set_defaults(func=lambda a: print(render(a.path)))
    c = sub.add_parser("compare", help="compare settings that ran the same cases; the first is the baseline")
    c.add_argument("paths", nargs="+")
    c.add_argument("--best", action="store_true", help="print only the best file")
    c.set_defaults(func=lambda a: print(compare(a.paths)[a.best]))
    a = p.parse_args()
    a.func(a)
