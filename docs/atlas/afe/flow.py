"""Direction of every wire: from the source to the receivers. Used by the viewer for the moving arrows.

A net is a graph: ends of wires or tracks, junctions, pins, pads, vias, copper areas. The sources come from walks.py. Every piece between two
joints gets a direction: away from the sources, and where several sources meet, towards the receiver. A branch that ends in a capacitor or
a resistor to a supply gets no arrows. On the board the graph is also a check: every pad of a net must be reached.
"""
import collections
import heapq
import math
import re

GRID = 40                                                                       # 0.4 mm cells for the search of neighbours, board in 0.01 mm


def spare(net, q):
    """the section of the range switch that leads nowhere: it takes the output of the amplifier, and nothing goes through it"""
    return net.endswith("/OUT") and re.fullmatch(r"U\d+04", q[0]) and q[1] == "9"


def still(net, q, src):
    """a pin that takes nothing worth an arrow: a capacitor beside a resistor where several ways meet, and the resistor that only holds SENSE while the line is off, and the two branches of the line that carry no current"""
    return q[0][0] == "C" and len(src) > 1 or net.endswith("/SENSE") and re.fullmatch(r"R\d+12", q[0]) or bool(re.search(r"/LINE\d+$", net) and re.fullmatch(r"R\d+13|U\d+05", q[0]))


def ends(net, src, main, pins, nets, value, supply):
    """receivers of a net, the most important first; parts that only lead to a supply are left out unless there is nothing else"""
    rest = [(a, b) for a, b, _ in nets[net] if (a, b) not in src]; real = []
    for a, b in rest:
        others = {n for p, n in pins[a].items() if p != b and n != net}
        if a[0] in "RCD" and not a.startswith("RN") and others and others <= supply and net not in supply:
            continue
        if a[0] == "C" and net in supply:
            continue
        real.append((a, b))
    real = real or rest
    return ([main] if main else []) + [p for p in sorted(real, key=lambda p: (bool(spare(net, p)), p[0][0] not in "UJ", p[0] == "J201", p[0][0] == "C", len(p[0]), p[0], p[1])) if p != main]


def orient(edges, S, T):
    """edges [(a, b, length, payload)] of one connected piece; returns [(payload, reversed or None, distance at the start)]; None = no direction"""
    near = collections.defaultdict(list)
    for i, (a, b, w, _) in enumerate(edges):
        near[a].append((b, w, i)); near[b].append((a, w, i))
    out = [(e[3], None, 0) for e in edges]
    S, T = [s for s in S if s in near], [t for t in T if t in near]
    if not S or not T:
        return out
    dist, up, order, heap, tick = {}, {}, [], [(0., 0, S[0], None)], 0
    while heap:                                                                  # shortest ways from the first source
        d, _, a, i = heapq.heappop(heap)
        if a in dist:
            continue
        dist[a] = d; up[a] = i; order.append(a)
        for b, w, j in near[a]:
            if b not in dist:
                tick += 1; heapq.heappush(heap, (d + w, tick, b, (a, j)))
    ns, nt, top = collections.Counter(), collections.Counter(), collections.Counter()
    for s in S:
        ns[s] += 1
    for t in T:
        nt[t] += 1
    if T:
        top[T[0]] += 1
    tree = set(); far = max(dist.values())
    for a in reversed(order):
        if up[a] is None:
            continue
        b, i = up[a]; tree.add(i)
        if ns[a] == 0:
            way = 1 if nt[a] else 0
        elif nt[a] == 0:
            way = -1
        elif nt[a] == len(T):
            way = 1
        else:
            way = 1 if top[a] else -1
        ns[b] += ns[a]; nt[b] += nt[a]; top[b] += top[a]
        if way:
            p, q = (b, a) if way > 0 else (a, b)
            out[i] = (edges[i][3], edges[i][0] != p, dist[p] if way > 0 else far - dist[p])
    for i, (a, b, w, pay) in enumerate(edges):                                   # a loop: from the nearer end
        if i not in tree and a in dist and b in dist and a != b:
            out[i] = (pay, dist[a] > dist[b], min(dist[a], dist[b]))
    return out


