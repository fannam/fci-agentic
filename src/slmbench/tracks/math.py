"""Counting problems whose search space is far too large to enumerate."""
import re
from collections import defaultdict
from functools import cache
from itertools import product
from math import comb, gcd

from . import Case, vi


def binary_runs(n, k, m):
    s = {(0, 0): 1}
    for _ in range(n):
        t = defaultdict(int)
        for (run, ones), c in s.items():
            t[0, ones] += c
            if run + 1 < k:
                t[run + 1, (ones + 1) % m] += c
        s = t
    return sum(c for (_, ones), c in s.items() if ones == 0)


def domino(rows, cols):
    s = {0: 1}
    for _ in range(cols):
        for r in range(rows):
            t = defaultdict(int)
            for mask, c in s.items():
                if mask >> r & 1:
                    t[mask & ~(1 << r)] += c
                else:
                    t[mask | 1 << r] += c
                    if r + 1 < rows and not mask >> (r + 1) & 1:
                        t[mask | 1 << (r + 1)] += c
            s = t
    return s.get(0, 0)


def grid_colorings(rows, cols, q):
    columns = [c for c in product(range(q), repeat=rows) if all(a != b for a, b in zip(c, c[1:]))]
    nxt = {c: [d for d in columns if all(a != b for a, b in zip(c, d))] for c in columns}
    s = dict.fromkeys(columns, 1)
    for _ in range(cols - 1):
        t = defaultdict(int)
        for c, v in s.items():
            for d in nxt[c]:
                t[d] += v
        s = t
    return sum(s.values())


def cylinder_independent(ring, length):
    rows = [m for m in range(1 << ring) if not m & (m >> 1 | (m & 1) << (ring - 1))]
    s = dict.fromkeys(rows, 1)
    for _ in range(length - 1):
        s = {m: sum(v for p, v in s.items() if not p & m) for m in rows}
    return sum(s.values())


def near_permutations(n, k):
    s = {0: 1}
    for i in range(n):
        t = defaultdict(int)
        for used, c in s.items():
            for v in range(max(0, i - k), min(n, i + k + 1)):
                if not used >> v & 1:
                    t[used | 1 << v] += c
        s = t
    return sum(s.values())


def digit_strings(n, total, m):
    s = {(-1, 0, 0): 1}
    for _ in range(n):
        t = defaultdict(int)
        for (last, tot, rem), c in s.items():
            for d in range(10):
                if d != last and tot + d <= total:
                    t[d, tot + d, (rem * 10 + d) % m] += c
        s = t
    return sum(c for (_, tot, rem), c in s.items() if tot == total and rem == 0)


