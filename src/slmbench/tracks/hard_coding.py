"""Harder functions: advanced algorithms, or long exact specifications."""
import heapq
import re
from collections import defaultdict


def dynamic_components(n, ops):
    opened, spans, asks = {}, [], []
    for t, op in enumerate(ops):
        if op[0] == "count":
            asks.append(t)
            continue
        e = (min(op[1:]), max(op[1:]))
        if op[0] == "add":
            opened[e] = t
        else:
            spans.append((opened.pop(e), t, e))
    spans += [(t, len(ops), e) for e, t in opened.items()]
    size = max(1, len(ops))
    tree = defaultdict(list)
    for lo, hi, e in spans:
        lo, hi = lo + size, hi + size
        while lo < hi:
            if lo & 1:
                tree[lo].append(e)
                lo += 1
            if hi & 1:
                hi -= 1
                tree[hi].append(e)
            lo, hi = lo >> 1, hi >> 1
    # With a size that is not a power of two the tree is still right for leaf-to-root paths.
    parent, rank, groups = list(range(n)), [1] * n, n
    answer, asked = {}, set(asks)
    live = {t + size for t in asks}
    for v in sorted(live, reverse=True):
        while v > 1:
            v >>= 1
            live.add(v)

    def find(x):
        while parent[x] != x:
            x = parent[x]
        return x

    stack = [(1, False, 0)]
    undo = []
    while stack:
        v, leaving, mark = stack.pop()
        if leaving:
            while len(undo) > mark:
                x = undo.pop()
                rank[parent[x]] -= rank[x]
                parent[x] = x
                groups += 1
            continue
        if v not in live:
            continue
        stack.append((v, True, len(undo)))
        for a, b in tree.get(v, ()):
            a, b = find(a), find(b)
            if a != b:
                if rank[a] > rank[b]:
                    a, b = b, a
                parent[a] = b
                rank[b] += rank[a]
                undo.append(a)
                groups -= 1
        if v >= size:
            if v - size in asked:
                answer[v - size] = groups
        else:
            stack += [(2 * v, False, 0), (2 * v + 1, False, 0)]
    return [answer[t] for t in asks]


def repeated_substrings(s, k):
    link, length, nxt, count = [-1], [0], [{}], [0]
    last = 0
    for ch in s:
        cur = len(link)
        link.append(0), length.append(length[last] + 1), nxt.append({}), count.append(1)
        p = last
        while p != -1 and ch not in nxt[p]:
            nxt[p][ch] = cur
            p = link[p]
        if p != -1:
            q = nxt[p][ch]
            if length[q] == length[p] + 1:
                link[cur] = q
            else:
                new = len(link)
                link.append(link[q]), length.append(length[p] + 1), nxt.append(dict(nxt[q])), count.append(0)
                while p != -1 and nxt[p].get(ch) == q:
                    nxt[p][ch] = new
                    p = link[p]
                link[q] = link[cur] = new
        last = cur
    for v in sorted(range(1, len(link)), key=length.__getitem__, reverse=True):
        count[link[v]] += count[v]
    return sum(length[v] - length[link[v]] for v in range(1, len(link)) if count[v] >= k)


_REF = r"[A-Z]+[0-9]+"


def _cells(a, b):
    def split(x):
        m = re.match(r"([A-Z]+)(\d+)", x)
        col = 0
        for ch in m[1]:
            col = col * 26 + ord(ch) - 64
        return col, int(m[2])

    def name(col):
        out = ""
        while col:
            col, r = divmod(col - 1, 26)
            out = chr(65 + r) + out
        return out

    (c1, r1), (c2, r2) = split(a), split(b)
    return [name(c) + str(r) for c in range(min(c1, c2), max(c1, c2) + 1) for r in range(min(r1, r2), max(r1, r2) + 1)]


