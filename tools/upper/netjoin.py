#!/usr/bin/env python3
"""netjoin.py : joins the pieces of a net (pads and copper not yet connected) one by one on five layers.
Used by scope_out.py; the same search as in sr_bus.py, with a distance heuristic so that large windows stay fast."""
import sys, math, collections
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import numpy as np, pcbnew
from gridroute import *
try:
    from fastgrid import astar_n_fast as FAST      # numba; the pure Python search is the fallback
except Exception:
    FAST = None
F, I1, I4, I6, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In4_Cu, pcbnew.In6_Cu, pcbnew.B_Cu
LAYS = [F, I1, I4, I6, B]; LI = {l: i for i, l in enumerate(LAYS)}


class Joiner:
    def __init__(self, b, it, log=print):
        self.b = b; self.it = it; self.log = log; self.new_tracks = []; self.new_vias = []; self.extra = collections.defaultdict(list)
        self.lanes = []
        for a in it.tr:
            if a[5] in (I1, I6) and abs(a[0] - a[2]) < 0.01 and 44.55 < min(a[1], a[3]) < 45.35 and max(a[1], a[3]) > 45.5:
                x, ye = a[0], min(a[1], a[3])
                if any((abs(t[0] - x) < 0.02 and abs(t[1] - ye) < 0.02 or abs(t[2] - x) < 0.02 and abs(t[3] - ye) < 0.02) and t is not a and t[6] == a[6] for t in it.tr): continue
                if any(abs(v[0] - x) < 0.02 and abs(v[1] - ye) < 0.02 and v[5] == a[6] for v in it.vi): continue
                self.lanes.append((x, ye, a[5], a[6]))

    def pieces(self, net):
        """[(segments [(x1,y1,x2,y2,layer)], points [(x,y,[layers])])] : items of the net grouped by copper contact,
        copper laid in this run included"""
        b = self.b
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
            if isinstance(x, pcbnew.PAD) or x.Type() == pcbnew.PCB_VIA_T:
                p = x.GetPosition(); g[f(i)][1].append((mm(p.x), mm(p.y), [l for l in LAYS if x.IsOnLayer(l)]))
            elif x.GetLayer() in LI:
                s, e = x.GetStart(), x.GetEnd(); g[f(i)][0].append((mm(s.x), mm(s.y), mm(e.x), mm(e.y), x.GetLayer()))
        return list(g.values())

    def join(self, net, margin=3.0, ownc=0.2, select=None, first=None, viacost=3.0, limit=3000000, why=False):
        """joins all pieces of the net (or those passing select(piece)); first(piece) -> True marks the piece to start from.
        Returns (ok, length mm, through vias, microvias)"""
        it = self.it; ps = self.pieces(net)
        if select: ps = [p for p in ps if select(p)]
        if len(ps) < 2: return True, 0.0, 0, 0
        pts = [(q[0], q[1]) for p in ps for q in p[1]] + [(s[0], s[1]) for p in ps for s in p[0]] + [(s[2], s[3]) for p in ps for s in p[0]]
        x0 = min(p[0] for p in pts) - margin; x1 = max(p[0] for p in pts) + margin
        y0 = max(29.0, min(p[1] for p in pts) - margin); y1 = min(47.3, max(p[1] for p in pts) + margin)
        W = Win(x0, y0, x1, y1, x0, y0)
        T, Vm, Mi = masks(it, W, net, LAYS, micro=[(F, I1), (B, I6)], via=True, ownc=ownc)
        X = W.X[None, :]; Y = W.Y[:, None]
        for x, ye, lay, ln in self.lanes:
            if ln == net: continue
            T[lay] = T[lay] | ((np.abs(X - x) < 0.31) & (Y < ye + 0.01) & (Y > ye - 2.6))
            Vm = Vm | ((np.abs(X - x) < 0.66) & (Y < ye + 0.01) & (Y > ye - 2.6))
        bl = [T[l] for l in LAYS]
        trans = [(LI[F], LI[I1], Mi[(F, I1)], 1.0), (LI[B], LI[I6], Mi[(B, I6)], 1.0)]
        for i in range(5):
            for j in range(i + 1, 5): trans.append((i, j, Vm, viacost))
        def paint(piece):
            m = [np.zeros((W.ny, W.nx), bool) for _ in LAYS]; sm = []
            for xa, ya, xb, yb, l in piece[0]:
                W.seg(m[LI[l]], xa, ya, xb, yb, 0.03); n = max(1, int(math.hypot(xb - xa, yb - ya) / 0.5))
                sm += [(xa + (xb - xa) * k / n, ya + (yb - ya) * k / n) for k in range(n + 1)]
            for x, y, ls in piece[1]:
                for l in ls: W.seg(m[LI[l]], x, y, x, y, 0.03)
                sm.append((x, y))
            return m, sm
        if first: ps.sort(key=lambda p: not first(p))
        src, _ = paint(ps[0]); rest = [paint(p) for p in ps[1:]]; L = 0.0; nt = nm = 0
        while rest:
            starts = [(li, int(ix), int(iy)) for li in range(5) for iy, ix in zip(*np.nonzero(src[li] & ~bl[li]))]
            tgt = [np.any([r[0][li] for r in rest], axis=0) for li in range(5)]
            if not starts: self.log('   %s: start copper is closed in' % net.split('/')[-1]); return False, L, nt, nm
            H = np.maximum(hmap_to(W, [p for r in rest for p in r[1]]) - 0.3, 0.0)
            r = FAST(W, bl, starts, tgt, trans, H, limit=limit) if FAST else astar_n(W, bl, starts, lambda li, ix, iy: tgt[li][iy, ix], trans, H, limit=limit)
            if not r:
                self.log('   %s: FAIL, pieces left %d' % (net.split('/')[-1], len(rest))); return False, L, nt, nm
            li, ix, iy = r[1][-1]; k = [n for n, m in enumerate(rest) if m[0][li][iy, ix]][0]
            runs = split_layers(r[1])
            for n, (l, nodes) in enumerate(runs):
                if n:
                    x, y = W.xy(nodes[0][1], nodes[0][2]); pl = runs[n - 1][0]; pair = {LAYS[pl], LAYS[l]}
                    micro = pair == {F, I1} or pair == {B, I6}; top, bot = (F, I1) if pair == {F, I1} else (I6, B)
                    it.add_via(x, y, net, not micro, F if not micro else top, B if not micro else bot); self.new_vias.append((x, y, net, not micro, top, bot))
                    for q in (range(5) if not micro else (pl, l)): W.seg(src[q], x, y, x, y, 0.03)
                    if micro: nm += 1
                    else: nt += 1
                if len(nodes) > 1:
                    p = vertices(W, nodes); it.add_track(p, LAYS[l], net); self.new_tracks.append((p, LAYS[l], net))
                    for a, c in zip(p, p[1:]): W.seg(src[l], a[0], a[1], c[0], c[1], 0.03)
                    L += sum(math.dist(a, c) for a, c in zip(p, p[1:]))
            for q in range(5): src[q] |= rest[k][0][q]
            rest.pop(k)
        return True, L, nt, nm

    def write(self, fn):
        from pairlib import round_path, emit
        b = self.b; MM = pcbnew.FromMM
        for pts, layer, net in self.new_tracks:
            emit(b, round_path([(p[0], p[1], 0.15) for p in pts]), layer, b.FindNet(net), 0.1)
        for x, y, net, thr, top, bot in self.new_vias:
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetNet(b.FindNet(net))
            if thr: v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(F, B); v.SetWidth(F, MM(0.45)); v.SetDrill(MM(0.3))
            else: v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(top, bot); v.SetWidth(top, MM(0.25)); v.SetDrill(MM(0.1))
            b.Add(v)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
