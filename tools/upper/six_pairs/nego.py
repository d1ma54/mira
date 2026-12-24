#!/usr/bin/env python3
"""nego.py BOARD CONFIG.json OUT.json [seed] : negotiated routing of slow 0.1 mm lines in one window (five layers).
Every net bargains for space: a node wanted by two nets gets dearer each round until one of them finds another way.
CONFIG: window, region, nets (ripped at the start), soft (existing copper, ripped only when somebody needs its place),
        cand {net: [balls]} free balls a net may take instead of its own, ripgnd ...  OUT: tracks and vias per net."""
import sys, math, json, time, random, heapq, collections
import numpy as np, pcbnew
from numba import njit
C = pcbnew; mm = lambda v: v / 1e6
F, I1, I4, I6, B = C.F_Cu, C.In1_Cu, C.In4_Cu, C.In6_Cu, C.B_Cu
LAYS = [F, I1, I4, I6, B]; LI = {l: i for i, l in enumerate(LAYS)}; NAMES = ['F', 'I1', 'I4', 'I6', 'B']
CY = (78.78, 29.755, 94.87, 45.395); HW = .05; RV = .2; HV = .15; RM = .125; HM = .05; EPS = 5e-4
CFG = json.load(open(sys.argv[2])); SEED = int(sys.argv[4]) if len(sys.argv) > 4 else 0; rnd = random.Random(SEED)
b = C.LoadBoard(sys.argv[1]); S = .05; AX, AY = 80.825, 31.8
wx0, wy0, wx1, wy1 = CFG['window']; rx0, ry0, rx1, ry1 = CFG['region']
OX = AX + math.ceil((wx0 - AX) / S) * S; OY = AY + math.ceil((wy0 - AY) / S) * S; NX = int((wx1 - OX) / S) + 1; NY = int((wy1 - OY) / S) + 1
X = OX + np.arange(NX) * S; Y = OY + np.arange(NY) * S
short = lambda n: n.split('/')[-1]
FULL = {short(str(n)): str(n) for n in b.GetNetsByName().keys()}
def ins(r): return (X[None, :] > CY[0] + r) & (X[None, :] < CY[2] - r) & (Y[:, None] > CY[1] + r) & (Y[:, None] < CY[3] - r)
INS = {'T': ins(HW), 'V': ins(RV), 'M': ins(RM)}
def incy(x0, y0, x1, y1): return x1 > CY[0] and x0 < CY[2] and y1 > CY[1] and y0 < CY[3]
# ------------------------------------------------------------------ items
# track ('T', layer, x1, y1, x2, y2, hw, cls) ; via ('V', x, y, r, h, layers) ; pad ('P', x0, y0, x1, y1, layers, round)
def arc_pts(t):
    s, m, e = t.GetStart(), t.GetMid(), t.GetEnd(); n = max(2, int(t.GetLength() / 1e6 / .1)); c = t.GetCenter(); r = mm(t.GetRadius()); cx, cy = mm(c.x), mm(c.y)
    a0 = math.atan2(mm(s.y) - cy, mm(s.x) - cx); an = t.GetAngle().AsRadians(); return [(cx + r * math.cos(a0 + an * i / n), cy + r * math.sin(a0 + an * i / n)) for i in range(n + 1)]
def item(t):
    if t.Type() == C.PCB_VIA_T:
        p = t.GetPosition(); return [('V', mm(p.x), mm(p.y), mm(t.GetWidth(t.TopLayer())) / 2, mm(t.GetDrill()) / 2, tuple(LI[l] for l in LAYS if t.IsOnLayer(l)), t.GetViaType() == C.VIATYPE_THROUGH)]
    if t.GetLayer() not in LI: return []
    P = arc_pts(t) if t.GetClass() == 'PCB_ARC' else [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]
    cl = t.GetNetClassName(); return [('T', LI[t.GetLayer()], a[0], a[1], c[0], c[1], mm(t.GetWidth()) / 2, cl) for a, c in zip(P, P[1:])]
def ipad(p):
    q = p.GetBoundingBox(); return ('P', mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom()), tuple(LI[l] for l in LAYS if p.IsOnLayer(l)), p.GetShape() == C.PAD_SHAPE_CIRCLE)
def sub(x0, y0, x1, y1):
    a = max(0, int(math.floor((x0 - OX) / S))); c = min(NX, int(math.ceil((x1 - OX) / S)) + 1); d = max(0, int(math.floor((y0 - OY) / S))); e = min(NY, int(math.ceil((y1 - OY) / S)) + 1)
    return (a, c, d, e) if a < c and d < e else None