def sheet(cells, queries):
    parsed, needs = {}, {}
    for name, text in cells.items():
        if text.startswith("="):
            toks = re.findall(rf"(?:SUM|MAX)\({_REF}:{_REF}\)|{_REF}|\d+|[-+*()]", text)
            parsed[name] = toks
            needs[name] = {c for t in toks if t[0].isalpha()
                           for c in (_cells(*re.findall(_REF, t)) if "(" in t else [t]) if c in cells}
    value = {n: int(t) if re.fullmatch(r"-?\d+", t) else t for n, t in cells.items() if n not in parsed}
    users, left = defaultdict(list), {}
    for n, ds in needs.items():
        ds = {d for d in ds if d in parsed}
        left[n] = len(ds)
        for d in ds:
            users[d].append(n)
    ready = [n for n, k in left.items() if not k]
    bad = object()

    def compute(toks):
        out, ops = [], []
        rank = {"+": 1, "-": 1, "*": 2, "~": 3}

        def apply():
            op = ops.pop()
            b = out.pop()
            if op == "~":
                out.append(-b)
            else:
                a = out.pop()
                out.append(a + b if op == "+" else a - b if op == "-" else a * b)

        before = None
        for t in toks:
            if t == "(":
                ops.append(t)
            elif t == ")":
                while ops[-1] != "(":
                    apply()
                ops.pop()
            elif t in "+-*":
                if t == "-" and (before is None or before in "+-*("):
                    ops.append("~")
                else:
                    while ops and ops[-1] != "(" and rank[ops[-1]] >= rank[t]:
                        apply()
                    ops.append(t)
            elif t.isdigit():
                out.append(int(t))
            elif "(" in t:
                vals = [value[c] for c in _cells(*re.findall(_REF, t)) if c in value]
                if "#VALUE" in vals:
                    return bad
                vals = [v for v in vals if isinstance(v, int)]
                out.append(sum(vals) if t[0] == "S" else max(vals, default=0))
            else:
                v = value.get(t, 0)
                if not isinstance(v, int):
                    return bad
                out.append(v)
            before = t
        while ops:
            apply()
        return out[0]

    while ready:
        n = ready.pop()
        v = compute(parsed[n])
        value[n] = "#VALUE" if v is bad else v
        for u in users[n]:
            left[u] -= 1
            if not left[u]:
                ready.append(u)
    return [value.get(q, 0) if q not in parsed or q in value else "#CYCLE" for q in queries]


def finish_times(tasks, quantum):
    order = sorted(range(len(tasks)), key=lambda i: (tasks[i][0], i))
    queues, levels = defaultdict(list), []  # each queue is a heap of (place in line, task)
    left, done = [t[2] for t in tasks], [0] * len(tasks)
    now = front = back = k = 0

    def put(i, place):
        p = tasks[i][1]
        if not queues[p]:
            heapq.heappush(levels, -p)
        heapq.heappush(queues[p], (place, i))

    def arrive(limit):
        nonlocal k, back
        while k < len(order) and tasks[order[k]][0] <= limit:
            back += 1
            put(order[k], back)
            k += 1

    while k < len(order) or levels:
        if not levels:
            now = max(now, tasks[order[k]][0])
        arrive(now)
        p = -levels[0]
        _, i = heapq.heappop(queues[p])
        if not queues[p]:
            heapq.heappop(levels)
        end = now + min(quantum, left[i])
        preempted = False
        while k < len(order) and tasks[order[k]][0] < end:
            t, q, _ = tasks[order[k]]
            arrive(t)
            if any(-l > p for l in levels[:1]):
                end, preempted = t, True
                break
        left[i] -= end - now
        now = end
        if not left[i]:
            done[i] = now
        elif preempted:
            front -= 1
            put(i, front)
        else:
            arrive(now)
            back += 1
            put(i, back)
    return done


