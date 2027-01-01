"""Check every reference answer against an independent brute force on small inputs."""
import random
from itertools import combinations, permutations, product

import pytest

from slmbench.tracks import coding as C
from slmbench.tracks import load
from slmbench.tracks import math as M
from slmbench.tracks import tools as T


def b_binary(n, k, m):
    return sum("1" * k not in (s := "".join(t)) and s.count("1") % m == 0 for t in product("01", repeat=n))


def b_domino(rows, cols):
    def go(free):
        if not free:
            return 1
        r, c = min(free)
        return sum(go(free - {(r, c), o}) for o in ((r + 1, c), (r, c + 1)) if o in free)
    return go(frozenset(product(range(rows), range(cols))))


def b_grid(rows, cols, q):
    cells = list(product(range(rows), range(cols)))
    return sum(all(g[r, c] != g.get((r + 1, c)) and g[r, c] != g.get((r, c + 1)) for r, c in cells)
               for v in product(range(q), repeat=len(cells)) for g in [dict(zip(cells, v))])


def b_cyl(ring, length):
    vs = list(product(range(ring), range(length)))
    edges = [((i, j), ((i + 1) % ring, j)) for i, j in vs] + [((i, j), (i, j + 1)) for i, j in vs if j + 1 < length]
    return sum(not any(on[a] and on[b] for a, b in edges)
               for v in product((0, 1), repeat=len(vs)) for on in [dict(zip(vs, v))])


def b_digits(n, total, m):
    return sum(sum(t) == total and all(a != b for a, b in zip(t, t[1:])) and int("".join(map(str, t))) % m == 0
               for t in product(range(10), repeat=n))


def b_neck(n, q, reds):
    return len({min(t[i:] + t[:i] for i in range(n)) for t in product(range(q), repeat=n) if t.count(0) == reds})


def b_paths(n, k, turns):
    total = 0
    for ups in combinations(range(2 * n), n):
        s = ["U" if i in ups else "R" for i in range(2 * n)]
        y = x = 0
        ok = True
        for ch in s:
            x, y = x + (ch == "R"), y + (ch == "U")
            ok &= y <= x + k
        total += ok and sum(a != b for a, b in zip(s, s[1:])) == turns
    return total


def b_gaps(n, gaps, m):
    return sum(sum(s) % m == 0 and not any(b - a in gaps for a, b in combinations(s, 2))
               for r in range(n + 1) for s in combinations(range(1, n + 1), r))


@pytest.mark.parametrize("fast,brute,params", [
    (M.binary_runs, b_binary, [(10, 3, 3), (12, 2, 2), (9, 4, 5)]),
    (M.domino, b_domino, [(2, 5), (3, 4), (4, 4), (3, 3)]),
    (M.grid_colorings, b_grid, [(2, 3, 3), (3, 3, 2), (2, 4, 3)]),
    (M.cylinder_independent, b_cyl, [(3, 3), (4, 3), (5, 2)]),
    (M.near_permutations, lambda n, k: sum(all(abs(v - i) <= k for i, v in enumerate(p))
                                           for p in permutations(range(n))), [(5, 1), (7, 2), (7, 3)]),
    (M.digit_strings, b_digits, [(3, 12, 7), (4, 15, 3), (5, 20, 13)]),
    (M.necklaces, b_neck, [(6, 3, 2), (8, 3, 4), (6, 4, 3)]),
    (M.lattice_turns, b_paths, [(4, 0, 3), (5, 1, 4), (5, 2, 5), (6, 2, 6)]),
    (M.box_distributions, lambda n, b, lo, hi: sum(all(lo <= t.count(i) <= hi for i in range(b))
                                                   for t in product(range(b), repeat=n)), [(7, 3, 1, 3), (8, 3, 2, 4)]),
    (M.gap_subsets, b_gaps, [(12, (2, 5), 11), (13, (1, 4, 6), 5), (10, (3,), 4)]),
])
def test_math(fast, brute, params):
    for p in params:
        assert fast(*p) == brute(*p), p


def c_intervals(iv, k):
    return max(sum(w for *_, w in s) for r in range(min(k, len(iv)) + 1) for s in combinations(iv, r)
               if all(a[1] <= b[0] or b[1] <= a[0] for a, b in combinations(s, 2)))


