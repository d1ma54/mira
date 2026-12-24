#!/usr/bin/env python3
"""gridroute.py : small grid path finder for single 0.1 mm tracks on the AFE board (library).
Obstacles are painted analytically (exact distance to tracks, vias, pad boxes) into a local window whose grid
origin is the start point, so the route starts exactly on the existing copper. Clearances follow MIRA_AFE.kicad_dru:
track 0.2 (0.28 to DAC_Bus tracks, 0.5 to LowCurrent), through via 0.35 to tracks, vias and pads of other nets on
all layers, microvia 0.2. Search: A* over 8 directions with a bend penalty, optional second layer through a microvia."""
import math, heapq
import numpy as np
import pcbnew
from pairlib import arc_points

mm = pcbnew.ToMM
M = 0.012                     # numeric margin on every clearance
HW = 0.05                     # half width of the routed track
RV, RM = 0.225, 0.125         # through via / microvia pad radius
VC = 0.2                      # through via to foreign copper outside the FPGA (0.35 until AFE 0.18.7)
CU = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.In5_Cu, pcbnew.In6_Cu, pcbnew.B_Cu]
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]


class Items:
    def __init__(self, b):
        self.tr = []; self.vi = []; self.pd = []
        for t in b.GetTracks():
            n = t.GetNetname()
            if t.Type() == pcbnew.PCB_VIA_T:
                p = t.GetPosition()
                self.vi.append((mm(p.x), mm(p.y), mm(t.GetWidth(t.TopLayer())) / 2, t.TopLayer(), t.BottomLayer(), n,
                                t.GetViaType() == pcbnew.VIATYPE_THROUGH))
            else:
                s, e = t.GetStart(), t.GetEnd(); cls = t.GetNetClassName(); hw = mm(t.GetWidth()) / 2
                if t.GetClass() == 'PCB_ARC':
                    m = t.GetMid(); pts = arc_points((mm(s.x), mm(s.y)), (mm(m.x), mm(m.y)), (mm(e.x), mm(e.y)), 0.05)
                else: pts = [(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]
                for a, c in zip(pts, pts[1:]): self.tr.append((a[0], a[1], c[0], c[1], hw, t.GetLayer(), n, cls))
        for f in b.GetFootprints():
            for p in f.Pads():
                q = p.GetBoundingBox()
                self.pd.append((mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom()),
                                frozenset(l for l in CU if p.IsOnLayer(l)), p.GetNetname()))

    def add_track(self, pts, layer, net):
        for a, c in zip(pts, pts[1:]): self.tr.append((a[0], a[1], c[0], c[1], HW, layer, net, 'Default'))

    def add_via(self, x, y, net, through, top, bot):
        self.vi.append((x, y, RV if through else RM, top, bot, net, through))


def tclr(cls): return 0.5 if cls == 'LowCurrent' else 0.28 if cls == 'DAC_Bus' else 0.2