def best_projects(profit, needs):
    n = len(profit)
    S, T = n, n + 1
    g = [[] for _ in range(n + 2)]

    def edge(u, v, c):
        g[u].append([v, c, len(g[v])])
        g[v].append([u, 0, len(g[u]) - 1])

    for i, p in enumerate(profit):
        edge(S, i, p) if p > 0 else edge(i, T, -p)
    for a, b in needs:
        edge(a, b, 1 << 60)
    flow = 0
    while True:
        level = [-1] * (n + 2)
        level[S] = 0
        q = [S]
        for u in q:
            for v, c, _ in g[u]:
                if c and level[v] < 0:
                    level[v] = level[u] + 1
                    q.append(v)
        if level[T] < 0:
            return sum(p for p in profit if p > 0) - flow
        at, path = [0] * (n + 2), []
        u = S
        while True:
            if u == T:
                f = min(e[1] for e in path)
                flow += f
                for e in path:
                    e[1] -= f
                    g[e[0]][e[2]][1] += f
                j = next(j for j, e in enumerate(path) if not e[1])
                u = g[path[j][0]][path[j][2]][0]
                del path[j:]
            while at[u] < len(g[u]):
                e = g[u][at[u]]
                if e[1] and level[e[0]] == level[u] + 1:
                    break
                at[u] += 1
            if at[u] < len(g[u]):
                path.append(g[u][at[u]])
                u = path[-1][0]
            elif u == S:
                break
            else:
                e = path.pop()
                u = g[e[0]][e[2]][0]
                at[u] += 1


def close_tree_pairs(n, edges, k):
    g = [[] for _ in range(n)]
    for u, v, w in edges:
        g[u].append((v, w))
        g[v].append((u, w))
    gone, total = [False] * n, 0

    def pairs(ds):
        ds.sort()
        i, j, c = 0, len(ds) - 1, 0
        while i < j:
            if ds[i] + ds[j] <= k:
                c += j - i
                i += 1
            else:
                j -= 1
        return c

    def walk(root, d0):
        out, q = [], [(root, -1, d0)]
        for u, p, d in q:
            out.append(d)
            q += [(v, u, d + w) for v, w in g[u] if v != p and not gone[v]]
        return out, q

    todo = [0]
    while todo:
        root = todo.pop()
        _, q = walk(root, 0)
        size, heavy, center = {}, {}, root
        for u, p, _ in reversed(q):
            size[u] = size.get(u, 0) + 1
            if max(heavy.get(u, 0), len(q) - size[u]) * 2 <= len(q):
                center = u
                break
            if p >= 0:
                size[p] = size.get(p, 0) + size[u]
                heavy[p] = max(heavy.get(p, 0), size[u])
        total += pairs(walk(center, 0)[0])
        gone[center] = True
        for v, w in g[center]:
            if not gone[v]:
                total -= pairs(walk(v, w)[0])
                todo.append(v)
    return total


def kth_subsequence(s, k):
    n = len(s)
    cap = k + 1
    nxt = [{}]
    ways = [1] * (n + 1)  # distinct subsequences of s[i:], with the empty one
    for i in range(n - 1, -1, -1):
        nxt.append({**nxt[-1], s[i]: i})
    nxt.reverse()
    for i in range(n - 1, -1, -1):
        ways[i] = min(cap, 1 + sum(ways[j + 1] for j in nxt[i].values()))
    if k > ways[0] - 1:
        return ""
    i, out = 0, []
    while k:
        for ch in sorted(nxt[i]):
            w = ways[nxt[i][ch] + 1]
            if k <= w:
                out.append(ch)
                i = nxt[i][ch] + 1
                k -= 1
                break
            k -= w
    return "".join(out)


def g_dynamic(r, z):
    n, m = (r.randint(1, 5), r.randint(1, 14)) if z == 0 else (60, 300) if z == 1 else (15000, 24000)
    live, ops = [], []
    have = set()
    for _ in range(m):
        x = r.random()
        if x < 0.25 or n == 1:
            ops.append(["count"])
        elif x < 0.5 and live:
            j = r.randrange(len(live))
            live[j], live[-1] = live[-1], live[j]
            e = live.pop()
            have.discard(e)
            ops.append(["remove", *(e if r.random() < 0.5 else e[::-1])])
        else:
            e = tuple(sorted((r.randrange(n), r.randrange(n))))
            if e[0] != e[1] and e not in have:
                have.add(e)
                live.append(e)
                ops.append(["add", *e])
    return [n, ops]


