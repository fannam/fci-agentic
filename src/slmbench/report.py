"""Scores with error bars, because small test sets are noisy."""
import json
from collections import defaultdict
from math import sqrt
from pathlib import Path

from .tracks import WEIGHTS


def summarize(rows: list[dict]) -> dict:
    by_track = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_track[r["track"]][r["id"]].append(bool(r["grade"]["ok"]))
    out = {}
    for track, cases in by_track.items():
        rates = [sum(v) / len(v) for v in cases.values()]  # repeats of a case are not independent
        n, mean = len(rates), sum(rates) / len(rates)
        mine = [r for r in rows if r["track"] == track]
        out[track] = {"cases": n, "runs": len(mine), "score": mean, "se": sqrt(mean * (1 - mean) / n),
                      "tokens": sum(r["tokens"] for r in mine) / len(mine),
                      "budget_stops": sum(r["stop"] == "budget" for r in mine)}
    if set(out) == set(WEIGHTS):
        out["weighted"] = {"score": sum(WEIGHTS[t] * out[t]["score"] for t in WEIGHTS),
                           "se": sqrt(sum((WEIGHTS[t] * out[t]["se"]) ** 2 for t in WEIGHTS))}
    return out


def render(path: Path) -> str:
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    graded = [r for r in rows if "grade" in r]
    lines = [f"{path}", f"{'track':<9}{'cases':>6}{'runs':>6}{'score':>8}{'+/-':>7}{'tokens':>8}{'cut off':>9}"]
    s = summarize(graded)
    for t in WEIGHTS:
        if t in s:
            v = s[t]
            lines.append(f"{t:<9}{v['cases']:>6}{v['runs']:>6}{v['score']:>8.1%}{v['se']:>7.1%}"
                         f"{v['tokens']:>8.0f}{v['budget_stops']:>9}")
    if "weighted" in s:
        lines.append(f"{'weighted':<21}{s['weighted']['score']:>8.1%}{s['weighted']['se']:>7.1%}")
    else:
        lines.append("weighted score needs all three tracks")
    if errors := len(rows) - len(graded):
        lines.append(f"WARNING: {errors} runs failed for technical reasons and are not scored")
    return "\n".join(lines)