def c_coupon(n, edges, s, t, k):
    inf = float("inf")
    d = [[0 if v == s else inf for v in range(n)] for _ in range(k + 1)]
    for _ in range(n * (k + 1) + 1):
        for a, b, w in edges:
            for u, v in ((a, b), (b, a)):
                for j in range(k + 1):
                    d[j][v] = min(d[j][v], d[j][u] + w, d[j - 1][u] + w // 2 if j else inf)
    best = min(row[t] for row in d)
    return -1 if best == inf else best


def c_rect(g):
    H, W = len(g), len(g[0])
    return max([0] + [(b - a) * (d - c) for a in range(H) for b in range(a + 1, H + 1) for c in range(W)
                      for d in range(c + 1, W + 1) if all("0" not in row[c:d] for row in g[a:b])])


def c_split(a, k, length):
    n = len(a)
    cuts = ([0, *c, n] for c in combinations(range(1, n), k - 1))
    return min(max(sum(a[x:y]) for x, y in zip(c, c[1:])) for c in cuts
               if all(y - x >= length for x, y in zip(c, c[1:])))


def c_tasks(n, deps):
    return next((list(p) for p in permutations(range(n)) if all(p.index(a) < p.index(b) for a, b in deps)), [])


def c_cache(cap, ops):
    store, used, out = {}, {}, []
    for tick, op in enumerate(ops):
        now, key = op[1], op[2]
        if op[0] == "get":
            ok = key in store and store[key][1] > now
            out.append(store[key][0] if ok else -1)
            if ok:
                used[key] = tick
            continue
        if key not in store and len(store) == cap:
            store = {a: b for a, b in store.items() if b[1] > now}
            if len(store) == cap:
                del store[min(store, key=used.get)]
        store[key], used[key] = (op[3], now + op[4]), tick
    return out


BRUTE = {
    "best_intervals": c_intervals,
    "xor_pairs_below": lambda a, lim: sum(x ^ y < lim for x, y in combinations(a, 2)),
    "coupon_path": c_coupon,
    "largest_rectangle": c_rect,
    "distinct_subsequences": lambda s, k: len(set(combinations(s, k))) % (10 ** 9 + 7),
    "cache_sim": c_cache,
    "split_min_max": c_split,
    "close_inversions": lambda a, d: sum(a[i] > 2 * a[j] for i, j in combinations(range(len(a)), 2) if j - i <= d),
    "task_order": c_tasks,
}


@pytest.mark.parametrize("fn,gen", [p[:2] for p in C.PROBLEMS if p[0].__name__ in BRUTE])
def test_coding(fn, gen):
    r = random.Random(1)
    for _ in range(150):
        args = gen(r, 0)
        assert fn(*args) == BRUTE[fn.__name__](*args), args


class Num(int):
    """Lets Python's own parser act as the second opinion for evaluate()."""
    def __add__(s, o): return Num(int(s) + int(o))
    def __sub__(s, o): return Num(int(s) - int(o))
    def __mul__(s, o): return Num(int(s) * int(o))
    def __neg__(s): return Num(-int(s))
    def __pow__(s, o): return Num(int(s) ** int(o))
    def __truediv__(s, o):
        q = abs(int(s)) // abs(int(o))
        return Num(q if (s < 0) == (o < 0) else -q)


def test_evaluate():
    import re
    r = random.Random(1)
    for s in ["-2^2", "2*-3", "7/-2", "2^3^2", "-(3-5)*2"] + [C.g_expr(r, z)[0] for z in (0, 1) for _ in range(150)]:
        assert C.evaluate(s) == eval(re.sub(r"\d+", r"Num(\g<0>)", s).replace("^", "**")), s


def test_tools_cases_depend_on_order():
    for n in (8, 12, 16, 20):
        for seed in range(5):
            claims, rules, want = T.generate(seed, n)
            assert len({c["id"] for c in claims}) == n == len(want)
            naive = T.solve(claims, rules, stateless=True)
            assert sum(want[i] != naive[i] for i in want) >= 3


def test_tools_perfect_and_imperfect_play():
    for case in T.cases():
        _, h, grade = case.start()
        n, seed = int(case.id.split("/")[1][6:]), int(case.id.split("/")[2])
        want = T.generate(seed, n)[2]
        decisions = [{"claim_id": i, "decision": d, "reason": r} for i, (d, r) in want.items()]
        h["submit_decisions"](decisions[:-1])
        assert not grade("")["ok"]
        h["submit_decisions"](decisions[-1:])
        assert grade("")["ok"]
        assert not case.start()[2]("")["ok"], "state leaked between runs"


def test_answer_parsing():
    assert M.extract_int("ANSWER: 5\nno wait\nANSWER: **1,234**") == 1234
    assert M.extract_int(r"so \boxed{77}") == 77
    assert M.extract_int("it is 12") is None
    assert C.extract_code("```python\na\n```\ntext\n```python\nb\n```") == "b\n"


def test_case_counts_and_unique_ids():
    ids = [c.id for t in ("coding", "math", "tools") for c in load(t)]
    assert len(ids) == len(set(ids)) == 50


def test_vietnamese_cases_match_english():
    """Same IDs, and no number lost in translation (1.000 in Vietnamese is 1,000 in English)."""
    import re
    import unicodedata
    nums = lambda s: sorted(re.findall(r"\d+", re.sub(r"(?<=\d)[.,](?=\d{3})", "", s.replace("zero", "0"))))
    for t in ("coding", "math", "tools"):
        en, vi = load(t), load(t, "vi")
        assert [c.id for c in en] == [c.id for c in vi]
        for a, b in zip(en, vi):
            assert b.lang == "vi" and unicodedata.is_normalized("NFC", b.prompt) and a.prompt != b.prompt
            assert set(nums(a.prompt)) == set(nums(b.prompt)), a.id