def g_repeat(r, z):
    n = r.randint(1, 12) if z == 0 else 300 if z == 1 else 40000
    abc = r.choice(["a", "ab", "abc"]) if z < 2 else r.choice(["ab", "abcd"])
    return ["".join(r.choice(abc) for _ in range(n)), r.randint(1, 4)]


def g_sheet(r, z):
    cols, rows, n = ("ABC", 3, r.randint(1, 8)) if z == 0 else (["A", "B", "Z", "AA", "AB"], 12, 50) if z == 1 else (["A", "B", "C"], 3000, 0)
    names = [f"{c}{i}" for c in cols for i in range(1, rows + 1)]
    if z == 2:  # a chain too deep for plain recursion
        cells = {"A1": str(r.randint(-5, 5)), "B1": "=A3000-1", "C1": "=C3000+1", "C2": "=C1"}
        cells |= {f"A{i}": f"=A{i - 1}+{r.randint(0, 3)}" for i in range(2, 3001)}
        cells |= {f"C{i}": f"=C{i - 1}" for i in range(3, 3001)}
        return [cells, ["A3000", "B1", "C77", "B2", "A1500"]]

    def expr(d):
        x = r.random()
        if d == 0 or x < 0.3:
            return r.choice([str(r.randint(0, 9)), r.choice(names), r.choice(names)])
        if x < 0.45:
            return f"{r.choice(['SUM', 'MAX'])}({r.choice(names)}:{r.choice(names)})"
        if x < 0.55:
            return "-" + expr(0)
        if x < 0.7:
            return f"({expr(d - 1)})"
        return expr(d - 1) + r.choice("+-*") + expr(d - 1)
    cells = {c: r.choice([str(r.randint(-9, 9)), str(r.randint(-9, 9)), r.choice(["abc", "n/a"]), "=" + expr(2), "=" + expr(1)])
             for c in r.sample(names, min(n, len(names)))}
    return [cells, names if z == 0 else names[:40]]


