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


def language_gap(rows: list[dict]) -> dict | None:
    """Vietnamese minus English on cases run in both, so question difficulty cancels out."""
    rate = defaultdict(list)
    for r in rows:
        rate[r["id"], r.get("lang", "en")].append(bool(r["grade"]["ok"]))
    mean = {k: sum(v) / len(v) for k, v in rate.items()}
    diffs = [mean[i, "vi"] - m for (i, lang), m in mean.items() if lang == "en" and (i, "vi") in mean]
    if len(diffs) < 2:
        return None
    avg = sum(diffs) / len(diffs)
    return {"cases": len(diffs), "gap": avg,
            "se": sqrt(sum((d - avg) ** 2 for d in diffs) / (len(diffs) - 1) / len(diffs))}


def render(path: Path) -> str:
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    graded = [r for r in rows if "grade" in r]
    lines = [f"{path}", f"{'suite':<11}{'lang':<6}{'track':<9}{'cases':>6}{'runs':>6}{'score':>8}{'+/-':>7}"
                        f"{'tokens':>8}{'cut off':>9}"]
    groups, pairs = defaultdict(list), defaultdict(list)
    for r in graded:
        groups[r.get("suite", "ours"), r.get("lang", "en")].append(r)
        pairs[r.get("suite", "ours"), r["track"]].append(r)
    for (suite, lang), group in sorted(groups.items()):
        s = summarize(group)
        for t in WEIGHTS:
            if t in s:
                v = s[t]
                lines.append(f"{suite:<11}{lang:<6}{t:<9}{v['cases']:>6}{v['runs']:>6}{v['score']:>8.1%}{v['se']:>7.1%}"
                             f"{v['tokens']:>8.0f}{v['budget_stops']:>9}")
        if "weighted" in s:
            lines.append(f"{suite:<11}{lang:<6}{'weighted':<21}{s['weighted']['score']:>8.1%}{s['weighted']['se']:>7.1%}")
    gaps = [(k, g) for k, v in sorted(pairs.items()) if (g := language_gap(v))]
    if gaps:
        lines.append("\nVietnamese minus English, same cases:")
        lines += [f"{suite:<11}{t:<9}{g['cases']:>6} cases{g['gap']:>+8.1%} +/- {g['se']:.1%}" for (suite, t), g in gaps]
    by_phrase = defaultdict(list)
    for r in graded:
        if r.get("suite") in ("phrasing", "wording"):
            by_phrase[r["suite"], r["id"].split("/")[1], r["lang"]].append(r["grade"]["ok"])
    if by_phrase:
        lines.append("\nCorrect by wording of the limit:")
        for suite, name in dict.fromkeys((s, n) for s, n, _ in by_phrase):
            en, vn = (by_phrase.get((suite, name, k), []) for k in ("en", "vi"))
            lines.append(f"{suite:<11}{name:<14}English {sum(en)}/{len(en):<6}Vietnamese {sum(vn)}/{len(vn)}")
    if errors := len(rows) - len(graded):
        lines.append(f"WARNING: {errors} runs failed for technical reasons and are not scored")
    return "\n".join(lines)
