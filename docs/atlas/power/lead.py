"""Words around a picture of the board. They stand in two columns (or in two rows, above and below), and every line runs level and upright to its part:
round the other parts of the page, never over another line. All sizes are points of the screen."""
import heapq
import math

G, BEND = 6, 5                                                                  # one step of a line; what a turn costs, in steps


class Grid:
    """what a line costs on every place of the picture"""

    def __init__(self, w, h):
        self.nx, self.ny = math.ceil(w / G) + 2, math.ceil(h / G) + 2; self.c = [1.0] * (self.nx * self.ny)
        for x in range(self.nx):
            self.c[x] = self.c[(self.ny - 1) * self.nx + x] = 1e9
        for y in range(self.ny):
            self.c[y * self.nx] = self.c[y * self.nx + self.nx - 1] = 1e9

    def at(self, x, y):
        return min(max(int(y // G) + 1, 1), self.ny - 2) * self.nx + min(max(int(x // G) + 1, 1), self.nx - 2)

    def mid(self, i):
        return (i % self.nx - .5) * G, (i // self.nx - .5) * G

    def cells(self, r, grow=0):
        a, b = self.at(r[0] - grow, r[1] - grow), self.at(r[2] + grow - .01, r[3] + grow - .01); return [y * self.nx + x for y in range(a // self.nx, b // self.nx + 1) for x in range(a % self.nx, b % self.nx + 1)]

    def line(self, P):
        """the places a line of copper covers"""
        s = set()
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 3)); s.update(self.at(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(n + 1))
        return s


def field(g, c, src):
    """the cheapest way from a part to every place: states are places, first those a line runs through level, then upright"""
    N = len(c); F = [1e8] * (2 * N); P = [-1] * (2 * N); Q = []
    for s, z in src:
        if z < F[s]:
            F[s] = z; Q.append((z, s))
    heapq.heapify(Q); pop, push = heapq.heappop, heapq.heappush; nx = g.nx
    while Q:
        z, s = pop(Q)
        if z > F[s]:
            continue
        for t, y in (((s - N, z + BEND), (s - nx, z + c[s - N - nx]), (s + nx, z + c[s - N + nx])) if s >= N else ((s + N, z + BEND), (s - 1, z + c[s - 1]), (s + 1, z + c[s + 1]))):
            if y < F[t]:
                F[t] = y; P[t] = s; push(Q, (y, t))
    return F, P


def place(L, w, h, solid, frames, copper, xl, xr, low, high, fixed=None, rounds=3, bad=None, order=5):
    """L: [(key, height of the words, (x0, y0, x1, y1) of the part, point)]. solid: {key: rectangle} parts of the page. frames: {key: rectangle} groups.
    copper: [(points, cost)]. xl, xr: where the lines of the two columns begin. low, high: the heights the words may use.
    order: what it costs when the words do not stand in the order of their parts. bad: (key, side, y) -> what it costs more to have the words there. -> {key: (side, y of the words, [points of the line])}, what it costs"""
    g = Grid(w, h); N = len(g.c); base = g.c[:]
    for P, z in copper:
        for i in g.line(P):
            base[i] = max(base[i], 1 + z)
    il, ir = g.at(xl, 0) % g.nx, g.at(xr, 0) % g.nx
    for y in range(1, g.ny - 1):
        for x in range(1, g.nx - 1):
            if x < il or x > ir:
                base[y * g.nx + x] = 1e5
            elif x in (il, ir):
                base[y * g.nx + x] += 9
    H = {k: math.ceil((a + 9) / G) for k, a, *_ in L}; lo, hi = math.ceil(low / G), math.floor(high / G); cl, cr = g.at(xl, 0) % g.nx, g.at(xr, 0) % g.nx; want, F, P = {}, {}, {}; goal = {}

    def costs(k, r, point):
        c = base[:]
        for q, b in frames.items():
            if q != k:
                for i in g.cells(b):
                    c[i] = max(c[i], 14)
        for q, b in solid.items():
            for i in g.cells(b, 1 if q not in k.split() else -.4):
                c[i] = max(c[i], 70)
        return c

    def sources(r, point):
        if point:
            i = g.at((r[0] + r[2]) / 2, (r[1] + r[3]) / 2); return [(i, 0.), (i + N, 0.)]
        a, b = g.at(r[0] - .5, r[1]), g.at(r[2] + .5, r[3]); x0, y0, x1, y1 = a % g.nx, a // g.nx, b % g.nx, b // g.nx; S = []
        my, mx = (r[1] + r[3]) / 2, (r[0] + r[2]) / 2
        for y in range(y0, y1 + 1):
            v = (y - .5) * G
            if r[1] + 2 < v < r[3] - 2 or y0 == y1 or abs(v - my) <= G / 2:
                S += [(y * g.nx + x0, abs(v - my) / G * .35), (y * g.nx + x1, abs(v - my) / G * .35)]
        a, b = g.at(r[0], r[1] - .5), g.at(r[2], r[3] + .5)
        for x in range(x0, x1 + 1):
            v = (x - .5) * G
            if r[0] + 2 < v < r[2] - 2 or abs(v - mx) <= G / 2:
                S += [(a // g.nx * g.nx + x + N, abs(v - mx) / G * .35 + 1), (b // g.nx * g.nx + x + N, abs(v - mx) / G * .35 + 1)]
        return S
    for k, a, r, point in L:
        goal[k] = (r, point); F[k], P[k] = field(g, costs(k, r, point), sources(r, point)); W = []
        for s, x in ((0, cl), (1, cr)):                                          # the best row for the line at every height of the words
            col = [F[k][y * g.nx + x] if 0 < y < g.ny - 1 else 1e8 for y in range(g.ny + H[k])]; m = H[k] // 2; W.append([min((col[t + j] + abs(j - m) * .5, t + j) for j in range(1, max(2, H[k] - 1))) for t in range(g.ny - 1)])
            if bad:
                W[-1] = [(z + bad(k, s, (t - 1) * G), y) for t, (z, y) in enumerate(W[-1])]
        want[k] = W

    def column(Q, s):
        """the words of one side from above to below: where each stands best"""
        if not Q:
            return 0, {}
        T = range(lo + 1, hi + 2); best, back = [0.] * len(T), []
        for n, k in enumerate(Q):
            new, arg, m, am = [], [], 1e9, -1; prev = H[Q[n - 1]] if n else 0
            for i, t in enumerate(T):
                j = i - prev
                if n == 0:
                    m, am = 0., -1
                elif j >= 0 and best[j] < m:
                    m, am = best[j], j
                new.append(m + want[k][s][t][0] if t + H[k] <= hi + 2 else 1e9); arg.append(am)
            best = new; back.append(arg)
        i = min(range(len(T)), key=best.__getitem__); z = best[i]; out = {}
        for n in range(len(Q) - 1, -1, -1):
            out[Q[n]] = T[i]; i = back[n][i]
        return z, out

    def way(s, y, P):
        i = y * g.nx + (cr if s else cl); W = []
        while i != -1:
            W.append(i); i = P[i]
        return W
    memo = {}

    def total(A):
        """A: (left words, right words), each from above to below"""
        key = tuple(map(tuple, A))
        if key in memo:
            return memo[key]
        z, where, used = 0, {}, {}
        for s in (0, 1):
            a, o = column(A[s], s); z += a
            for k, t in o.items():
                y = want[k][s][t][1]; where[k] = (s, t, y)
                for i in {i % N for i in way(s, y, P[k])} if a < 1e8 else ():
                    z += 30 * (i in used); used[i] = k
        for a in A:                                                              # words in the order of their parts, if nothing speaks against it
            m = [(goal[k][0][1] + goal[k][0][3]) / 2 for k in a]; z += order * sum(u > v + 8 for i, u in enumerate(m) for v in m[i + 1:])
        memo[key] = z, where; return memo[key]
    fixed = fixed or {}; A = [[], []]
    for k in sorted(goal, key=lambda k: min(want[k][0], key=lambda q: q[0])[1]):
        s = fixed.get(k, int(min(want[k][1])[0] < min(want[k][0])[0])); A[s].append(k)
    best = total(A)[0]
    for _ in range(rounds):
        was = best
        for k in goal:
            for s in ((fixed[k],) if k in fixed else (0, 1)):
                B = [[q for q in A[0] if q != k], [q for q in A[1] if q != k]]
                for i in range(len(B[s]) + 1):
                    C = [B[0][:], B[1][:]]; C[s].insert(i, k); z = total(C)[0]
                    if z < best - .01:
                        best, A = z, C
        for k in goal:                                                           # two words change places
            for q in goal:
                if k < q and k not in fixed and q not in fixed:
                    C = [[q if v == k else k if v == q else v for v in a] for a in A]; z = total(C)[0]
                    if z < best - .01:
                        best, A = z, C
        if best > was - .01:
            break
    where = total(A)[1]; done = {k: {i % N for i in way(where[k][0], where[k][2], P[k])} for k in where}; path = {}
    for turn in (0, 1):                                                          # the lines once more, one after the other, round those that are drawn
        for k in sorted(where, key=lambda k: len(done[k])):
            c = costs(k, *goal[k]); s, t, _ = where[k]
            for q, W in done.items():
                if q != k:
                    for i in W:
                        c[i] += 60
                        for j in (i - 1, i + 1, i - g.nx, i + g.nx):
                            c[j] += 2.5
            a, b = field(g, c, sources(*goal[k])); x = cr if s else cl; m = H[k] // 2; y = min((a[(t + j) * g.nx + x] + abs(j - m) * .5, t + j) for j in range(1, max(2, H[k] - 1)))[1]; path[k] = way(s, y, b); done[k] = {i % N for i in path[k]}
    out = {}
    for k, (s, t, _) in where.items():
        pts = [g.mid(i % N) for i in path[k]]; r, point = goal[k]; x0, y0, x1, y1 = r; e = pts[-1]
        if point:
            e = (x0 + x1) / 2, (y0 + y1) / 2; p = pts[-2] if len(pts) > 1 else e; pts[-1] = (e[0], p[1]) if abs(p[1] - pts[-1][1]) < 1 else (p[0], e[1]); pts.append(e)
        elif path[k][-1] < N:                                                    # it comes level, from the left or from the right
            pts[-1] = (x0 if e[0] < (x0 + x1) / 2 else x1, e[1])
        else:
            pts[-1] = (e[0], y0 if e[1] < (y0 + y1) / 2 else y1)
        line = [pts[0]]
        for p, q in zip(pts[1:], pts[2:] + [None]):
            o = line[-1]
            if q is None or not (abs(o[0] - p[0]) < .01 and abs(p[0] - q[0]) < .01 or abs(o[1] - p[1]) < .01 and abs(p[1] - q[1]) < .01):
                line.append(p)
        out[k] = (s, (t - 1) * G, line)
    return out, best


def square(P, tol):
    """a track as level and upright pieces only: steps shorter than tol are taken out, both ends stay where they are"""
    L = []                                                                       # (level?, its height or its place), one after another, always in turn

    def put(lev, v):
        if L and L[-1][0] == lev:
            return
        L.append([lev, v])
    for a, b in zip(P, P[1:]):
        dx, dy = abs(b[0] - a[0]), abs(b[1] - a[1])
        if dx < .01 and dy < .01:
            continue
        if min(dx, dy) < .03 * max(dx, dy) + .01:
            put(dx > dy, a[1] if dx > dy else a[0])
        else:                                                                    # a slope or a piece of an arc: a corner
            lev = L[-1][0] if L else dx > dy; put(lev, a[1] if lev else a[0]); put(not lev, b[0] if lev else b[1])
    if not L:
        return list(P)
    L[0][1] = P[0][1] if L[0][0] else P[0][0]; end = P[-1]
    if len(L) == 1:
        L.append([not L[0][0], end[0] if L[0][0] else end[1]])
    want = end[1] if L[-1][0] else end[0]
    if abs(L[-1][1] - want) > .01:
        L += [[not L[-1][0], end[0] if L[-1][0] else end[1]]]
    while True:
        C = [P[0]] + [(b[1], a[1]) if a[0] else (a[1], b[1]) for a, b in zip(L, L[1:])] + [end]; D = [math.dist(a, b) for a, b in zip(C, C[1:])]; S = [(d, i) for i, d in enumerate(D) if 0 < i < len(L) - 1 and d < tol and len(L) > 3]
        if not S:
            return [q for i, q in enumerate(C) if not i or math.dist(q, C[i - 1]) > .01]
        _, i = min(S); first, last = i - 1 == 0, i + 1 == len(L) - 1
        if first and last:
            return C
        keep = L[i - 1] if first or not last and D[i - 1] >= D[i + 1] else L[i + 1]; L[i - 1:i + 2] = [keep]


def curve(P, r=6):
    """a line with round corners"""
    d = f"M{P[0][0]:.1f} {P[0][1]:.1f}"
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = math.dist(a, b), math.dist(b, c)
        if u < .1 or v < .1:
            continue
        m = min(r, u / 2, v / 2); p, q = [b[i] + (a[i] - b[i]) * m / u for i in (0, 1)], [b[i] + (c[i] - b[i]) * m / v for i in (0, 1)]; d += f"L{p[0]:.1f} {p[1]:.1f}Q{b[0]:.1f} {b[1]:.1f} {q[0]:.1f} {q[1]:.1f}"
    return d + f"L{P[-1][0]:.1f} {P[-1][1]:.1f}"
