"""Harder cases for all three tracks, meant to bring untouched Dory2.0 near its score on FPT's own test."""
from functools import cache

from . import Case, coding, hard_coding, hard_math, hard_tools, tools, vi


@cache
def _answer(fn, params):
    return fn(*params)


def hard(track, lang, seeds=range(4)):
    out = []
    if track == "math":
        for fn, params, en, vn in hard_math.FAMILIES:
            out += [math_case(fn, p, vn if lang == "vi" else en, i, lang) for i, p in enumerate(params)]
    elif track == "coding":
        out = [coding._case(fn, gen, sig, en, lang, vn) for fn, gen, sig, en, vn in hard_coding.PROBLEMS]
    else:
        for n in (10, 14, 18):
            for seed in seeds:
                made = hard_tools.generate(seed, n)
                out.append(tools.make_case(f"tools/batch{n}/{seed}", hard_tools.policy(seed, made[1], lang), made[0], made[2],
                                           hard_tools.REASONS, lang, show_day=False))
    for c in out:
        c.id = "hard/" + c.id
    return out


def math_case(fn, params, text, i, lang) -> Case:
    from .math import extract_int
    shown = ["{" + ", ".join(map(str, p)) + "}" if isinstance(p, tuple) else p for p in params]

    def grade(answer):
        got, want = extract_int(answer), _answer(fn, params)
        return {"ok": got == want, "got": str(got), "want": str(want)}

    end = vi.ANSWER if lang == "vi" else "Finish with one line: ANSWER: <integer>"
    return Case(f"math/{fn.__name__}/{i}", "math", text.format(*shown) + "\n\n" + end, lambda: ([], {}, grade), lang)
