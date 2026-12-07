#!/usr/bin/env python3
"""sr_bus.py board.kicad_pcb [--dry] [nets...] : control bus of the channel registers (SRL_ / SRR_: SCK, RCK, CLR_N, SER).
Each net lies in pieces: the row of the front registers (F rows + In1 lanes), the row of the back registers (B rows + In6 lanes),
the stub from the FPGA ball, for CLR_N also the pull-down resistor. The pieces are joined one by one: the search starts from all
copper already joined and ends on any copper (or pad) of a piece not joined yet. Five layers (F, In1, In4, In6, B), microvias
F-In1 and B-In6, through vias 0.45/0.3. Strips north of open lane ends stay free on the lane layer and free of through vias."""
import sys, math, collections
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import numpy as np, pcbnew
from pairlib import round_path, emit
from gridroute import *
try:
    from fastgrid import astar_n_fast as FAST      # numba
except Exception:
    FAST = None
import gridroute
if "--tight" in sys.argv: gridroute.M = 0.002      # rows of the band lie at pitch 0.38: a microvia on a row has 0.205 to the next row
MM = pcbnew.FromMM; V2 = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; DRY = '--dry' in sys.argv; only = [a for a in sys.argv[2:] if not a.startswith('--')]
b = pcbnew.LoadBoard(fn); it = Items(b)
F, I1, I4, I6, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In4_Cu, pcbnew.In6_Cu, pcbnew.B_Cu
LAYS = [F, I1, I4, I6, B]; LI = {l: i for i, l in enumerate(LAYS)}
new_tracks = []; new_vias = []; log = lambda *a: print(*a, flush=True)

def pieces(net):
    """groups of items of the net joined by copper: [(segments [(x1,y1,x2,y2,layer)], pads [(x,y,layers)])]"""
    items = [p for p in b.GetPads() if p.GetNetname() == net] + [t for t in b.GetTracks() if t.GetNetname() == net]
    par = list(range(len(items)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            la, lc = items[i].GetLayerSet(), items[j].GetLayerSet(); cm = [l for l in la.CuStack() if lc.Contains(l)]
            if cm and items[i].GetEffectiveShape(cm[0]).Collide(items[j].GetEffectiveShape(cm[0]), 0): par[f(i)] = f(j)
    g = collections.defaultdict(lambda: ([], []))
    for i, x in enumerate(items):
        if isinstance(x, pcbnew.PAD):
            p = x.GetPosition(); g[f(i)][1].append((mm(p.x), mm(p.y), [l for l in LAYS if x.IsOnLayer(l)]))
        elif x.Type() == pcbnew.PCB_VIA_T:
            p = x.GetPosition(); g[f(i)][1].append((mm(p.x), mm(p.y), [l for l in LAYS if x.IsOnLayer(l)]))
        else:
            s, e = x.GetStart(), x.GetEnd()
            if x.GetLayer() in LI: g[f(i)][0].append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), x.GetLayer()))
    return [v for v in g.values()]

# open lane ends: strips to keep
lanes = []
for a in it.tr:
    if a[5] in (I1, I6) and abs(a[0] - a[2]) < 0.01 and 44.55 < min(a[1], a[3]) < 45.35 and max(a[1], a[3]) > 45.5:
        x, ye = a[0], min(a[1], a[3])
        if any((abs(t[0] - x) < 0.02 and abs(t[1] - ye) < 0.02 or abs(t[2] - x) < 0.02 and abs(t[3] - ye) < 0.02) and t is not a and t[6] == a[6] for t in it.tr): continue
        if any(abs(v[0] - x) < 0.02 and abs(v[1] - ye) < 0.02 and v[5] == a[6] for v in it.vi): continue
        lanes.append((x, ye, a[5]))
log('open lane ends', len(lanes))