def necklaces(n, q, reds):
    fixed = 0
    for r in range(n):
        cycles = gcd(n, r)
        size = n // cycles
        if reds % size == 0:
            fixed += comb(cycles, reds // size) * (q - 1) ** (cycles - reds // size)
    return fixed // n


def lattice_turns(n, k, turns):
    s = {(0, 0, d, 0): 1 for d in "RU"}
    for _ in range(2 * n):
        t = defaultdict(int)
        for (x, y, d, c), v in s.items():
            for e in "RU":
                if x == y == 0 and e != d:
                    continue  # the first step fixes the starting direction
                X, Y, C = x + (e == "R"), y + (e == "U"), c + (e != d)
                if X <= n and Y <= n and Y <= X + k and C <= turns:
                    t[X, Y, e, C] += v
        s = t
    return sum(v for (_, _, _, c), v in s.items() if c == turns)


def box_distributions(n, boxes, lo, hi):
    @cache
    def f(left, b):
        if b == 0:
            return int(left == 0)
        return sum(comb(left, i) * f(left - i, b - 1) for i in range(lo, min(hi, left) + 1))
    return f(n, boxes)


def gap_subsets(n, gaps, m):
    width = max(gaps)
    s = {(0, 0): 1}
    for x in range(1, n + 1):
        t = defaultdict(int)
        for (recent, rem), c in s.items():  # bit i of recent: x-1-i was chosen
            t[(recent << 1) & ((1 << width) - 1), rem] += c
            if not any(recent >> (g - 1) & 1 for g in gaps):
                t[(recent << 1 | 1) & ((1 << width) - 1), (rem + x) % m] += c
        s = t
    return sum(c for (_, rem), c in s.items() if rem == 0)


FAMILIES = [
    (binary_runs, [(60, 4, 3), (95, 5, 7)],
     "How many binary strings of length {0} contain no {1} consecutive 1s and have a number of 1s "
     "divisible by {2}?"),
    (domino, [(6, 15), (7, 18)],
     "In how many ways can a {0} x {1} board be tiled completely with 1 x 2 dominoes? Dominoes may be "
     "placed horizontally or vertically. Rotations and reflections count as different tilings."),
    (grid_colorings, [(4, 9, 3), (4, 11, 4)],
     "Each cell of a grid with {0} rows and {1} columns gets one of {2} colors so that cells sharing an "
     "edge have different colors. How many colorings are there? Rotations and reflections count as different."),
    (cylinder_independent, [(7, 9), (9, 10)],
     "A graph has vertices (i, j) with 0 <= i < {0} and 0 <= j < {1}. Vertex (i, j) is adjacent to "
     "((i+1) mod {0}, j), and to (i, j+1) when j+1 < {1}. How many independent sets, including the "
     "empty set, does it have?"),
    (near_permutations, [(24, 3), (30, 4)],
     "How many permutations p of 1, 2, ..., {0} satisfy |p(i) - i| <= {1} for every i?"),
    (digit_strings, [(14, 60, 7), (18, 80, 13)],
     "How many strings of {0} decimal digits (leading zeros allowed) have digit sum exactly {1}, have no "
     "two equal adjacent digits, and represent an integer divisible by {2}?"),
    (necklaces, [(36, 4, 12), (60, 3, 24)],
     "Necklaces of {0} beads use {1} available colors, one of which is red. Two necklaces are the same if "
     "one is a rotation of the other; reflections are different. How many have exactly {2} red beads?"),
    (lattice_turns, [(22, 2, 15), (35, 3, 24)],
     "A path goes from (0,0) to ({0},{0}) with unit steps right or up. It never visits a point with "
     "y > x + {1}, and it changes direction exactly {2} times. How many such paths are there?"),
    (box_distributions, [(30, 8, 2, 6), (45, 9, 3, 7)],
     "In how many ways can {0} distinct balls be put into {1} distinct boxes so that every box gets at "
     "least {2} and at most {3} balls?"),
    (gap_subsets, [(60, (2, 5), 11), (80, (1, 4, 6), 17)],
     "How many subsets of {{1, 2, ..., {0}}}, including the empty set, have a sum divisible by {2} and "
     "contain no two elements whose difference is in the set {1}?"),
]


def extract_int(text: str) -> int | None:
    for pat in (r"ANSWER:\s*\**\s*\$?(-?[\d,]+)", r"\\boxed\{\s*(-?[\d,]+)\s*\}"):
        found = re.findall(pat, text)
        if found and (digits := found[-1].replace(",", "")) not in ("", "-"):
            return int(digits)
    return None


def _case(fn, params, text, i, lang):
    end = "Finish with one line: ANSWER: <integer>"
    if lang == "vi":
        text, end = vi.MATH[fn.__name__], vi.ANSWER
    shown = [("{" + ", ".join(map(str, p)) + "}") if isinstance(p, tuple) else p for p in params]
    want = fn(*params)

    def grade(answer):
        got = extract_int(answer)
        return {"ok": got == want, "got": str(got), "want": str(want)}

    return Case(f"math/{fn.__name__}/{i}", "math",
                text.format(*shown) + "\n\n" + end, lambda: ([], {}, grade), lang)


def cases(lang="en"):
    return [_case(fn, p, text, i, lang) for fn, params, text in FAMILIES for i, p in enumerate(params)]