class Mask:
    """nodes where a track centre (T[layer]), a through via (V), a microvia F-In1 (M[0]) or In6-B (M[1]) of another net is not allowed"""
    def __init__(s): s.T = np.zeros((5, NY, NX), bool); s.V = np.zeros((NY, NX), bool); s.M = np.zeros((2, NY, NX), bool)
    def _seg(s, m, kind, x1, y1, x2, y2, ro, ri):
        R = max(ro, ri); w = sub(min(x1, x2) - R, min(y1, y2) - R, max(x1, x2) + R, max(y1, y2) + R)
        if not w: return
        a, c, d, e = w; xs = X[a:c][None, :]; ys = Y[d:e][:, None]; dx, dy = x2 - x1, y2 - y1; L = dx * dx + dy * dy
        if L < 1e-12: D = (xs - x1) ** 2 + (ys - y1) ** 2
        else:
            k = np.clip(((xs - x1) * dx + (ys - y1) * dy) / L, 0, 1); D = (xs - x1 - k * dx) ** 2 + (ys - y1 - k * dy) ** 2
        m[d:e, a:c] |= np.where(INS[kind][d:e, a:c], D < (ri - EPS) ** 2, D < (ro - EPS) ** 2)
    def _rect(s, m, kind, x0, y0, x1, y1, ro, ri):
        R = max(ro, ri); w = sub(x0 - R, y0 - R, x1 + R, y1 + R)
        if not w: return
        a, c, d, e = w; xs = X[a:c][None, :]; ys = Y[d:e][:, None]; DX = np.maximum(np.maximum(x0 - xs, 0), xs - x1); DY = np.maximum(np.maximum(y0 - ys, 0), ys - y1); D = DX * DX + DY * DY
        m[d:e, a:c] |= np.where(INS[kind][d:e, a:c], D < (ri - EPS) ** 2, D < (ro - EPS) ** 2)
    def add(s, it):
        if it[0] == 'T':
            _, l, x1, y1, x2, y2, hw, cl = it; lc = cl == 'LowCurrent'; c = .5 if lc else .28 if cl == 'DAC_Bus' else .2
            ic = not lc and incy(min(x1, x2) - hw, min(y1, y2) - hw, max(x1, x2) + hw, max(y1, y2) + hw)
            if max(x1, x2) < OX - 1 or min(x1, x2) > X[-1] + 1 or max(y1, y2) < OY - 1 or min(y1, y2) > Y[-1] + 1: return
            o = hw + c + HW; s._seg(s.T[l], 'T', x1, y1, x2, y2, o, hw + .1 + HW if ic else o)
            c = max(c, .2) if lc else .2; o = hw + c + RV; s._seg(s.V, 'V', x1, y1, x2, y2, o, hw + max(.1 + RV, .2 + HV) if ic else o)
            for k, pr in enumerate(((0, 1), (3, 4))):
                if l in pr: o = hw + c + RM; s._seg(s.M[k], 'M', x1, y1, x2, y2, o, hw + max(.1 + RM, .2 + HM) if ic else o)
        elif it[0] == 'V':
            _, x, y, r, h, ls, thr = it
            if not (OX - 1 < x < X[-1] + 1 and OY - 1 < y < Y[-1] + 1): return
            ic = incy(x - r, y - r, x + r, y + r)
            for l in ls:
                o = max(r + .2, h + .2) + HW; s._seg(s.T[l], 'T', x, y, x, y, o, max(r + .1, h + .2) + HW if ic else o)
            o = r + .2 + RV; s._seg(s.V, 'V', x, y, x, y, o, max(r + .1 + RV, h + .2 + RV, r + .2 + HV) if ic else o)
            for k, pr in enumerate(((0, 1), (3, 4))):
                if set(pr) & set(ls): o = r + .2 + RM; s._seg(s.M[k], 'M', x, y, x, y, o, max(r + .1 + RM, h + .2 + RM, r + .2 + HM) if ic else o)
        else:
            _, x0, y0, x1, y1, ls, rd = it
            if x1 < OX - 1 or x0 > X[-1] + 1 or y1 < OY - 1 or y0 > Y[-1] + 1: return
            ic = incy(x0, y0, x1, y1)
            if rd: r = (x1 - x0) / 2; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; f = lambda m, k, o, i: s._seg(m, k, cx, cy, cx, cy, r + o, r + i)
            else: f = lambda m, k, o, i: s._rect(m, k, x0, y0, x1, y1, o, i)
            for l in ls: f(s.T[l], 'T', .2 + HW, .1 + HW if ic else .2 + HW)
            if 0 in ls or 4 in ls: f(s.V, 'V', .2 + RV, max(.1 + RV, .2 + HV) if ic else .2 + RV)
            for k, pr in enumerate(((0, 1), (3, 4))):
                if set(pr) & set(ls): f(s.M[k], 'M', .2 + RM, max(.1 + RM, .2 + HM) if ic else .2 + RM)
