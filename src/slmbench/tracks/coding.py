"""Function-writing problems graded on hidden tests, including inputs too big for naive solutions."""
import heapq
import random
import re
from bisect import bisect_right, insort
from collections import OrderedDict

from ..sandbox import grade_function
from . import Case, vi


def best_intervals(intervals, k):
    iv = sorted(intervals, key=lambda t: t[1])
    ends = [e for _, e, _ in iv]
    prev = [0] * (len(iv) + 1)
    for _ in range(k):
        cur = [0]
        for i, (s, _, w) in enumerate(iv):
            cur.append(max(cur[-1], prev[bisect_right(ends, s, 0, i)] + w))
        prev = cur
    return prev[-1]


def xor_pairs_below(a, limit):
    count, total = {}, 0
    for x in a:
        for b in range(20, -1, -1):
            if limit >> b & 1:  # same higher bits as limit, 0 at bit b
                total += count.get((b, (x ^ limit) >> b ^ 1), 0)
        for b in range(21):
            count[b, x >> b] = count.get((b, x >> b), 0) + 1
    return total


def coupon_path(n, edges, s, t, k):
    g = [[] for _ in range(n)]
    for u, v, w in edges:
        g[u].append((v, w))
        g[v].append((u, w))
    dist, q = {}, [(0, s, 0)]
    while q:
        d, u, used = heapq.heappop(q)
        if (u, used) in dist:
            continue
        dist[u, used] = d
        if u == t:
            return d
        for v, w in g[u]:
            if (v, used) not in dist:
                heapq.heappush(q, (d + w, v, used))
            if used < k and (v, used + 1) not in dist:
                heapq.heappush(q, (d + w // 2, v, used + 1))
    return -1


def evaluate(s):
    toks = re.findall(r"\d+|[-+*/^()]", s)
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else None

    def take():
        nonlocal pos
        pos += 1
        return toks[pos - 1]

    def add():
        v = mul()
        while peek() in ("+", "-"):
            v = v + mul() if take() == "+" else v - mul()
        return v

    def mul():
        v = unary()
        while peek() in ("*", "/"):
            if take() == "*":
                v *= unary()
            else:
                r = unary()
                v = abs(v) // abs(r) * (1 if (v < 0) == (r < 0) else -1)
        return v

    def unary():
        if peek() == "-":
            take()
            return -unary()
        return power()

    def power():
        if peek() == "(":
            take()
            v = add()
            take()
        else:
            v = int(take())
        if peek() == "^":
            take()
            v **= unary()
        return v

    return add()


def largest_rectangle(grid):
    best, h = 0, [0] * len(grid[0])
    for row in grid:
        h = [a + 1 if c == "1" else 0 for a, c in zip(h, row)]
        st = []
        for i, x in enumerate([*h, 0]):
            start = i
            while st and st[-1][1] >= x:
                start, y = st.pop()
                best = max(best, y * (i - start))
            st.append((start, x))
    return best


def distinct_subsequences(s, k):
    mod = 10 ** 9 + 7
    dp, last = [1] + [0] * k, {}
    for ch in s:
        old = last.get(ch, [0] * (k + 1))
        last[ch] = [0, *dp[:-1]]
        dp = [(a + b - c) % mod for a, b, c in zip(dp, last[ch], old)]
    return dp[k]


def cache_sim(capacity, ops):
    c, out = OrderedDict(), []
    for op in ops:
        now, key = op[1], op[2]
        live = key in c and c[key][1] > now
        if op[0] == "get":
            out.append(c[key][0] if live else -1)
            if live:
                c.move_to_end(key)
            continue
        if key in c:
            del c[key]
        elif len(c) >= capacity:
            for dead in [x for x, (_, exp) in c.items() if exp <= now]:
                del c[dead]
            if len(c) >= capacity:
                c.popitem(last=False)
        c[key] = (op[3], now + op[4])
    return out


def split_min_max(a, k, length):
    n = len(a)
    pre = [0]
    for x in a:
        pre.append(pre[-1] + x)

    def possible(cap):
        sets = [1] + [0] * n  # bitset of achievable part counts
        lo, window, counts = 0, 0, [0] * (k + 1)
        for i in range(length, n + 1):
            j = i - length
            for p in range(k + 1):
                counts[p] += sets[j] >> p & 1
            while lo <= j and pre[i] - pre[lo] > cap:
                for p in range(k + 1):
                    counts[p] -= sets[lo] >> p & 1
                lo += 1
            window = sum(1 << p for p in range(k + 1) if counts[p])
            sets[i] = window << 1 & ((1 << (k + 1)) - 1)
        return sets[n] >> k & 1

    lo, hi = 0, pre[-1]
    while lo < hi:
        mid = (lo + hi) // 2
        if possible(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo


def close_inversions(a, d):
    window, total = [], 0
    for j, x in enumerate(a):
        if j > d:
            old = a[j - d - 1]
            window.pop(bisect_right(window, old) - 1)
        total += len(window) - bisect_right(window, 2 * x)
        insort(window, x)
    return total


def task_order(n, deps):
    after, need = [[] for _ in range(n)], [0] * n
    for a, b in deps:
        after[a].append(b)
        need[b] += 1
    q, out = [i for i in range(n) if not need[i]], []
    heapq.heapify(q)
    while q:
        u = heapq.heappop(q)
        out.append(u)
        for v in after[u]:
            need[v] -= 1
            if not need[v]:
                heapq.heappush(q, v)
    return out if len(out) == n else []


# Input generators: size 0 is tiny (checked against brute force), 1 medium, 2 large.
def _n(r, size, small, mid, big):
    return r.randint(1, small) if size == 0 else mid if size == 1 else big


def g_intervals(r, z):
    out = []
    for _ in range(_n(r, z, 7, 200, 20000)):
        s = r.randint(0, 12 if z == 0 else 10 ** 6)
        out.append([s, s + r.randint(1, 6 if z == 0 else 10 ** 4), r.randint(1, 50)])
    return [out, r.randint(1, 4 if z == 0 else 12)]


def g_xor(r, z):
    m = 15 if z == 0 else 10 ** 6
    return [[r.randint(0, m) for _ in range(_n(r, z, 8, 500, 40000))], r.randint(0, m)]


def g_graph(r, z):
    n = _n(r, z, 5, 60, 4000) + 1
    e = [[r.randrange(n), r.randrange(n), r.randint(0, 20)] for _ in range(n * (1 if z == 0 else 3))]
    return [n, [x for x in e if x[0] != x[1]], 0, n - 1, r.randint(0, 3)]


def g_expr(r, z):
    def go(d):
        if d == 0 or r.random() < 0.15:
            return str(r.randint(1, 12))
        k = r.random()
        if k < 0.15:
            return "-" + go(d - 1)
        if k < 0.35:
            return "(" + go(d - 1) + ")"
        if k < 0.5:
            return f"{r.randint(1, 4)}^{r.randint(0, 3)}" + r.choice(["", "^2"])
        return go(d - 1) + r.choice([" + ", "-", " * ", "/"]) + go(d - 1)
    while True:
        s = go(3 if z == 0 else 6 if z == 1 else 10)
        try:
            if abs(evaluate(s)) < 10 ** 40:
                return [s]
        except ZeroDivisionError:
            pass


def g_grid(r, z):
    h, w = (r.randint(1, 5), r.randint(1, 5)) if z == 0 else (40, 40) if z == 1 else (500, 500)
    p = r.choice([0.6, 0.8, 0.95])
    return [["".join("1" if r.random() < p else "0" for _ in range(w)) for _ in range(h)]]


def g_subseq(r, z):
    n = _n(r, z, 9, 100, 2000)
    return ["".join(r.choice("abcd") for _ in range(n)), r.randint(0, min(n, 300))]


def g_cache(r, z):
    now, ops = 0, []
    for _ in range(_n(r, z, 12, 300, 5000)):
        now += r.randint(0, 3)
        key = f"k{r.randint(1, 4 if z == 0 else 40)}"
        ops.append(["get", now, key] if r.random() < 0.5 else
                   ["put", now, key, r.randint(0, 99), r.randint(1, 10 if z == 0 else 80)])
    return [r.randint(1, 3 if z == 0 else 20), ops]


def g_split(r, z):
    n = _n(r, z, 9, 100, 3000)
    k = r.randint(1, min(n, 8))
    return [[r.randint(0, 30) for _ in range(n)], k, r.randint(1, n // k)]


def g_inv(r, z):
    n = _n(r, z, 9, 300, 50000)
    return [[r.randint(-20, 20) if z == 0 else r.randint(-10 ** 6, 10 ** 6) for _ in range(n)], r.randint(1, n)]


def g_tasks(r, z):
    n = _n(r, z, 6, 100, 20000)
    p = r.sample(range(n), n)
    deps = []
    for _ in range(n * (1 if z == 0 else 2)):
        i, j = r.randrange(n), r.randrange(n)
        if i != j:
            deps.append([p[min(i, j)], p[max(i, j)]])
    if r.random() < 0.15 and deps:
        deps.append(deps[0][::-1])
    return [n, deps]


PROBLEMS = [
    (best_intervals, g_intervals, "best_intervals(intervals, k)",
     "`intervals` is a list of [start, end, weight] with start < end and weight > 0. Choose at most `k` "
     "intervals that do not overlap and return the largest possible total weight. Intervals that only touch "
     "(one ends where another starts) do not overlap. Up to 20,000 intervals, k <= 12."),
    (xor_pairs_below, g_xor, "xor_pairs_below(a, limit)",
     "Return the number of index pairs i < j with (a[i] XOR a[j]) < limit. Up to 40,000 values; values and "
     "limit are between 0 and 1,000,000."),
    (coupon_path, g_graph, "coupon_path(n, edges, s, t, k)",
     "An undirected graph has nodes 0..n-1 and `edges` [u, v, w] with w >= 0; parallel edges are possible. You "
     "hold `k` coupons. One coupon lowers the cost of one edge traversal from w to w // 2, and at most one "
     "can be used per traversal. Return the lowest cost from s to t, or -1 if t is unreachable. n <= 4,001, "
     "k <= 3."),
    (evaluate, g_expr, "evaluate(s)",
     "Evaluate an integer expression with + - * / ^, parentheses, unary minus and optional spaces. Precedence "
     "from highest: ^ (right-associative), unary minus, then * and / (left-associative), then + and - "
     "(left-associative). So -2^2 is -4. Unary minus may follow any operator, as in 2*-3. Division truncates "
     "toward zero. Exponents are never negative and there is no division by zero."),
    (largest_rectangle, g_grid, "largest_rectangle(grid)",
     "`grid` is a list of equal-length strings of '0' and '1'. Return the area of the largest axis-aligned "
     "rectangle containing only '1', or 0 if there is none. Up to 500 x 500."),
    (distinct_subsequences, g_subseq, "distinct_subsequences(s, k)",
     "Return the number of distinct strings of length exactly `k` that are subsequences of `s`, modulo "
     "1,000,000,007. The empty string counts once for k = 0. len(s) <= 2,000, k <= 300."),
    (cache_sim, g_cache, "cache_sim(capacity, ops)",
     "Simulate an LRU cache with expiry. Operations come in non-decreasing time order:\n"
     "- [\"put\", now, key, value, ttl]: store the value. It is live while time < now + ttl. If the key is "
     "already stored, even if expired, replace it without evicting anything. Otherwise, if the cache holds "
     "`capacity` entries, first delete all expired entries, and if it is still full delete the least recently "
     "used one. Expired entries use space until deleted this way.\n"
     "- [\"get\", now, key]: give the value if the key is stored and live, else -1.\n"
     "A put and a successful get both make the key most recently used. Return the list of results of all gets."),
    (split_min_max, g_split, "split_min_max(a, k, length)",
     "Split the list `a` of non-negative integers into exactly `k` contiguous parts, each with at least "
     "`length` elements, so that the largest part sum is as small as possible. Return that sum. "
     "len(a) <= 3,000, k <= 8, and k * length <= len(a)."),
    (close_inversions, g_inv, "close_inversions(a, d)",
     "Return the number of index pairs i < j with j - i <= d and a[i] > 2 * a[j]. Values may be negative. "
     "Up to 50,000 values."),
    (task_order, g_tasks, "task_order(n, deps)",
     "Tasks are numbered 0..n-1. Each [a, b] in `deps` means a must come before b; pairs may repeat. Return the "
     "lexicographically smallest valid order as a list, or [] if none exists. n <= 20,000."),
]


def build_tests(fn, gen, seed=0):
    r = random.Random(f"{fn.__name__}/{seed}")
    return [[args, fn(*args)] for z, count in ((0, 30), (1, 6), (2, 2)) for args in (gen(r, z) for _ in range(count))]


def extract_code(text: str) -> str:
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", text, re.S)
    return blocks[-1] if blocks else ""


def _case(fn, gen, signature, text, lang, text_vi=None):
    def grade(answer):
        code = extract_code(answer)
        if not code:
            return {"ok": False, "error": "no code block"}
        return grade_function(code, fn.__name__, build_tests(fn, gen))

    prompt = (f"Write a Python 3.12 function `{signature}`.\n\n{text}\n\nUse only the standard library. All hidden "
              "tests must pass, and they include large inputs. Finish with the complete solution in one ```python block.")
    if lang == "vi":
        prompt = vi.CODE_PROMPT.format(signature=signature, text=text_vi or vi.CODING[fn.__name__])
    return Case(f"coding/{fn.__name__}", "coding", prompt, lambda: ([], {}, grade), lang)


def cases(lang="en"):
    return [_case(*p, lang) for p in PROBLEMS]
