"""Compare settings that ran the same cases."""
import json
from collections import defaultdict
from math import sqrt
from pathlib import Path

from .tracks import WEIGHTS


def load_rates(path):
    rows = [r for r in map(json.loads, Path(path).read_text().splitlines()) if "grade" in r]
    hits = defaultdict(list)
    for r in rows:
        hits[r["track"], r["id"], r["lang"]].append(bool(r["grade"]["ok"]))
    return rows, {k: sum(v) / len(v) for k, v in hits.items()}


def _mean_se(xs):
    m = sum(xs) / len(xs)
    return m, sqrt(sum((x - m) ** 2 for x in xs) / max(1, len(xs) - 1) / len(xs))


def compare(paths: list[str]) -> tuple[str, str]:
    """Return the table and the path with the best weighted score. The first path is the baseline."""
    runs = {p: load_rates(p) for p in paths}
    shared = set.intersection(*(set(rate) for _, rate in runs.values()))
    lines = [f"Score on the {len(shared)} cases that every setting has finished (all languages together)",
             f"{'setting':<24}" + "".join(f"{t:>9}" for t in WEIGHTS) + f"{'weighted':>10}{'change':>9}{'+/-':>7}{'cut off':>9}{'tokens':>8}"]
    base, best, top = runs[paths[0]][1], paths[0], -1.0
    for p in paths:
        rows, rate = runs[p]
        cells, total, change, var = "", 0.0, 0.0, 0.0
        for t, w in WEIGHTS.items():
            keys = [k for k in shared if k[0] == t]
            if not keys:
                return "No case of the track " + t + " is finished in every setting yet", paths[0]
            score = sum(rate[k] for k in keys) / len(keys)
            d, se = _mean_se([rate[k] - base[k] for k in keys])  # same cases, so difficulty cancels out
            cells, total, change, var = cells + f"{score:>9.1%}", total + w * score, change + w * d, var + (w * se) ** 2
        mine = [r for r in rows if (r["track"], r["id"], r["lang"]) in shared]
        lines.append(f"{Path(p).stem:<24}{cells}{total:>10.1%}{change:>+9.1%}{sqrt(var):>7.1%}"
                     f"{sum(r['stop'] == 'budget' for r in mine) / len(mine):>9.0%}{sum(r['tokens'] for r in mine) / len(mine):>8.0f}")
        if total > top + 1e-9:
            best, top = p, total
    lines.append("A change smaller than about twice its +/- can be luck.")
    return "\n".join(lines), best
