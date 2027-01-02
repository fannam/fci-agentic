"""Counting problems that need more than a standard one-line recurrence."""
from collections import defaultdict
from functools import cache


def _grid(h, w, blocked):
    cells = [(r, c) for r in range(h) for c in range(w) if (r, c) not in blocked]
    edges = [(a, b) for a in cells for b in ((a[0], a[1] + 1), (a[0] + 1, a[1])) if b in set(cells)]
    last = {v: i for i, e in enumerate(edges) for v in e}
    return cells, edges, last


def _join(state, u, v):
    """Use edge u-v. state maps each open vertex to the other end of its path (itself if unused, None if full)."""
    s = dict(state)
    a, b = s[u], s[v]
    s[u] = s[v] = None
    for x, y in ((a, b), (b, a)):
        if x in s:
            s[x] = y
    return s


def grid_paths(h, w, blocked):
    cells, edges, last = _grid(h, w, blocked)
    ends = {cells[0], cells[-1]}
    states = {(): 1}
    for i, (u, v) in enumerate(edges):
        new = defaultdict(int)
        for key, n in states.items():
            s = dict(key)
            s.setdefault(u, u), s.setdefault(v, v)
            options = [s]
            usable = all(s[x] is not None and not (x in ends and s[x] != x) for x in (u, v))
            if usable and s[u] != v:
                options.append(_join(s, u, v))
                for x, y in ((u, s[u]), (v, s[v])):  # an end of the whole path stays an end
                    if x in ends:
                        options[1][x] = s[v] if x == u else s[u]
            for o in options:
                ok = True
                for x in (u, v):
                    if last[x] == i:
                        m = o.pop(x)
                        ok &= (m is not None and m != x) if x in ends else m is None or m == x
                if ok:
                    new[tuple(sorted(o.items()))] += n
        states = new
    return sum(states.values())


def grid_loops(h, w, blocked):
    """Hamiltonian cycles."""
    cells, edges, last = _grid(h, w, blocked)
    states, total, entered = {(): 1}, 0, set()
    for i, (u, v) in enumerate(edges):
        entered |= {u, v}
        new = defaultdict(int)
        for key, n in states.items():
            s = dict(key)
            s.setdefault(u, u), s.setdefault(v, v)
            options = [s]
            if s[u] is not None and s[v] is not None:
                if s[u] == v:
                    if len(entered) == len(cells) and all(m is None for x, m in s.items() if x not in (u, v)):
                        total += n
                else:
                    options.append(_join(s, u, v))
            for o in options:
                if all(o.pop(x) is None for x in (u, v) if last[x] == i):
                    new[tuple(sorted(o.items()))] += n
        states = new
    return total


def mixed_tilings(h, w, blocked):
    full = (1 << h * w) - 1
    shapes = [[(0, 1)], [(1, 0)], [(0, 1), (1, 0)], [(0, 1), (1, 1)], [(1, 0), (1, 1)], [(1, -1), (1, 0)]]

    @cache
    def go(used):
        if used == full:
            return 1
        r, c = divmod((~used & (used + 1)).bit_length() - 1, w)
        total = 0
        for shape in shapes:
            bits = 1 << r * w + c
            for dr, dc in shape:
                if r + dr >= h or not 0 <= c + dc < w:
                    break
                bits |= 1 << (r + dr) * w + c + dc
            else:
                if not used & bits:
                    total += go(used | bits)
        return total

    return go(sum(1 << r * w + c for r, c in blocked))