class Win:
    """grid window: node (ix, iy) = (ox + ix * s, oy + iy * s), ix in [0, nx), iy in [0, ny)"""
    def __init__(self, x0, y0, x1, y1, ax, ay, s=0.05):
        self.s = s
        self.ox = ax - math.floor((ax - x0) / s) * s; self.oy = ay - math.floor((ay - y0) / s) * s
        self.nx = int((x1 - self.ox) / s) + 1; self.ny = int((y1 - self.oy) / s) + 1
        self.X = self.ox + np.arange(self.nx) * s; self.Y = self.oy + np.arange(self.ny) * s
        self.x1 = self.X[-1]; self.y1 = self.Y[-1]

    def ij(self, x, y): return int(round((x - self.ox) / self.s)), int(round((y - self.oy) / self.s))
    def xy(self, ix, iy): return round(self.ox + ix * self.s, 4), round(self.oy + iy * self.s, 4)

    def _sub(self, x0, y0, x1, y1):
        a = max(0, int(math.floor((x0 - self.ox) / self.s))); c = min(self.nx, int(math.ceil((x1 - self.ox) / self.s)) + 1)
        d = max(0, int(math.floor((y0 - self.oy) / self.s))); e = min(self.ny, int(math.ceil((y1 - self.oy) / self.s)) + 1)
        return (a, c, d, e) if a < c and d < e else None

    def seg(self, mask, x1, y1, x2, y2, r):
        w = self._sub(min(x1, x2) - r, min(y1, y2) - r, max(x1, x2) + r, max(y1, y2) + r)
        if not w: return
        a, c, d, e = w; X = self.X[a:c][None, :]; Y = self.Y[d:e][:, None]
        dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
        if L < 1e-12: D2 = (X - x1) ** 2 + (Y - y1) ** 2
        else:
            k = np.clip(((X - x1) * dx + (Y - y1) * dy) / L, 0, 1); D2 = (X - x1 - k * dx) ** 2 + (Y - y1 - k * dy) ** 2
        mask[d:e, a:c] |= D2 < r * r

    def rect(self, mask, x0, y0, x1, y1, r):
        w = self._sub(x0 - r, y0 - r, x1 + r, y1 + r)
        if not w: return
        a, c, d, e = w; X = self.X[a:c][None, :]; Y = self.Y[d:e][:, None]
        DX = np.maximum(np.maximum(x0 - X, 0), X - x1); DY = np.maximum(np.maximum(y0 - Y, 0), Y - y1)
        mask[d:e, a:c] |= DX * DX + DY * DY < r * r

    def inside(self, a): return a[0] < self.x1 + 1 and a[2] > self.ox - 1 and a[1] < self.y1 + 1 and a[3] > self.oy - 1


CY = (78.78, 29.755, 94.87, 45.395)      # courtyard of U201: inside it the board rules are relaxed (see MIRA_AFE.kicad_dru)


def _in_cy(x0, y0, x1, y1): return x1 > CY[0] and x0 < CY[2] and y1 > CY[1] and y0 < CY[3]