def join(net, win, rows_only=False):
    ps = pieces(net)
    if rows_only:      # only the two register rows (pieces with register pads, y > 47), joined to each other
        ps = [p for p in ps if any(q[1] > 47 for q in p[1])]
    if len(ps) < 2: return True
    W = Win(win[0], win[1], win[2], win[3], win[0], win[1])
    T, Vm, Mi = masks(it, W, net, LAYS, micro=[(F, I1), (B, I6)], via=True)
    X = W.X[None, :]; Y = W.Y[:, None]
    for x, ye, lay in lanes:
        strip = (np.abs(X - x) < 0.31) & (Y < ye + 0.01) & (Y > ye - 2.6)
        T[lay] = T[lay] | strip; Vm = Vm | ((np.abs(X - x) < 0.66) & (Y < ye + 0.01) & (Y > ye - 2.6))
    bl = [T[l] for l in LAYS]
    trans = [(LI[F], LI[I1], Mi[(F, I1)], 1.0), (LI[B], LI[I6], Mi[(B, I6)], 1.0)]
    for i in range(5):
        for j in range(i + 1, 5): trans.append((i, j, Vm, 3.0))
    def paint(piece):
        m = [np.zeros((W.ny, W.nx), bool) for _ in LAYS]
        for x1, y1, x2, y2, l in piece[0]: W.seg(m[LI[l]], x1, y1, x2, y2, 0.03)
        for x, y, ls in piece[1]:
            for l in ls: W.seg(m[LI[l]], x, y, x, y, 0.03)
        return m
    # start from the piece that holds the FPGA ball
    ps.sort(key=lambda p: -sum(1 for q in p[1] if 80 < q[0] < 94 and 31 < q[1] < 44.2))
    src = paint(ps[0]); rest = [paint(p) for p in ps[1:]]; okall = True
    while rest:
        starts = [(li, int(ix), int(iy)) for li in range(5) for iy, ix in zip(*np.nonzero(src[li] & ~bl[li]))]
        tgt = [np.any([r[li] for r in rest], axis=0) for li in range(5)]
        anyt = np.any(tgt, axis=0); ys, xs = np.nonzero(anyt)
        if not starts or not len(xs): log('  ', net.split('/')[-1], 'piece outside the window'); return False
        H = None
        r = FAST(W, bl, starts, tgt, trans, H, limit=6000000) if FAST else astar_n(W, bl, starts, lambda li, ix, iy: tgt[li][iy, ix], trans, H, limit=6000000)
        if not r:
            log('   FAIL', net.split('/')[-1], 'pieces left', len(rest))
            if '--why' in sys.argv:      # flood fill from the joined copper: how far does it get on each layer, how close to each piece
                from collections import deque
                seen = [np.zeros((W.ny, W.nx), bool) for _ in LAYS]; dq = deque(starts)
                for li, ix, iy in starts: seen[li][iy, ix] = True
                nbr = {}
                for la, lb, m, c in trans: nbr.setdefault(la, []).append((lb, m)); nbr.setdefault(lb, []).append((la, m))
                while dq:
                    li, ix, iy = dq.popleft()
                    for dx, dy in DIRS:
                        jx, jy = ix + dx, iy + dy
                        if 0 <= jx < W.nx and 0 <= jy < W.ny and not bl[li][jy, jx] and not seen[li][jy, jx]: seen[li][jy, jx] = True; dq.append((li, jx, jy))
                    for lb, m in nbr.get(li, ()):
                        if not m[iy, ix] and not bl[lb][iy, ix] and not seen[lb][iy, ix]: seen[lb][iy, ix] = True; dq.append((lb, ix, iy))
                for li, l in enumerate(LAYS):
                    ys, xs = np.nonzero(seen[li])
                    if len(xs): log('     %s reached x %.2f-%.2f y %.2f-%.2f (%d nodes)' % (b.GetLayerName(l)[:3], W.X[xs.min()], W.X[xs.max()], W.Y[ys.min()], W.Y[ys.max()], len(xs)))
                for n, m in enumerate(rest):
                    best = (9e9, None)
                    for li in range(5):
                        ty, tx = np.nonzero(m[li]); sy, sx = np.nonzero(seen[li])
                        if len(tx) and len(sx):
                            for k in range(0, len(tx), max(1, len(tx) // 60)):
                                dd = np.hypot(W.X[sx] - W.X[tx[k]], W.Y[sy] - W.Y[ty[k]]); q = dd.argmin()
                                if dd[q] < best[0]: best = (dd[q], '%s from (%.2f, %.2f) to piece at (%.2f, %.2f)' % (b.GetLayerName(LAYS[li])[:3], W.X[sx[q]], W.Y[sy[q]], W.X[tx[k]], W.Y[ty[k]]))
                    log('     piece %d: nearest approach %.2f mm, %s' % (n, best[0], best[1]))
            return False
        li, ix, iy = r[1][-1]; k = [n for n, m in enumerate(rest) if m[li][iy, ix]][0]
        runs = split_layers(r[1]); desc = []
        for n, (l, nodes) in enumerate(runs):
            if n:
                x, y = W.xy(nodes[0][1], nodes[0][2]); pl = runs[n - 1][0]; pair = {LAYS[pl], LAYS[l]}
                micro = pair == {F, I1} or pair == {B, I6}
                top, bot = (F, I1) if pair == {F, I1} else (I6, B)
                it.add_via(x, y, net, not micro, F if not micro else top, B if not micro else bot); new_vias.append((x, y, net, not micro, top, bot))
                m2 = [np.zeros((W.ny, W.nx), bool) for _ in LAYS]
                for q in (range(5) if not micro else (pl, l)): W.seg(src[q], x, y, x, y, 0.03)
                desc.append('%s(%.2f,%.2f)' % ('via' if not micro else 'uvia', x, y))
            if len(nodes) > 1:
                pts = vertices(W, nodes); it.add_track(pts, LAYS[l], net); new_tracks.append((pts, LAYS[l], net))
                for a, c in zip(pts, pts[1:]): W.seg(src[l], a[0], a[1], c[0], c[1], 0.03)
                desc.append('%s %.1f mm' % (b.GetLayerName(LAYS[l])[:3], sum(math.dist(a, c) for a, c in zip(pts, pts[1:]))))
        for q in range(5): src[q] |= rest[k][q]
        rest.pop(k); log('  ', net.split('/')[-1], 'cost %.1f:' % r[0], ' '.join(desc))
        # new copper blocks nothing of its own net; other nets are re-painted at the next join() call
    return True

NETS = [('SRL_CLR_N', (64, 36.0, 87, 47.0)), ('SRL_SER', (70, 37.5, 84, 47.0)), ('SRL_SCK', (70, 37.5, 87, 47.0)), ('SRL_RCK', (64, 32.0, 87, 47.0)),
        ('SRR_CLR_N', (86, 29.5, 106, 47.0)), ('SRR_SER', (88, 37.5, 103, 47.0)), ('SRR_SCK', (86, 32.0, 108, 47.0)), ('SRR_RCK', (86, 32.0, 108, 47.0))]      # reset first: its row is the southernmost
bad = []
full = lambda key: [n for n in map(str, b.GetNetsByName()) if n.endswith('/' + key) or n == key][0]
# 1. rows of the front and of the back registers are joined above the channels, away from the FPGA, where through vias fit
ROWS = [('SRL_CLR_N', (30, 42.0, 75, 47.0)), ('SRL_RCK', (30, 42.0, 75, 47.0)), ('SRL_SCK', (30, 42.0, 75, 47.0)),
        ('SRR_CLR_N', (98, 42.0, 140, 47.0)), ('SRR_RCK', (98, 42.0, 140, 47.0)), ('SRR_SCK', (98, 42.0, 140, 47.0))]
if '--no-rows' not in sys.argv:
    for key, win in ROWS:
        if only and key not in only: continue
        log(key, 'rows')
        if not join(full(key), win, rows_only=True): bad.append(key + ' rows')
# 2. the stub from the FPGA ball (and the pull-down of CLR_N) to the nearest joined copper
if only: NETS = [(k, dict(NETS)[k]) for k in only]      # nets given on the command line are routed in that order
for key, win in NETS:
    if '--rows-only' in sys.argv: break
    log(key)
    if not join(full(key), win): bad.append(key)
log('failed:', bad, '| new tracks %d (%.1f mm), vias %d through + %d micro' % (len(new_tracks), sum(math.dist(a, c) for p, _, _ in new_tracks for a, c in zip(p, p[1:])),
    sum(1 for v in new_vias if v[3]), sum(1 for v in new_vias if not v[3])))
if DRY: sys.exit()
for pts, layer, net in new_tracks:
    emit(b, round_path([(p[0], p[1], 0.15) for p in pts]), layer, b.FindNet(net), 0.1)
for x, y, net, thr, top, bot in new_vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(V2(x, y)); v.SetNet(b.FindNet(net))
    if thr: v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(F, B); v.SetWidth(F, MM(0.45)); v.SetDrill(MM(0.3))
    else: v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(top, bot); v.SetWidth(top, MM(0.25)); v.SetDrill(MM(0.1))
    b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