def pieces(edges):
    """connected pieces of a list of edges"""
    near = collections.defaultdict(list)
    for i, e in enumerate(edges):
        near[e[0]].append(i); near[e[1]].append(i)
    left = set(range(len(edges)))
    while left:
        st, got = [left.pop()], []
        while st:
            i = st.pop(); got.append(i)
            for n in edges[i][:2]:
                for j in near[n]:
                    if j in left:
                        left.discard(j); st.append(j)
        yield [edges[i] for i in got]


# ---------------------------------------------------------------- schematic
def sheet(f, source, receiver, inner):
    """oriented pieces of wires [cluster, distance or -1, island, x, y, ...] of a .kicad_sch file, of its buses, and the island of a point.
    An island is what is joined by drawn lines; labels of one name join islands into a cluster.

    source[cluster], receiver[cluster]: points of the pins on this page that feed or take the net. inner(kind, cluster, point): what a sheet
    pin at this point leads to: 's' the source, 't' a receiver, '' neither. Labels and power symbols are the doors to the rest of the net."""
    on = lambda p, a, b: abs((b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])) < .02 and min(a[0], b[0]) - .01 <= p[0] <= max(a[0], b[0]) + .01 and min(a[1], b[1]) - .01 <= p[1] <= max(a[1], b[1]) + .01
    out = {"w": [], "b": []}
    marks = {l[2] for l in f.labels}; sp = {q for s in f.sheets for _, q in s["pins"]}; power = {p["at"] for s in f.symbols if s["power"] and s["value"] != "PWR_FLAG" for u in s["pins"].values() for p in u}
    taps = {b if any(on(a, c, d) for w in f.buses for c, d in zip(w, w[1:])) else a: (a if any(on(a, c, d) for w in f.buses for c, d in zip(w, w[1:])) else b) for a, b in f.entries}        # wire end of an entry -> its end on the bus
    isle, count, one = {}, [0], {}                                               # (kind, point) -> number of the piece; pieces joined by bus entries share `one`
    root = lambda i: i if one.get(i, i) == i else root(one[i])
    feeds = {}                                                                   # wire end of an entry: does this side feed the bus
    for kind, lines in (("w", f.wires), ("b", f.buses)):
        cut = set(f.dots) | marks | sp | (set(taps.values()) if kind == "b" else set()); edges = []; ends_ = {p for w in lines for p in (w[0], w[-1])} if kind == "b" else set()
        for w in lines:
            for a, b in zip(w, w[1:]):
                q = sorted({a, b} | {p for p in cut | ends_ if on(p, a, b)}, key=lambda p: math.dist(a, p))
                edges += [(p, r, math.dist(p, r), [*p, *r]) for p, r in zip(q, q[1:])]
        if kind == "w":
            edges += [(w, b, math.dist(w, b), [*w, *b]) for w, b in taps.items()]
        for part in pieces(edges):
            pts = {p for e in part for p in e[:2]}; count[0] += 1; isle.update({(kind, p): count[0] for p in pts}); c = f.cluster(kind, next(p for p in pts if (kind, p) in f.u.up)); pin = kind == "w"
            S = [p for p in source.get(c, []) if pin and p in pts] + [p for p in sorted(pts & sp) if inner(kind, c, p) == "s"]
            T = [p for p in receiver.get(c, []) if pin and p in pts] + [p for p in sorted(pts & sp) if inner(kind, c, p) == "t"]
            door = sorted((pts & marks) | (pts & power) | (pts & set(taps.values()) if pin else set()))
            if not pin:
                for w, b in sorted(taps.items()):
                    if b in pts:
                        (S if feeds.get(w) else T).append(b)
            if S:
                doors = [p for p in door if p not in S and p not in T]; main = receiver.get(c, [None])[0]
                T = doors + T if len(S) > 1 and doors and main not in T else T + doors                    # several sources meet: the wire runs to the way out, not to a capacitor beside a source
            else:
                S = [p for p in door if p not in T]
            if pin:
                for w, b in taps.items():
                    if w in pts:
                        feeds[w] = b not in S
            for q, back, d in orient(part, S, T):
                pts2 = [v for p in zip(q[::2], q[1::2]) for v in p]; pts2 = pts2[2:] + pts2[:2] if back else pts2
                out[kind].append([c, -1 if back is None else round(d, 1), count[0], *pts2])
    for w, b in taps.items():
        if ("w", w) in isle and ("b", b) in isle and root(isle["w", w]) != root(isle["b", b]):
            one[root(isle["w", w])] = root(isle["b", b])

    def island(kind, p):
        if (kind, p) not in isle:
            count[0] += 1; isle[kind, p] = count[0]
        return root(isle[kind, p])
    for q in out["w"] + out["b"]:
        q[2] = root(q[2])
    return out["w"], out["b"], island