def masks(it, W, own, tlayers, micro=(), via=True, ownc=0.2):
    """blocked maps for net `own`: T[layer] for a track centre, V for a through via centre, Mi[(outer, inner)] for a microvia.
    Two sets are painted: board rules, and the rules of the U201 courtyard (clearance 0.1 between tracks, pads and microvias that
    both touch the courtyard); nodes inside the courtyard use the second. A new through via in the strip
    between the balls and the courtyard edge keeps 0.2 mm to tracks and VC mm to vias and pads; none in the ball field."""
    Z = lambda: np.zeros((W.ny, W.nx), bool)
    T = {l: Z() for l in tlayers}; V = Z() if via else None; Mi = {p: Z() for p in micro}
    T2 = {l: Z() for l in tlayers}; V2 = Z() if via else None; Mi2 = {p: Z() for p in micro}
    for a in it.tr:
        if a[6] == own: continue
        if not (min(a[0], a[2]) < W.x1 + 1 and max(a[0], a[2]) > W.ox - 1 and min(a[1], a[3]) < W.y1 + 1 and max(a[1], a[3]) > W.oy - 1): continue
        c = max(tclr(a[7]), ownc if a[7] != 'LowCurrent' else 0); hw = a[4]      # ownc: track-to-track clearance of the routed net's class
        ic = _in_cy(min(a[0], a[2]) - hw, min(a[1], a[3]) - hw, max(a[0], a[2]) + hw, max(a[1], a[3]) + hw) and a[7] != 'LowCurrent'
        if a[5] in T:
            W.seg(T[a[5]], a[0], a[1], a[2], a[3], hw + c + HW + M); W.seg(T2[a[5]], a[0], a[1], a[2], a[3], hw + (0.1 - 0.0005 if ic else c + M) + HW)      # the fanout bundle sits at exactly 0.1
        if via:
            W.seg(V, a[0], a[1], a[2], a[3], hw + max(c, VC) + RV + M); W.seg(V2, a[0], a[1], a[2], a[3], hw + (0.2 if a[7] != 'LowCurrent' else c) + RV + M)      # strip at the FPGA edge: 0.2 to tracks (07.12)
        for p in Mi:
            if a[5] in p:
                W.seg(Mi[p], a[0], a[1], a[2], a[3], hw + c + RM + M); W.seg(Mi2[p], a[0], a[1], a[2], a[3], hw + (0.25 if ic else c + RM) + M)
    for v in it.vi:
        if not (W.ox - 1 < v[0] < W.x1 + 1 and W.oy - 1 < v[1] < W.y1 + 1): continue
        own_v = v[5] == own; r = v[2]; thr = v[6]
        lays = CU if thr else [v[3], v[4]]; c = VC if thr else 0.2
        ic = _in_cy(v[0] - r, v[1] - r, v[0] + r, v[1] + r)
        ball = thr and 80.6 < v[0] < 93.1 and 31.6 < v[1] < 44.0      # through via in a ball pad of U201: tracks pass it at 0.1 (fanout rule)
        if not own_v:
            for l in lays:
                if l in T:
                    W.seg(T[l], v[0], v[1], v[0], v[1], r + c + HW + M)
                    W.seg(T2[l], v[0], v[1], v[0], v[1], (r + 0.125 if ic and (not thr or ball) else r + 0.2 if ic else r + c) + HW + M)      # 0.125 from the pad = 0.2 from the hole (board hole clearance)
        if via:
            W.seg(V, v[0], v[1], v[0], v[1], r + VC + RV + M if not own_v else r + 0.2 + RV)   # own vias: hole to hole
            W.seg(V2, v[0], v[1], v[0], v[1], r + VC + RV + M if not own_v else r + 0.2 + RV)
        for p in Mi:
            if thr or v[3] in p or v[4] in p:
                W.seg(Mi[p], v[0], v[1], v[0], v[1], r + c + RM + M if not own_v else r + 0.2 + RM)
                W.seg(Mi2[p], v[0], v[1], v[0], v[1], (r + 0.125 + RM if ic and (not thr or ball) else r + c + RM) + M if not own_v else r + 0.2 + RM)
    for q in it.pd:
        if q[5] == own or not W.inside(q): continue
        ic = _in_cy(q[0], q[1], q[2], q[3])
        for l in T:
            if l in q[4]:
                W.rect(T[l], q[0], q[1], q[2], q[3], 0.2 + HW + M); W.rect(T2[l], q[0], q[1], q[2], q[3], (0.1 if ic else 0.2) + HW + M)
        if via:
            W.rect(V, q[0], q[1], q[2], q[3], VC + RV + M); W.rect(V2, q[0], q[1], q[2], q[3], VC + RV + M)
        for p in Mi:
            if p[0] in q[4] or p[1] in q[4]:
                W.rect(Mi[p], q[0], q[1], q[2], q[3], 0.2 + RM + M); W.rect(Mi2[p], q[0], q[1], q[2], q[3], (0.25 if ic else 0.2 + RM) + M)
    X = W.X[None, :]; Y = W.Y[:, None]
    def comb(a, b, r):       # the new item must lie inside the courtyard
        ins = (X > CY[0] + r) & (X < CY[2] - r) & (Y > CY[1] + r) & (Y < CY[3] - r)
        return np.where(ins, b, a)
    T = {l: comb(T[l], T2[l], 0.0) for l in T}
    if via:
        V = comb(V, V2, RV)
        V |= (X > 80.50 - RV) & (X < 93.16 + RV) & (Y > 31.47 - RV) & (Y < 44.20 + RV)      # no new through vias in the ball field
    Mi = {p: comb(Mi[p], Mi2[p], 0.0) for p in Mi}
    return T, V, Mi