# ------------------------------------------------------------------ collect
ROUTE = [FULL[n] for n in CFG['nets']]; SOFT = [FULL[n] for n in CFG['soft']]; ALL = ROUTE + SOFT
XR = {FULL[k]: v for k, v in CFG.get('x1', {}).items()}
def local(t):
    rx1 = XR.get(t.GetNetname(), CFG['region'][2])
    if t.Type() == C.PCB_VIA_T: p = t.GetPosition(); return rx0 < mm(p.x) < rx1 and ry0 < mm(p.y) < ry1
    s, e = t.GetStart(), t.GetEnd(); return all(rx0 - 1e-3 < mm(q.x) < rx1 + 1e-3 and ry0 - 1e-3 < mm(q.y) < ry1 + 1e-3 for q in (s, e))
fixed = collections.defaultdict(list); loc = collections.defaultdict(list); objs = collections.defaultdict(list)
for t in b.GetTracks():
    n = t.GetNetname()
    if n in ALL and local(t): loc[n] += item(t)
    else: fixed[n] += item(t); (n in ALL) and objs[n].append(t)
BALLP = {}
for f in b.GetFootprints():
    for p in f.Pads():
        n = p.GetNetname(); i = ipad(p)
        if p.GetNumber() == '' and n == '': n = '~' + f.GetReference()
        if f.GetReference() == 'U201' and p.GetNumber(): BALLP[p.GetNumber()] = i; n = n if n and not n.startswith('unconnected') else '~' + p.GetNumber()
        fixed[n].append(i); n in ALL and objs[n].append(p)
for d in b.GetDrawings():
    if d.GetLayer() == C.Edge_Cuts:
        s, e = d.GetStart(), d.GetEnd()
        for l in range(5): fixed['~edge'].append(('T', l, mm(s.x), mm(s.y), mm(e.x), mm(e.y), .06, 'Default'))
CAND = {FULL[n]: v for n, v in CFG.get('cand', {}).items()}
for n, v in CAND.items():                      # a net with candidate balls gives its own ball up
    own = CFG['ball'][short(n)]; fixed[n] = [i for i in fixed[n] if i != BALLP[own]]; fixed['~' + own] = [BALLP[own]]; objs[n] = [o for o in objs[n] if not (isinstance(o, C.PAD) and o.GetParentFootprint().GetReference() == 'U201')]
# the static mask counts how many nets block a node, so that the mask of one net is the total minus its own part
mk = {}
def mask_of(items):
    m = Mask(); [m.add(i) for i in items]; return m
t0 = time.time(); TOT = [np.zeros((5, NY, NX), np.int16), np.zeros((NY, NX), np.int16), np.zeros((2, NY, NX), np.int16)]
for n, l in fixed.items():
    m = mask_of(l)
    for a, q in zip(TOT, (m.T, m.V, m.M)): a += q
    if n in ALL or n.startswith('~'): mk[n] = m
print('static %.1f s' % (time.time() - t0), NX, NY, flush=True)
def static_for(n, ball=None):
    r = [a.copy() for a in TOT]
    for k in [n] + (['~' + ball] if ball else []):
        if k in mk: m = mk[k]; r[0] -= m.T; r[1] -= m.V; r[2] -= m.M
    # own vias keep the hole distance
    V = r[1] > 0; M = r[2] > 0
    for i in fixed[n]:
        if i[0] == 'V':
            q = Mask(); q._seg(q.V, 'V', i[1], i[2], i[1], i[2], i[4] + .2 + HV, i[4] + .2 + HV); V |= q.V
    return r[0] > 0, V, M