# ---------------------------------------------------------------- board
def inside(p, ring):
    x, y = p; hit = False; n = len(ring) // 2
    for i in range(n):
        x0, y0, x1, y1 = ring[2 * i], ring[2 * i + 1], ring[(2 * i + 2) % (2 * n)], ring[(2 * i + 3) % (2 * n)]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def on_pad(p, q, m):
    x, y, w, h, a, round_ = q[2:8]; dx, dy = p[0] - x, p[1] - y
    if round_ and abs(w - h) < 2:
        return math.hypot(dx, dy) <= w / 2 + m
    t = math.radians(a); u, v = dx * math.cos(t) - dy * math.sin(t), dx * math.sin(t) + dy * math.cos(t)
    return abs(u) <= w / 2 + m and abs(v) <= h / 2 + m


def foot(p, a, b):
    """nearest point of a segment and its distance"""
    dx, dy = b[0] - a[0], b[1] - a[1]; l = dx * dx + dy * dy; t = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l)) if l else 0
    q = (round(a[0] + t * dx), round(a[1] + t * dy)); return q, math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def copper(net, tracks, vias, pads, areas, parts, last, S, T, plane=False):
    """oriented pieces of the tracks of one net [layer, width, distance or -1, points]; stops if a pad is not reached"""
    runs = [[l, w, [tuple(p[i:i + 2]) for i in range(0, len(p), 2)]] for l, w, p in tracks]; node = {}; joins = []
    pad_on = lambda q, l: q[8] in (l, -1)
    key = lambda l, p: node.setdefault((l, *p), ("t", l, *p))
    grid = collections.defaultdict(set)
    for i, (l, w, p) in enumerate(runs):
        for a, b in zip(p, p[1:]):
            for gx in range((min(a[0], b[0]) - 60) // GRID, (max(a[0], b[0]) + 60) // GRID + 1):
                for gy in range((min(a[1], b[1]) - 60) // GRID, (max(a[1], b[1]) + 60) // GRID + 1):
                    grid[l, gx, gy].add(i)
    cuts = collections.defaultdict(set)                                          # run -> points where something joins in the middle

    def meet(l, p, reach, name, own=-1):
        """join `name` to the runs that pass point p of layer l within `reach` (or their own half width)"""
        for i in grid[l, p[0] // GRID, p[1] // GRID]:
            if i == own:
                continue
            _, w, q = runs[i]; best = min((foot(p, a, b) for a, b in zip(q, q[1:])), key=lambda t: t[1])
            if best[1] <= max(reach, w / 2) + 1:
                cuts[i].add(best[0]); joins.append((name, key(l, best[0]), best[1]))
    for i, (l, w, p) in enumerate(runs):
        for e in (p[0], p[-1]):
            meet(l, e, 0, key(l, e), i)
    for i, v in enumerate(vias):
        for l in range(v[3], v[4] + 1):
            meet(l, (v[0], v[1]), v[2] / 2, ("v", i))
    for i, v in enumerate(vias):                                                 # stacked vias
        joins += [(("v", i), ("v", k), 0) for k in range(i) if abs(v[0] - vias[k][0]) < 60 and math.dist(v[:2], vias[k][:2]) <= (v[2] + vias[k][2]) / 2 and max(v[3], vias[k][3]) <= min(v[4], vias[k][4])]
    for j, q in enumerate(pads):
        for l in (range(last + 1) if q[8] == -1 else (q[8],)):                    # a through hole reaches every layer
            for i in {i for gx in range((q[2] - q[4]) // GRID, (q[2] + q[4]) // GRID + 1) for gy in range((q[3] - q[5]) // GRID, (q[3] + q[5]) // GRID + 1) for i in grid[l, gx, gy]}:
                r = runs[i][2]; hit = [p for p in r if on_pad(p, q, 1)]
                if hit:
                    c = min(hit, key=lambda p: math.dist(p, q[2:4])); cuts[i].add(c); joins.append((("p", j), key(l, c), 0))
                else:
                    c, d = min((foot(q[2:4], a, b) for a, b in zip(r, r[1:])), key=lambda t: t[1])
                    if on_pad(c, q, runs[i][1] / 2):
                        cuts[i].add(c); joins.append((("p", j), key(l, c), 0))
            for i, v in enumerate(vias):
                if abs(v[0] - q[2]) < 400 and v[3] <= l <= v[4] and on_pad(v[:2], q, v[2] / 2):
                    joins.append((("p", j), ("v", i), 0))
    look = []
    for k, (l, ring, *holes) in enumerate(areas):
        x0, x1, y0, y1 = min(ring[::2]), max(ring[::2]), min(ring[1::2]), max(ring[1::2]); sides = [((r[i], r[i + 1]), (r[(i + 2) % len(r)], r[(i + 3) % len(r)])) for r in (ring, *holes) for i in range(0, len(r), 2)]
        isin = lambda p, m=0, x0=x0, x1=x1, y0=y0, y1=y1, ring=ring, holes=holes, sides=sides: x0 - m <= p[0] <= x1 + m and y0 - m <= p[1] <= y1 + m and (inside(p, ring) and not any(inside(p, h) for h in holes) or any(foot(p, a, b)[1] <= m for a, b in sides))
        for m, (l2, ring2, isin2) in enumerate(look):                            # two areas that touch
            if l == l2 and (any(isin(ring2[i:i + 2], 2) for i in range(0, len(ring2), 2)) or any(isin2(ring[i:i + 2], 2) for i in range(0, len(ring), 2))):
                joins.append((("a", k), ("a", m), 0))
        look.append((l, ring, isin))
        for i, v in enumerate(vias):
            if v[3] <= l <= v[4] and isin(v[:2], v[2] / 2):
                joins.append((("v", i), ("a", k), 0))
        for j, q in enumerate(pads):
            if pad_on(q, l) and isin(q[2:4], min(q[4:6]) / 2 + 2):
                joins.append((("p", j), ("a", k), 0))
        for i, (tl, w, p) in enumerate(runs):
            if tl == l:
                for e in p:
                    if isin(e, w / 2):
                        cuts[i].add(e); joins.append((key(l, e), ("a", k), 0))
    edges = [(a, b, d, None) for a, b, d in joins if a != b]
    for i, (l, w, p) in enumerate(runs):                                         # cut the runs at the joints
        path = [p[0]]; start = p[0]
        for a, b in zip(p, p[1:]):
            on = sorted((q for q in cuts[i] if foot(q, a, b)[1] <= 1.5 and q != a), key=lambda q: math.dist(a, q))
            for q in on:
                if q != path[-1]:
                    path.append(q)
                if q != start and len(path) > 1:
                    edges.append((key(l, start), key(l, q), sum(map(math.dist, path, path[1:])), (l, w, path))); path = [q]; start = q
            if b != path[-1]:
                path.append(b)
        if len(path) > 1:
            edges.append((key(l, start), key(l, path[-1]), sum(map(math.dist, path, path[1:])), (l, w, path)))
    name = {(parts[q[0]][0], q[1]): [] for q in pads}
    for j, q in enumerate(pads):
        name[parts[q[0]][0], q[1]].append(("p", j))
    groups = list(pieces(edges)); hold = [{n for e in g for n in e[:2]} for g in groups]
    if not plane and len(pads) > 1:                                              # the graph must reach every pad
        full = max(range(len(groups)), key=lambda k: sum(("p", j) in hold[k] for j in range(len(pads))), default=None)
        lost = [(parts[q[0]][0], q[1]) for j, q in enumerate(pads) if full is None or ("p", j) not in hold[full]]
        assert not lost, (net, "not reached on the board", lost[:5])
    out = []
    for g in groups:
        for pay, back, d in orient(g, [n for s in S for n in name.get(s, [])], [n for t in T for n in name.get(t, [])]):
            if pay:
                l, w, path = pay; out.append([l, w, -1 if back is None else round(d), [v for p in (path[::-1] if back else path) for v in p]])
    return out