def equal_digit_sums(digits, factor, m):
    s = {(0, 0, 0): 1}
    for i in range(digits):
        t, place = defaultdict(int), pow(10, i, m)
        for (carry, diff, rem), n in s.items():
            for d in range(10):
                x = d * factor + carry
                t[x // 10, diff + d - x % 10, (rem + d * place) % m] += n
        s = t
    return sum(n for (carry, diff, rem), n in s.items() if rem == 0 and diff == sum(map(int, str(carry)))) - 1


def torus_colorings(h, w, q):
    def proper(a, b):
        """Proper colorings unchanged by the shift (a, b): color the orbits of cells instead."""
        name = {}
        for r in range(h):
            for c in range(w):
                x, y = r, c
                while (x, y) not in name:
                    name[x, y] = (r, c)
                    x, y = (x + a) % h, (y + b) % w
        near = defaultdict(set)
        for (r, c), me in name.items():
            for other in (name[(r + 1) % h, c], name[r, (c + 1) % w]):
                if other == me:
                    return 0
                near[me].add(other), near[other].add(me)
        order = sorted(near)
        pos = {v: i for i, v in enumerate(order)}
        until = {v: max([pos[v], *(pos[u] for u in near[v])]) for v in order}
        states, open_ = {(): 1}, []
        for i, v in enumerate(order):
            at = [j for j, u in enumerate(open_) if u in near[v]]
            now = open_ + [v]
            keep = [j for j, u in enumerate(now) if until[u] > i]
            new = defaultdict(int)
            for key, n in states.items():
                taken = {key[j] for j in at}
                for color in range(q):
                    if color not in taken:
                        full = key + (color,)
                        new[tuple(full[j] for j in keep)] += n
            states, open_ = new, [now[j] for j in keep]
        return sum(states.values())

    return sum(proper(a, b) for a in range(h) for b in range(w)) // (h * w)


def spread_permutations(n, gap):
    s = {(0, None): 1}
    for i in range(n):
        t = defaultdict(int)
        for (used, last), k in s.items():
            for v in range(n):
                if v != i and not used >> v & 1 and (last is None or abs(v - last) >= gap):
                    t[used | 1 << v, v] += k
        s = t
    return sum(s.values())


_EN_BLOCK = "A grid has {0} rows and {1} columns, numbered from 0. The cells (row, column) in {2} are blocked. "
_VI_BLOCK = "Một bảng có {0} hàng và {1} cột, đánh số từ 0. Các ô (hàng, cột) thuộc {2} bị chặn. "
FAMILIES = [
    (grid_paths, [(7, 7, ((1, 2), (3, 4), (5, 1))), (7, 8, ((2, 2), (4, 5)))],
     _EN_BLOCK + "A path starts in the top-left cell, moves between unblocked cells that share an edge, never visits a cell twice, and ends in "
                 "the bottom-right cell. It need not visit every cell. How many such paths are there?",
     _VI_BLOCK + "Một đường đi bắt đầu từ ô trên cùng bên trái, di chuyển giữa các ô không bị chặn có chung cạnh, không đi qua ô nào hai lần và kết "
                 "thúc ở ô dưới cùng bên phải. Đường đi không cần đi qua mọi ô. Có bao nhiêu đường đi như vậy?"),
    (grid_loops, [(7, 8, ((0, 0), (3, 4))), (8, 8, ((2, 3), (5, 5), (0, 7), (4, 2)))],
     _EN_BLOCK + "How many closed loops move between cells that share an edge and visit every unblocked cell exactly once? Loops that differ only in "
                 "starting cell or direction are the same.",
     _VI_BLOCK + "Có bao nhiêu chu trình khép kín di chuyển giữa các ô có chung cạnh và đi qua mỗi ô không bị chặn đúng một lần? Các chu trình chỉ khác "
                 "nhau ở ô bắt đầu hoặc chiều đi được coi là giống nhau."),
    (mixed_tilings, [(6, 7, ((2, 3), (4, 1))), (7, 8, ((1, 1), (3, 6), (5, 2)))],
     _EN_BLOCK + "In how many ways can all unblocked cells be covered exactly by 1 x 2 dominoes and L-shaped pieces of three cells (a 2 x 2 square "
                 "without one cell)? Pieces may be rotated and may not overlap or cover blocked cells. Any number of each piece may be used.",
     _VI_BLOCK + "Có bao nhiêu cách phủ kín tất cả các ô không bị chặn bằng các quân domino 1 x 2 và các quân hình chữ L gồm ba ô (hình vuông 2 x 2 bỏ đi "
                 "một ô)? Các quân có thể xoay, không được chồng lên nhau và không được phủ lên ô bị chặn. Được dùng số lượng tùy ý mỗi loại quân."),
    (equal_digit_sums, [(18, 7, 11), (22, 13, 17)],
     "How many integers n with 1 <= n < 10^{0} are divisible by {2} and have the same digit sum as {1}n?",
     "Có bao nhiêu số nguyên n với 1 <= n < 10^{0} chia hết cho {2} và có tổng các chữ số bằng tổng các chữ số của {1}n?"),
    (torus_colorings, [(4, 6, 3), (4, 5, 4)],
     "The cells of a {0} x {1} grid are colored with {2} colors. The grid wraps around: the top row touches the bottom row and the left column touches "
     "the right column. Cells sharing an edge, including across the wrap, have different colors. Two colorings are the same if one becomes the other by "
     "shifting all rows cyclically, all columns cyclically, or both. How many different colorings are there? Not every color has to be used.",
     "Các ô của một bảng {0} x {1} được tô bằng {2} màu. Bảng được nối vòng: hàng trên cùng kề với hàng dưới cùng và cột trái nhất kề với cột phải nhất. "
     "Các ô có chung cạnh, kể cả qua chỗ nối vòng, phải khác màu. Hai cách tô được coi là giống nhau nếu có thể biến cách này thành cách kia bằng cách dịch "
     "vòng tất cả các hàng, dịch vòng tất cả các cột, hoặc cả hai. Có bao nhiêu cách tô khác nhau? Không bắt buộc phải dùng mọi màu."),
    (spread_permutations, [(13, 3), (15, 4)],
     "How many permutations p of 1, 2, ..., {0} have p(i) != i for every i and |p(i+1) - p(i)| >= {1} for every i < {0}?",
     "Có bao nhiêu hoán vị p của 1, 2, ..., {0} thỏa mãn p(i) != i với mọi i và |p(i+1) - p(i)| >= {1} với mọi i < {0}?"),
]