def astar(W, blocked, start, goal, hmap=None, layers=1, micro=None, bend=0.3, viacost=1.5, mult=None, d0=None, limit=600000):
    """blocked: list (per layer index) of maps. start (li, ix, iy). goal(li, ix, iy, g) -> extra cost or None.
    hmap: admissible remaining-distance map (mm) or None. mult: per-layer cost factor maps (>= 1) or None.
    micro: map where a layer change is not allowed. Returns (cost, [(li, ix, iy), ...]) or None."""
    s = W.s; INF = 1e18
    best = {}; prev = {}
    st = (start[0], start[1], start[2], d0 if d0 is not None else 8)
    best[st] = 0.0; heap = [(0.0, 0, st)]; cnt = 0; done = None; pops = 0
    while heap:
        f, _, u = heapq.heappop(heap)
        if u[0] == -1: done = u; break
        li, ix, iy, d = u; g = best[u]
        pops += 1
        if pops > limit: return None
        e = goal(li, ix, iy, g)
        if e is not None:
            t = (-1, li, ix, iy, d)
            if g + e < best.get(t, INF):
                best[t] = g + e; prev[t] = u; cnt += 1; heapq.heappush(heap, (g + e, cnt, t))
        for k, (dx, dy) in enumerate(DIRS):
            if d != 8:
                turn = min((k - d) % 8, (d - k) % 8)
                if turn > 2: continue
            else: turn = 0
            jx, jy = ix + dx, iy + dy
            if not (0 <= jx < W.nx and 0 <= jy < W.ny) or blocked[li][jy, jx]: continue
            step = s * (1.4142 if dx and dy else 1.0)
            if mult is not None: step *= mult[li][jy, jx]
            ng = g + step + (bend * turn if turn else 0)
            v = (li, jx, jy, k)
            if ng < best.get(v, INF):
                best[v] = ng; prev[v] = u; cnt += 1
                heapq.heappush(heap, (ng + (hmap[jy, jx] if hmap is not None else 0), cnt, v))
        if layers > 1 and micro is not None and not micro[iy, ix]:
            v = (1 - li, ix, iy, 8)
            if not blocked[1 - li][iy, ix]:
                ng = g + viacost
                if ng < best.get(v, INF):
                    best[v] = ng; prev[v] = u; cnt += 1
                    heapq.heappush(heap, (ng + (hmap[iy, ix] if hmap is not None else 0), cnt, v))
    if done is None: return None
    cost = best[done]; path = []; u = prev[done]
    while True:
        path.append((u[0], u[1], u[2]))
        if u not in prev: break
        u = prev[u]
    path.reverse()
    return cost, path


def vertices(W, path):
    """grid path of one layer -> corner points (mm)"""
    pts = [W.xy(p[1], p[2]) for p in path]; out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, c, e = pts[i - 1], pts[i], pts[i + 1]
        if abs((c[0] - a[0]) * (e[1] - c[1]) - (c[1] - a[1]) * (e[0] - c[0])) > 1e-9: out.append(c)
    if len(pts) > 1: out.append(pts[-1])
    return out


def split_layers(path):
    """[(li, ix, iy)] -> [(li, [nodes])], consecutive runs; a layer change repeats the node"""
    runs = []
    for p in path:
        if not runs or runs[-1][0] != p[0]: runs.append((p[0], [p]))
        else: runs[-1][1].append(p)
    return runs


def line_x(p, d, q, e):
    """intersection of line p + t d with line q + u e, or None when parallel"""
    D = d[0] * e[1] - d[1] * e[0]
    if abs(D) < 1e-9: return None
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / D
    return (p[0] + t * d[0], p[1] + t * d[1])


