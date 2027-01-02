"""Lines from words to their parts: thin, level and upright, round every other part, never through words. All sizes are points of the screen."""
import heapq
import itertools
import math

import numpy as np

S, TURN = 4, 7                                                                  # one step of a line; what a turn costs, in steps
WALL = 1e5


class Maze:
    def __init__(self, w, h, y0=0):
        self.nx, self.ny = int(w // S) + 1, int(h // S) + 1; self.c = np.ones((self.ny, self.nx)); self.c[[0, -1], :] = WALL; self.c[:, [0, -1]] = WALL
        if y0:
            self.c[:int(y0 // S) + 1, :] = WALL

    def cells(self, b, r=0):
        return slice(max(0, int((b[1] - r) // S)), min(self.ny, int((b[3] + r) // S) + 1)), slice(max(0, int((b[0] - r) // S)), min(self.nx, int((b[2] + r) // S) + 1))

    def rect(self, b, z, r=0):
        q = self.cells(b, r); self.c[q] = np.maximum(self.c[q], z)

    def line(self, P, r, z):
        for (ax, ay), (bx, by) in zip(P, P[1:]):
            n = max(1, int(math.hypot(bx - ax, by - ay) / S))
            for i in range(n + 1):
                x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n; self.rect((x, y, x, y), z, r)

    def go(self, src, goals, own=()):
        """src: [(x, y, cost)] where the line may begin, goals: [(box, name)] the parts to reach, own: boxes that cost nothing -> (corners, name of the part) or None"""
        nx, ny, c = self.nx, self.ny, self.c; end = {}
        for b, name in goals:
            q = self.cells(b); mx, my = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            for y in range(q[0].start, q[0].stop):
                for x in range(q[1].start, q[1].stop):
                    end.setdefault((x, y), (name, .25 * min(abs(x * S + S / 2 - mx), abs(y * S + S / 2 - my)) / S))
        if not end:
            return None
        X0, X1, Y0, Y1 = min(x for x, _ in end), max(x for x, _ in end), min(y for _, y in end), max(y for _, y in end); far = lambda x, y: max(0, X0 - x, x - X1) + max(0, Y0 - y, y - Y1)
        H, D, back, n = [], {}, {}, itertools.count()
        for x, y, z in src:
            x, y = min(max(int(x // S), 1), nx - 2), min(max(int(y // S), 1), ny - 2)
            for d in (0, 1):
                if z < D.get((x, y, d), 1e9):
                    D[x, y, d] = z; back[x, y, d] = None; heapq.heappush(H, (z + far(x, y), next(n), x, y, d))
        best = None
        while H:
            f, _, x, y, d = heapq.heappop(H); z = D[x, y, d]
            if best and f >= best[0]:
                break
            if f > z + far(x, y) + 1e-9:
                continue
            if (x, y) in end and back[x, y, d] is not None:
                name, e = end[x, y]
                if not best or z + e < best[0]:
                    best = (z + e, (x, y, d), name)
                continue
            for u, v, e in ((1, 0, 0), (-1, 0, 0), (0, 1, 1), (0, -1, 1)):
                a, b = x + u, y + v
                if 0 <= a < nx and 0 <= b < ny:
                    t = z + (1. if (a, b) in end else c[b, a]) + (TURN if e != d else 0)
                    if t < D.get((a, b, e), 1e9) and t < WALL:
                        D[a, b, e] = t; back[a, b, e] = (x, y, d); heapq.heappush(H, (t + far(a, b), next(n), a, b, e))
        if not best:
            return None
        P, q = [], best[1]
        while q:
            P.append((q[0] * S + S / 2, q[1] * S + S / 2)); q = back[q]
        P = P[::-1]; out = P[:1]
        for a, b in zip(P[1:], P[2:] + [None]):
            o = out[-1]
            if b is None or not (o[0] == a[0] == b[0] or o[1] == a[1] == b[1]):
                out.append(a)
        return out, best[2], best[0]

    def lay(self, P):
        """the next lines keep away from this one"""
        self.line(P, S + 1, 7); self.line(P, 0, 45)


def along(P):
    """every step of a line, as places where another one may begin"""
    out = []
    for (ax, ay), (bx, by) in zip(P, P[1:]):
        n = max(1, int(math.hypot(bx - ax, by - ay) / S)); out += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n, 0) for i in range(n + 1)]
    return out


def doors(R, sides="lrtb"):
    """where a line may leave its words: the middle of a side is best; a large letter: only there, from the edge itself"""
    if sides.isupper():
        x0, y0, x1, y1 = R; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; return [{"L": (x0 - 2.5 * S, my, 0), "R": (x1 + 2.5 * S, my, 0), "T": (mx, y0 - 2.5 * S, 0), "B": (mx, y1 + 2.5 * S, 0)}[sides]]
    x0, y0, x1, y1 = R; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; out = []
    for s, x in (("l", x0 - S), ("r", x1 + S)):
        if s in sides:
            out += [(x, y, abs(y - my) * .12) for y in np.arange(my, y1 - 5, S)] + [(x, y, abs(y - my) * .12) for y in np.arange(my - S, y0 + 5, -S)]
    for s, y in (("t", y0 - S), ("b", y1 + S)):
        if s in sides:
            out += [(x, y, abs(x - mx) * .05) for x in np.arange(mx, x1 - 5, S)] + [(x, y, abs(x - mx) * .05) for x in np.arange(mx - S, x0 + 5, -S)]
    return out


def leaders(words, boxes, ways, w, h, y0=0, others=(), rounds=2, solid=None):
    """words: [(key, rectangle, [parts], sides)], boxes: {part: box}, ways: lines of the current, others: more rectangles nobody may cross.
    solid: {part: [boxes]}, its body and its pads: there the lines end.
    -> {key: [line to every part of the words]}. The first line of a key begins at the words, the others leave it on the way"""
    base = Maze(w, h, y0)
    parts_ = [b for r, b in boxes.items() if " " not in r]                       # a name with a space is a frame round several parts: free to cross
    for b in parts_:
        base.rect(b, 3, 5)
    for b in parts_:
        base.rect(b, 30)
    for P in ways:
        base.line(P, 4, 5)
    for _, R, *_ in words:
        base.rect(R, WALL, 1)
    for R in others:
        base.rect(R, WALL, 1)
    gap = lambda R, b: math.hypot(max(0, b[0] - R[2], R[0] - b[2]), max(0, b[1] - R[3], R[1] - b[3])); order = sorted(words, key=lambda q: min(gap(q[1], boxes[r]) for r in q[2])); done = {}
    for turn in range(rounds):
        for key, R, parts, sides in order:
            m = Maze.__new__(Maze); m.nx, m.ny, m.c = base.nx, base.ny, base.c.copy()
            for k, L in done.items():
                if k != key:
                    for P in L:
                        m.lay(P)
            left, tree, src, cost = list(parts), [], doors(R, sides), m.c
            while left:
                m.c = cost.copy()
                for r in left if solid else ():                                  # from the edge of its box to the body it costs nothing
                    m.c[m.cells(boxes[r], -1)] = 1
                got = m.go(src, [(b, r) for r in left for b in (solid[r] if solid else [boxes[r]])])
                if not got:
                    break
                P, r, z = got; tree.append(P); left.remove(r); src = [q for P in tree for q in along(P)[2:-1]] or src
            done[key] = tree
    return done