def g_tasks(r, z):
    if z == 0:
        return [[[r.randint(0, 10), r.randint(1, 3), r.randint(1, 7)] for _ in range(r.randint(1, 5))], r.randint(1, 4)]
    n, big = (60, 10 ** 6) if z == 1 else (4000, 10 ** 9)
    return [[[r.randint(0, big), r.randint(1, 20), r.randint(1, big // 20)] for _ in range(n)], big // 100]


def g_projects(r, z):
    n = r.randint(1, 8) if z == 0 else 80 if z == 1 else 1200
    e = [[r.randrange(n), r.randrange(n)] for _ in range(n * (1 if z == 0 else 2))]
    return [[r.randint(-20, 20) for _ in range(n)], [x for x in e if x[0] != x[1]]]


def g_tree(r, z):
    n = r.randint(1, 8) if z == 0 else 200 if z == 1 else 12000
    path = r.random() < 0.5
    return [n, [[i, i - 1 if path else r.randrange(i), r.randint(0, 9)] for i in range(1, n)], r.randint(0, 25 if z == 0 else 200)]


def g_kth(r, z):
    n = r.randint(1, 8) if z == 0 else 60 if z == 1 else 3000
    return ["".join(r.choice("abcz") for _ in range(n)), r.randint(1, 60) if z == 0 else r.randint(1, 10 ** 15)]


PROBLEMS = [
    (dynamic_components, g_dynamic, "dynamic_components(n, ops)",
     "An undirected graph has nodes 0..n-1 and starts with no edges. `ops` is a list of [\"add\", u, v], [\"remove\", u, v] and [\"count\"]. An edge is "
     "only added when absent and only removed when present; u and v may come in either order. Return the number of connected components at each \"count\", "
     "in order. n <= 15,000 and up to 24,000 operations.",
     "Một đồ thị vô hướng có các đỉnh 0..n-1 và ban đầu không có cạnh nào. `ops` là danh sách các thao tác [\"add\", u, v], [\"remove\", u, v] và "
     "[\"count\"]. Một cạnh chỉ được thêm khi chưa có và chỉ bị xóa khi đang có; u và v có thể theo thứ tự bất kỳ. Trả về số thành phần liên thông tại mỗi "
     "thao tác \"count\", theo đúng thứ tự. n <= 15.000 và có tối đa 24.000 thao tác."),
    (repeated_substrings, g_repeat, "repeated_substrings(s, k)",
     "Return the number of distinct non-empty substrings of `s` that occur at least `k` times. Occurrences may overlap. len(s) <= 40,000.",
     "Trả về số xâu con liên tiếp khác rỗng, khác nhau của `s` xuất hiện ít nhất `k` lần. Các lần xuất hiện có thể chồng lên nhau. len(s) <= 40.000."),
    (sheet, g_sheet, "sheet(cells, queries)",
     "`cells` maps names such as \"B7\" or \"AA12\" to strings. A string starting with \"=\" is a formula; an optional minus sign followed by digits is an "
     "integer; anything else is text. Formulas use non-negative integers, + - *, unary minus, parentheses, cell names, and SUM(X:Y) or MAX(X:Y) over the "
     "rectangle with opposite corners X and Y, given in any order. * binds tighter than + and -; unary minus binds tightest. Return the values of the cells in "
     "`queries`:\n- A cell that is not in `cells` has value 0. A text cell has its text as value.\n- A formula cell on a cycle, or depending directly or "
     "indirectly on a cell on a cycle, has value \"#CYCLE\". Ranges depend on all their cells.\n- Otherwise, a formula has value \"#VALUE\" if it refers to a "
     "text cell by name, or if any cell it refers to, by name or in a range, has value \"#VALUE\".\n- SUM and MAX ignore text cells and missing cells; MAX of "
     "nothing is 0.\nChains of references can be 3,000 cells long.",
     "`cells` ánh xạ các tên ô như \"B7\" hoặc \"AA12\" tới các xâu. Xâu bắt đầu bằng \"=\" là công thức; dấu trừ (có thể có) theo sau bởi các chữ số là số "
     "nguyên; mọi xâu khác là văn bản. Công thức gồm các số nguyên không âm, + - *, dấu trừ một ngôi, dấu ngoặc, tên ô, và SUM(X:Y) hoặc MAX(X:Y) trên hình "
     "chữ nhật có hai góc đối diện là X và Y, theo thứ tự bất kỳ. * được ưu tiên hơn + và -; dấu trừ một ngôi có độ ưu tiên cao nhất. Trả về giá trị của các "
     "ô trong `queries`:\n- Ô không có trong `cells` có giá trị 0. Ô văn bản có giá trị là chính văn bản đó.\n- Ô công thức nằm trên một chu trình, hoặc phụ "
     "thuộc trực tiếp hay gián tiếp vào một ô nằm trên chu trình, có giá trị \"#CYCLE\". Một vùng phụ thuộc vào tất cả các ô của nó.\n- Nếu không, công thức "
     "có giá trị \"#VALUE\" nếu nó tham chiếu theo tên tới một ô văn bản, hoặc nếu bất kỳ ô nào nó tham chiếu, theo tên hay trong vùng, có giá trị "
     "\"#VALUE\".\n- SUM và MAX bỏ qua các ô văn bản và các ô không tồn tại; MAX của tập rỗng là 0.\nChuỗi tham chiếu có thể dài 3.000 ô."),
    (finish_times, g_tasks, "finish_times(tasks, quantum)",
     "One processor runs `tasks`, a list of [arrival, priority, work] with integers and work > 0. Each priority has its own queue, and the processor always "
     "takes the first task of the highest non-empty priority (larger number = higher). A task runs until it finishes, until it has run `quantum` time units "
     "since it was last taken, or until a task of strictly higher priority arrives. If the quantum ends and work remains, the task goes to the back of its "
     "queue. If it is interrupted by a higher priority, it goes to the front of its queue and gets a full quantum when taken again. New tasks join the back of "
     "their queue, lower index first when they arrive together. At one moment, things happen in this order: a task finishes, or else its quantum ends; new "
     "tasks join; the unfinished task whose quantum ended joins the back; the next task is taken. If a quantum ends just when a higher priority arrives, it counts as the "
     "quantum ending. Return each task's finish time, in input order. Up to 4,000 tasks; times up to 1,000,000,000.",
     "Một bộ xử lý chạy `tasks`, danh sách các phần tử [arrival, priority, work] gồm các số nguyên với work > 0. Mỗi mức ưu tiên có một hàng đợi riêng, và bộ "
     "xử lý luôn lấy công việc đầu tiên của mức ưu tiên cao nhất có hàng đợi không rỗng (số lớn hơn = ưu tiên cao hơn). Một công việc chạy cho đến khi hoàn "
     "thành, cho đến khi đã chạy `quantum` đơn vị thời gian kể từ lần được lấy gần nhất, hoặc cho đến khi có công việc với mức ưu tiên cao hơn hẳn xuất hiện. "
     "Nếu hết quantum mà vẫn còn việc, công việc về cuối hàng đợi của nó. Nếu bị ngắt bởi mức ưu tiên cao hơn, công việc về đầu hàng đợi của nó và được trọn "
     "một quantum khi được lấy lại. Công việc mới vào cuối hàng đợi của nó; nếu đến cùng lúc thì chỉ số nhỏ hơn vào trước. Tại cùng một thời điểm, mọi việc "
     "diễn ra theo thứ tự: công việc hoàn thành, hoặc nếu không thì hết quantum; các công việc mới vào hàng; công việc chưa xong vừa hết quantum vào cuối hàng; "
     "công việc tiếp theo được lấy. Nếu quantum hết đúng lúc có mức ưu tiên cao hơn xuất hiện thì tính là hết quantum. Trả về thời điểm hoàn thành của từng "
     "công việc theo thứ tự đầu vào. Có tối đa 4.000 công việc; thời gian tối đa 1.000.000.000."),
    (best_projects, g_projects, "best_projects(profit, needs)",
     "Project i gives profit[i], which may be negative. Each [a, b] in `needs` means that choosing a requires choosing b; requirements may form cycles. Choose any "
     "set of projects, possibly empty, that meets all requirements, and return the largest total profit. Up to 1,200 projects and 2,400 requirements.",
     "Dự án i mang lại lợi nhuận profit[i], có thể âm. Mỗi cặp [a, b] trong `needs` nghĩa là nếu chọn a thì phải chọn b; các yêu cầu có thể tạo thành chu trình. "
     "Hãy chọn một tập dự án bất kỳ, có thể rỗng, thỏa mãn mọi yêu cầu, và trả về tổng lợi nhuận lớn nhất. Có tối đa 1.200 dự án và 2.400 yêu cầu."),
    (close_tree_pairs, g_tree, "close_tree_pairs(n, edges, k)",
     "`edges` holds the n-1 edges [u, v, w] of a tree on nodes 0..n-1, with w >= 0. Return the number of pairs of different nodes whose distance, the sum of w on "
     "the path between them, is at most `k`. n <= 12,000, and the tree may be a single long path.",
     "`edges` gồm n-1 cạnh [u, v, w] của một cây có các đỉnh 0..n-1, với w >= 0. Trả về số cặp đỉnh khác nhau có khoảng cách, tức tổng các w trên đường đi giữa "
     "chúng, không vượt quá `k`. n <= 12.000, và cây có thể là một đường thẳng dài."),
    (kth_subsequence, g_kth, "kth_subsequence(s, k)",
     "Consider all distinct non-empty strings that are subsequences of `s`, in dictionary order (a prefix comes before its extensions). Return the k-th one, counting "
     "from 1, or \"\" if there are fewer than k. len(s) <= 3,000 and k <= 10^15.",
     "Xét tất cả các xâu khác rỗng, khác nhau là dãy con (không nhất thiết liên tiếp) của `s`, theo thứ tự từ điển (một tiền tố đứng trước các xâu mở rộng của "
     "nó). Trả về xâu thứ k, đếm từ 1, hoặc \"\" nếu có ít hơn k xâu. len(s) <= 3.000 và k <= 10^15."),
]