def snap_end(pts, seg):
    """move the last point of a polyline onto the target segment seg = (x1, y1, x2, y2), keeping segment directions"""
    a, c = (seg[0], seg[1]), (seg[2], seg[3]); e = (c[0] - a[0], c[1] - a[1])
    if len(pts) < 2: return pts
    p, q = pts[-2], pts[-1]; d = (q[0] - p[0], q[1] - p[1])
    x = line_x(p, d, a, e)
    if x is not None:
        return pts[:-1] + [x]
    # collinear continuation: shift the last segment onto the target line and end at its nearer end
    end = min((a, c), key=lambda z: math.dist(z, q))
    if len(pts) >= 3:
        o = pts[-3]; d0 = (p[0] - o[0], p[1] - o[1]); x = line_x(o, d0, end, e)
        if x is not None: return pts[:-2] + [x, end]
    return pts[:-1] + [end]


def snap_point(pts, P):
    """end a polyline exactly at P, keeping the direction of the last segment where possible"""
    if len(pts) >= 3:
        d = (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1]); o = pts[-3]; d0 = (pts[-2][0] - o[0], pts[-2][1] - o[1])
        x = line_x(o, d0, P, d)
        if x is not None and math.dist(x, pts[-2]) < 0.2: return pts[:-2] + [x, P]
    return pts[:-1] + [P]


def hmap_to(W, pts):
    """straight-line distance from every node to the nearest of pts (mm)"""
    H = np.full((W.ny, W.nx), 1e9)
    X = W.X[None, :]; Y = W.Y[:, None]
    for x, y in pts: H = np.minimum(H, np.hypot(X - x, Y - y))
    return H


def astar_n(W, blocked, starts, goal, trans, hmap=None, bend=0.3, mult=None, limit=4000000):
    """A* over any number of layers. blocked: list of maps per layer index. starts: [(li, ix, iy)] (cost 0 each).
    trans: [(la, lb, mask, cost)] - a change between layer indices la and lb is allowed where mask is False.
    goal(li, ix, iy) -> True at a target node. Returns (cost, [(li, ix, iy)]) or None."""
    s = W.s; INF = 1e18; best = {}; prev = {}; heap = []; cnt = 0; pops = 0
    nb = {}
    for la, lb, m, c in trans: nb.setdefault(la, []).append((lb, m, c)); nb.setdefault(lb, []).append((la, m, c))
    for st in starts:
        u = (st[0], st[1], st[2], 8); best[u] = 0.0; heapq.heappush(heap, (hmap[st[2], st[1]] if hmap is not None else 0.0, cnt, u)); cnt += 1
    done = None
    while heap:
        f, _, u = heapq.heappop(heap); li, ix, iy, d = u; g = best[u]
        if f - (hmap[iy, ix] if hmap is not None else 0) > g + 1e-9: continue
        if goal(li, ix, iy): done = u; break
        pops += 1
        if pops > limit: return None
        for k, (dx, dy) in enumerate(DIRS):
            if d != 8:
                turn = min((k - d) % 8, (d - k) % 8)
                if turn > 2: continue
            else: turn = 0
            jx, jy = ix + dx, iy + dy
            if not (0 <= jx < W.nx and 0 <= jy < W.ny) or blocked[li][jy, jx]: continue
            step = s * (1.4142 if dx and dy else 1.0)
            if mult is not None: step *= mult[li][jy, jx]
            ng = g + step + (bend * turn if turn else 0); v = (li, jx, jy, k)
            if ng < best.get(v, INF):
                best[v] = ng; prev[v] = u; cnt += 1; heapq.heappush(heap, (ng + (hmap[jy, jx] if hmap is not None else 0), cnt, v))
        for lb, m, c in nb.get(li, ()):
            if m[iy, ix] or blocked[lb][iy, ix]: continue
            v = (lb, ix, iy, 8); ng = g + c
            if ng < best.get(v, INF):
                best[v] = ng; prev[v] = u; cnt += 1; heapq.heappush(heap, (ng + (hmap[iy, ix] if hmap is not None else 0), cnt, v))
    if done is None: return None
    path = []; u = done
    while True:
        path.append((u[0], u[1], u[2]))
        if u not in prev: break
        u = prev[u]
    path.reverse(); return best[done], path