# ------------------------------------------------------------------ pieces
def pieces(n):
    it = objs[n]; par = list(range(len(it)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(it)):
        for j in range(i + 1, len(it)):
            la, lc = it[i].GetLayerSet(), it[j].GetLayerSet(); cm = [l for l in la.CuStack() if lc.Contains(l)]
            if cm and it[i].GetEffectiveShape(cm[0]).Collide(it[j].GetEffectiveShape(cm[0]), 0): par[f(i)] = f(j)
    g = collections.defaultdict(list)
    for i, x in enumerate(it): g[f(i)].append(x)
    out = []
    for l in g.values():
        m = np.zeros((5, NY, NX), bool); pts = []
        for x in l:
            if isinstance(x, C.PAD) or x.Type() == C.PCB_VIA_T:
                p = x.GetPosition(); px, py = mm(p.x), mm(p.y); ix, iy = int(round((px - OX) / S)), int(round((py - OY) / S))
                if 0 <= ix < NX and 0 <= iy < NY:
                    for li, la in enumerate(LAYS):
                        if x.IsOnLayer(la): m[li, iy, ix] = True
                    pts.append((px, py))
            elif x.GetLayer() in LI:
                q = Mask()
                for i in item(x):
                    q._seg(m[i[1]], 'T', i[2], i[3], i[4], i[5], .03, .03); k = max(1, int(math.dist(i[2:4], i[4:6]) / .5)); pts += [(i[2] + (i[4] - i[2]) * a / k, i[3] + (i[5] - i[3]) * a / k) for a in range(k + 1)]
        if m.any(): out.append((m, [p for p in pts if OX - .1 <= p[0] <= X[-1] + .1 and OY - .1 <= p[1] <= Y[-1] + .1]))
    return out
DX = np.array([1, 1, 0, -1, -1, -1, 0, 1], np.int64); DY = np.array([0, 1, 1, 1, 0, -1, -1, -1], np.int64)
@njit(cache=True)
def core(bT, bV, bM, cT, cV, cM, lay, starts, tgt, H, s, bend, vth, vmi, limit, dx, dy):
    L, ny, nx = bT.shape; n = L * ny * nx * 9; best = np.full(n, 1e18); prev = np.full(n, -1, np.int64); heap = [(0.0, 0)]; heap.pop()
    for i in range(starts.shape[0]):
        li, ix, iy = starts[i, 0], starts[i, 1], starts[i, 2]; u = ((li * ny + iy) * nx + ix) * 9 + 8; best[u] = 0.0; heapq.heappush(heap, (H[iy, ix], u))
    done = -1; pops = 0
    while len(heap) > 0:
        f, u = heapq.heappop(heap); d = u % 9; c = u // 9; ix = c % nx; c //= nx; iy = c % ny; li = c // ny; g = best[u]
        if f - H[iy, ix] > g + 1e-9: continue
        if tgt[li, iy, ix]: done = u; break
        pops += 1
        if pops > limit: break
        for k in range(8):
            turn = 0
            if d != 8:
                turn = min((k - d) % 8, (d - k) % 8)
                if turn > 2: continue
            jx = ix + dx[k]; jy = iy + dy[k]
            if jx < 0 or jx >= nx or jy < 0 or jy >= ny or bT[li, jy, jx]: continue
            step = s * (1.4142 if (dx[k] != 0 and dy[k] != 0) else 1.0); ng = g + step * lay[li] * (1.0 + cT[li, jy, jx]) + bend * turn; v = ((li * ny + jy) * nx + jx) * 9 + k
            if ng < best[v]: best[v] = ng; prev[v] = u; heapq.heappush(heap, (ng + H[jy, jx], v))
        for lb in range(L):
            if lb == li: continue
            if li + lb == 1: 
                if bM[0, iy, ix]: continue
                w = vmi * (1.0 + cM[0, iy, ix])
            elif li + lb == 7:
                if bM[1, iy, ix]: continue
                w = vmi * (1.0 + cM[1, iy, ix])
            else:
                if bV[iy, ix]: continue
                w = vth * (1.0 + cV[iy, ix])
            if bT[lb, iy, ix]: continue
            v = ((lb * ny + iy) * nx + ix) * 9 + 8; ng = g + w
            if ng < best[v]: best[v] = ng; prev[v] = u; heapq.heappush(heap, (ng + H[iy, ix], v))
    if done < 0: return -1.0, np.zeros((0, 3), np.int64)
    cnt = 0; u = done
    while u >= 0: cnt += 1; u = prev[u]
    path = np.zeros((cnt, 3), np.int64); u = done; i = cnt - 1
    while u >= 0: c = u // 9; path[i, 1] = c % nx; c //= nx; path[i, 2] = c % ny; path[i, 0] = c // ny; i -= 1; u = prev[u]
    return best[done], path
@njit(cache=True)
def quick(bT, bV, bM, cT, cV, cM, lay, starts, tgt, H, s, bend, vth, vmi, limit, dx, dy, best, prev, dirn, gen, G, wh):
    L, ny, nx = bT.shape; heap = [(0.0, 0)]; heap.pop()
    for i in range(starts.shape[0]):
        li, ix, iy = starts[i, 0], starts[i, 1], starts[i, 2]; u = (li * ny + iy) * nx + ix; best[u] = 0.0; gen[u] = G; prev[u] = -1; dirn[u] = 8; heapq.heappush(heap, (wh * H[iy, ix], u))
    done = -1; pops = 0
    while len(heap) > 0:
        f, u = heapq.heappop(heap); c = u; ix = c % nx; c //= nx; iy = c % ny; li = c // ny; g = float(best[u]); d = dirn[u]
        if f - wh * H[iy, ix] > g + 1e-4: continue
        if tgt[li, iy, ix]: done = u; break
        pops += 1
        if pops > limit: break
        for k in range(8):
            turn = 0
            if d != 8:
                turn = min((k - d) % 8, (d - k) % 8)
                if turn > 2: continue
            jx = ix + dx[k]; jy = iy + dy[k]
            if jx < 0 or jx >= nx or jy < 0 or jy >= ny or bT[li, jy, jx]: continue
            step = s * (1.4142 if (dx[k] != 0 and dy[k] != 0) else 1.0); ng = g + step * lay[li] * (1.0 + cT[li, jy, jx]) + bend * turn; v = (li * ny + jy) * nx + jx
            if gen[v] != G or ng < best[v] - 1e-6: best[v] = ng; gen[v] = G; prev[v] = u; dirn[v] = k; heapq.heappush(heap, (float(best[v]) + wh * H[jy, jx], v))
        for lb in range(L):
            if lb == li: continue
            if li + lb == 1:
                if bM[0, iy, ix]: continue
                w = vmi * (1.0 + cM[0, iy, ix])
            elif li + lb == 7:
                if bM[1, iy, ix]: continue
                w = vmi * (1.0 + cM[1, iy, ix])
            else:
                if bV[iy, ix]: continue
                w = vth * (1.0 + cV[iy, ix])
            if bT[lb, iy, ix]: continue
            v = (lb * ny + iy) * nx + ix; ng = g + w
            if gen[v] != G or ng < best[v] - 1e-6: best[v] = ng; gen[v] = G; prev[v] = u; dirn[v] = 8; heapq.heappush(heap, (float(best[v]) + wh * H[iy, ix], v))
    if done < 0: return -1.0, np.zeros((0, 3), np.int64)
    cnt = 0; u = done
    while u >= 0: cnt += 1; u = prev[u]
    path = np.zeros((cnt, 3), np.int64); u = done; i = cnt - 1
    while u >= 0: c = u; path[i, 1] = c % nx; c //= nx; path[i, 2] = c % ny; path[i, 0] = c // ny; i -= 1; u = prev[u]
    return float(best[done]), path
_N = 5 * NY * NX; QB = np.zeros(_N, np.float32); QP = np.zeros(_N, np.int64); QD = np.zeros(_N, np.int8); QG = np.zeros(_N, np.int32); GEN = [0]; FULLSEARCH = [False]
def search(*a):
    if FULLSEARCH[0]: return core(*a)
    GEN[0] += 1; return quick(*a, QB, QP, QD, QG, GEN[0], 1.1)
OCC = [np.zeros((5, NY, NX), np.int16), np.zeros((NY, NX), np.int16), np.zeros((2, NY, NX), np.int16)]
HIS = [np.zeros((5, NY, NX), np.float32), np.zeros((NY, NX), np.float32), np.zeros((2, NY, NX), np.float32)]
LAYC = np.array(CFG.get('layer_cost', [1.0, 1.0, 1.6, 1.0, 1.0]))
P = {n: pieces(n) for n in ALL}; ST = {}
WHY = {}; sol = {}; msk = {}; nodes = {}; ballof = {}
def occ(n, sg):
    m = msk.get(n)
    if m is None: return
    OCC[0] += sg * m.T.astype(np.int16); OCC[1] += sg * m.V.astype(np.int16); OCC[2] += sg * m.M.astype(np.int16)
def setsol(n, items, nd): sol[n] = items; msk[n] = mask_of(items); nodes[n] = nd; occ(n, 1)
def rip(n): occ(n, -1); msk.pop(n, None); sol.pop(n, None)
def nodes_of(items):
    """grid nodes of existing copper, to see who is in conflict"""
    out = []
    for i in items:
        if i[0] == 'T':
            k = max(1, int(math.dist(i[2:4], i[4:6]) / S))
            for a in range(k + 1): out.append(('T', i[1], int(round((i[2] + (i[4] - i[2]) * a / k - OX) / S)), int(round((i[3] + (i[5] - i[3]) * a / k - OY) / S))))
        else: out.append(('V' if i[6] else 'M', 0 if 0 in i[5] else 1, int(round((i[1] - OX) / S)), int(round((i[2] - OY) / S))))
    return [q for q in out if 0 <= q[2] < NX and 0 <= q[3] < NY]
def verts(run):
    out = [run[0]]
    for a, c, e in zip(run, run[1:], run[2:]):
        if (c[0] - a[0]) * (e[1] - c[1]) != (c[1] - a[1]) * (e[0] - c[0]): out.append(c)
    if len(run) > 1: out.append(run[-1])
    return out
def static_multi(n, qs):
    r = [a.copy() for a in TOT]
    for k in [n] + ['~' + q for q in qs]:
        if k in mk: m = mk[k]; r[0] -= m.T; r[1] -= m.V; r[2] -= m.M
    return r[0] > 0, r[1] > 0, r[2] > 0
def route(n, pf, ball=None):
    """returns (cost, items, nodes) of the best tree joining all pieces"""
    key = (n, ball)
    if key not in ST: ST[key] = static_multi(n, ball) if isinstance(ball, tuple) else static_for(n, ball)
    bT, bV, bM = ST[key]; ps = [(m.copy(), list(p)) for m, p in P[n]]
    if ball:
        m = np.zeros((5, NY, NX), bool); q0 = []
        for q in (ball if isinstance(ball, tuple) else (ball,)):
            i = BALLP[q]; cx, cy = (i[1] + i[3]) / 2, (i[2] + i[4]) / 2; m[0, int(round((cy - OY) / S)), int(round((cx - OX) / S))] = True; q0.append((cx, cy))
        ps.insert(0, (m, q0))
    if len(ps) < 2: return 0.0, [], []
    cT = (HIS[0] + pf * OCC[0]).astype(np.float32); cV = (HIS[1] + pf * OCC[1]).astype(np.float32); cM = (HIS[2] + pf * OCC[2]).astype(np.float32)
    src = ps[0][0]; rest = ps[1:]; cost = 0.0; items = []; nd = []; myV = []
    while rest:
        tgt = np.any([r[0] for r in rest], axis=0); st = np.argwhere(src & ~bT)
        if not len(st): WHY[n] = 'start closed in'; return None
        starts = st[:, [0, 2, 1]].astype(np.int64); H = np.full((NY, NX), 1e9)
        for r in rest:
            for x, y in r[1]: H = np.minimum(H, np.hypot(X[None, :] - x, Y[:, None] - y))
        H = np.maximum(H - .3, 0)
        bv = bV
        if myV:
            q = Mask(); [q._seg(q.V, 'V', x, y, x, y, .5, .5) for x, y in myV]; bv = bV | q.V
        c, p = search(bT, bv, bM, cT, cV, cM, LAYC, starts, tgt, H, S, CFG.get('bend', .3), CFG.get('via', 2.0), CFG.get('micro', .6), CFG.get('limit', 6000000), DX, DY)
        if c < 0: WHY[n] = 'no path, %d pieces left' % len(rest); return None
        cost += c; k = [i for i, r in enumerate(rest) if r[0][p[-1][0], p[-1][2], p[-1][1]]][0]; run = []; pl = None
        for li, ix, iy in list(map(tuple, p)) + [(-1, 0, 0)]:
            if li != pl:
                if run:
                    v = verts(run)
                    for a, e in zip(v, v[1:]): items.append(('T', pl, OX + a[0] * S, OY + a[1] * S, OX + e[0] * S, OY + e[1] * S, HW, 'Default'))
                    for q in run: nd.append(('T', pl, q[0], q[1])); src[pl, q[1], q[0]] = True
                    if li >= 0:
                        x, y = OX + ix * S, OY + iy * S; mi = li + pl in (1, 7); ls = (0, 1) if li + pl == 1 else (3, 4) if li + pl == 7 else (0, 1, 2, 3, 4)
                        items.append(('V', x, y, RM if mi else RV, HM if mi else HV, ls, not mi)); nd.append(('M' if mi else 'V', 0 if 0 in ls else 1, ix, iy))
                        for l in ls: src[l, iy, ix] = True
                        if not mi: myV.append((x, y))
                run = []; pl = li
            if li >= 0: run.append((ix, iy))
        src |= rest[k][0]; rest.pop(k)
    return cost, items, nd
def best_route(n, pf):
    if n not in CAND: return route(n, pf), None
    out = []; free = tuple(q for q in CAND[n] if not any(ballof.get(m) == q for m in CAND if m != n))
    if len(free) > 1 and len(P[n]) == 1:                      # one search from all free balls, checked against the walls of the ball it took
        r = route(n, pf, free)
        if r is None: return None, None
        x, y = OX + r[2][0][2] * S, OY + r[2][0][3] * S; q = min(free, key=lambda z: math.dist((x, y), ((BALLP[z][1] + BALLP[z][3]) / 2, (BALLP[z][2] + BALLP[z][4]) / 2)))
        if (n, q) not in ST: ST[(n, q)] = static_for(n, q)
        w = ST[(n, q)]
        if not any((w[0][l, iy, ix] if t == 'T' else w[1][iy, ix] if t == 'V' else w[2][l, iy, ix]) for t, l, ix, iy in r[2]): return r, q
    for q in free:
        r = route(n, pf, q)
        if r: out.append((r[0], q, r))
    if not out: return None, None
    c, q, r = min(out, key=lambda z: z[0]); return r, q
def clash(n):
    """number of nodes of n standing in the way of others"""
    occ(n, -1); k = 0
    for t, l, ix, iy in nodes[n]: k += (OCC[0][l, iy, ix] if t == 'T' else OCC[1][iy, ix] if t == 'V' else OCC[2][l, iy, ix]) > 0
    occ(n, 1); return k
for n in SOFT:
    if loc[n]: setsol(n, loc[n], nodes_of(loc[n]))
from scipy import ndimage as ndi
def reach(n, ball, m):
    bT, bV, bM = ST.setdefault((n, ball), static_for(n, ball)); R = m & ~bT; lab = [ndi.label(~bT[l], structure=np.ones((3, 3)))[0] for l in range(5)]
    for _ in range(60):
        old = R.sum(); Q = R.copy()
        for l in range(5):
            k = np.unique(lab[l][R[l]]); k = k[k > 0]; Q[l] = np.isin(lab[l], k) if len(k) else False
        v = Q.any(axis=0) & ~bV
        for l in range(5): Q[l] |= v & ~bT[l]
        for i, (p, q) in enumerate(((0, 1), (3, 4))):
            w = ~bM[i]; a, c = Q[p] & w & ~bT[q], Q[q] & w & ~bT[p]; Q[q] |= a; Q[p] |= c
        R = Q
        if R.sum() == old: break
    return R
def box(R): 
    out = []
    for l in range(5):
        if R[l].any(): iy, ix = np.where(R[l]); out.append('%s %.2f..%.2f %.2f..%.2f (%d)' % (NAMES[l], X[ix.min()], X[ix.max()], Y[iy.min()], Y[iy.max()], R[l].sum()))
    return out
def precheck():
    bad = 0
    for n in ALL:
        for q in (CAND.get(n) or [None]):
            ps = list(P[n])
            if q:
                i = BALLP[q]; m = np.zeros((5, NY, NX), bool); m[0, int(round(((i[2] + i[4]) / 2 - OY) / S)), int(round(((i[1] + i[3]) / 2 - OX) / S))] = True; ps.insert(0, (m, []))
            if len(ps) < 2: continue
            R = [reach(n, q, m) for m, _ in ps]; main = max(R, key=lambda z: z.sum())
            for k, (z, (m, pts)) in enumerate(zip(R, ps)):
                if not (z & main).any(): bad += 1; print('  WALLED IN %s ball %s piece %d of %d near %s : %s' % (short(n), q, k, len(ps), pts[:1], box(z)[:3]), flush=True)
    return bad
if len(sys.argv) > 5 and sys.argv[5] == 'who':        # who LAYER x y : what blocks a track centre, a through via and a microvia there
    for k in range(6, len(sys.argv), 3):
        l, x, y = NAMES.index(sys.argv[k]), float(sys.argv[k + 1]), float(sys.argv[k + 2]); ix, iy = int(round((x - OX) / S)), int(round((y - OY) / S)); print('node', NAMES[l], round(X[ix], 3), round(Y[iy], 3))
        for n, its in fixed.items():
            for i in its:
                q = Mask(); q.add(i)
                if q.T[l, iy, ix] or q.V[iy, ix] or q.M[0 if l < 2 else 1, iy, ix]: print('   ', short(n), 'T' * bool(q.T[l, iy, ix]) + 'V' * bool(q.V[iy, ix]) + 'M' * bool(q.M[0 if l < 2 else 1, iy, ix]), [round(v, 3) if isinstance(v, float) else v for v in i])
    sys.exit()
if len(sys.argv) > 5 and sys.argv[5] == 'check': print('walled', precheck(), '%.1f s' % (time.time() - t0)); sys.exit()
ALWAYS = []
for n in SOFT:
    if n not in sol: continue
    ST[(n, None)] = static_for(n, None); bT, bV, bM = ST[(n, None)]; k = sum(bool(bT[l, iy, ix] if t == 'T' else bV[iy, ix] if t == 'V' else bM[l, iy, ix]) for t, l, ix, iy in nodes[n])
    if k > 3: ALWAYS.append(n); print('   against a wall:', short(n), k)

def solve(seed, verbose=False, tidy=False, start=None):
    """one complete bargaining from the start state; returns the result as a dictionary"""
    global OCC, HIS
    rnd = random.Random(seed); FULLSEARCH[0] = False; OCC = [o * 0 for o in OCC]; HIS = [h * 0 for h in HIS]; sol.clear(); msk.clear(); nodes.clear(); ballof.clear()
    for n in SOFT:
        if loc[n] and n not in ALWAYS: setsol(n, loc[n], nodes_of(loc[n]))
    order = ROUTE + ALWAYS; rnd.shuffle(order); pf = CFG.get('pf0', .5); failed = set(); bad = []
    if start:
        for n, v in start['nets'].items():
            if n in sol: rip(n)
            setsol(n, [tuple(tuple(q) if isinstance(q, list) else q for q in i) for i in v], nodes_of(v)); ballof[n] = start['balls'].get(n)
    for it in range(0 if start else CFG.get('iters', 40)):
        for n in order:
            if n in sol: rip(n)
            r, q = best_route(n, pf)
            if r is None: failed.add(n); continue
            failed.discard(n); ballof[n] = q; setsol(n, r[1], r[2])
        bad = [n for n in sol if clash(n)]
        for n in bad:
            occ(n, -1)
            for t, l, ix, iy in nodes[n]:
                if t == 'T' and OCC[0][l, iy, ix]: HIS[0][l, iy, ix] += .6
                elif t == 'V' and OCC[1][iy, ix]: HIS[1][iy, ix] += .6
                elif t == 'M' and OCC[2][l, iy, ix]: HIS[2][l, iy, ix] += .6
            occ(n, 1)
        if verbose: print('round %d  pf %.1f  in conflict %d  failed %d ' % (it, pf, len(bad), len(failed)), ' '.join(short(n)[:14] for n in bad), flush=True)
        if not bad and not failed or failed and it > 1 and not bad: break
        order = bad + [n for n in failed if n not in bad]; rnd.shuffle(order); pf = min(pf * 1.5, 60)
    ok = not bad and not failed; FULLSEARCH[0] = True; new = lambda: [n for n in sol if n not in SOFT or sol[n] is not loc[n]]
    if ok and tidy:                                        # tidy: every new line once more, exactly, with the others as walls
        HIS = [h * 0 for h in HIS]
        for k in range(CFG.get('tidy', 2)):
            for n in sorted(new(), key=lambda n: -sum(math.dist(i[2:4], i[4:6]) for i in sol[n] if i[0] == 'T')):
                old = sol[n], nodes[n], ballof.get(n); rip(n)
                r, q = (route(n, 1e4, ballof[n]), ballof[n]) if n in CAND else (route(n, 1e4), None)
                if r is None or r[0] > 1e4: setsol(n, old[0], old[1])
                else: setsol(n, r[1], r[2])
                ballof[n] = old[2]
    its = [i for n in new() for i in sol[n]]; Ls = [sum(math.dist(i[2:4], i[4:6]) for i in its if i[0] == 'T' and i[1] == l) for l in range(5)]; nv = sum(i[0] == 'V' and i[6] for i in its); nm = sum(i[0] == 'V' and not i[6] for i in its)
    ang = lambda i: math.atan2(i[5] - i[3], i[4] - i[2]); bends = sum(a[0] == c[0] == 'T' and a[1] == c[1] and abs(ang(a) - ang(c)) > .01 for a, c in zip(its, its[1:]))
    cost = sum(a * c for a, c in zip(Ls, LAYC)) + CFG.get('via', 2.0) * nv + CFG.get('micro', .6) * nm + CFG.get('bend', .3) * bends
    return {'ok': bool(ok), 'seed': seed, 'cost': cost, 'length': sum(Ls), 'layers': dict(zip(NAMES, [round(v, 1) for v in Ls])), 'through': nv, 'micro': nm, 'bends': bends, 'balls': {n: q for n, q in ballof.items() if q}, 'nets': {n: sol[n] for n in new()}, 'soft': [short(n) for n in SOFT if n in sol and sol[n] is not loc[n]], 'left': [short(n) for n in bad] + [short(n) for n in failed]}
best = None
def tell(r, t1): print('seed %d %s cost %.1f length %.1f through %d micro %d bends %d %s moved %d %s left %s  %.1f s' % (r['seed'], 'ok ' if r['ok'] else 'NOT', r['cost'], r['length'], r['through'], r['micro'], r['bends'], r['layers'], len(r['soft']), {short(n): q for n, q in r['balls'].items()}, r['left'], time.time() - t1), flush=True)
for sd in range(SEED, SEED + CFG.get('seeds', 1)):
    t1 = time.time(); r = solve(sd, CFG.get('seeds', 1) == 1)
    tell(r, t1)
    if best is None or (not r['ok'], len(r['left']), r['cost']) < (not best['ok'], len(best['left']), best['cost']): best = r; json.dump(best, open(sys.argv[3], 'w'), default=float)
    if time.time() - t0 > CFG.get('time', 60): break
t1 = time.time()
if best['ok']: best = solve(best['seed'], tidy=True, start=best); print('TIDY', end=' '); tell(best, t1); json.dump(best, open(sys.argv[3], 'w'), default=float)
