#!/usr/bin/env python3
"""labels.py IN OUT : the names of parts that lie on pads, frames or other names move to the nearest free place beside their part (31.12.2026).
Everything is compared as upright boxes; a frame counts as its four thin sides, so a name may stand inside a large one."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; FM = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(FM(x), FM(y)); moved = []; left = []
box = lambda q, m=0: (mm(q.GetLeft()) - m, mm(q.GetTop()) - m, mm(q.GetRight()) + m, mm(q.GetBottom()) + m)
hit = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
E = box(b.GetBoardEdgesBoundingBox())
for silk, cu in ((pcbnew.F_SilkS, pcbnew.F_Cu), (pcbnew.B_SilkS, pcbnew.B_Cu)):
    pads = [box(p.GetBoundingBox(), .1) for p in b.GetPads() if p.IsOnLayer(cu)]; line = []; N = {}
    for g in [g for f in b.GetFootprints() for g in f.GraphicalItems()] + list(b.GetDrawings()):
        if g.GetLayer() != silk: continue
        q = box(g.GetBoundingBox(), .05)
        if g.GetClass() == 'PCB_SHAPE' and g.GetShape() == pcbnew.SHAPE_T_RECT: l, t, r, d = q; line += [(l, t, l + .25, d), (r - .25, t, r, d), (l, t, r, t + .25), (l, d - .25, r, d)]
        else: line.append(q)
    for f in b.GetFootprints():
        r = f.Reference()
        if r.GetLayer() == silk and r.IsVisible(): N[f.GetReference()] = (f, r, box(r.GetBoundingBox(), -.05))
    def cost(n, q, near=lambda B: B): return 99 if q[0] < E[0] + .4 or q[2] > E[2] - .4 or q[1] < E[1] + .4 or q[3] > E[3] - 7 else 4 * sum(hit(q, p) for p in near(pads)) + 2 * sum(hit(q, p) for p in near(line)) + 3 * sum(m != n and hit(q, o[2]) for m, o in N.items())
    for n in sorted(N):
        f, r, q0 = N[n]; c0 = cost(n, q0)
        if not c0: continue
        P0 = [p.GetPosition() for p in f.Pads()]; cx, cy = mm(f.GetPosition().x), mm(f.GetPosition().y); bb = box(f.GetBoundingBox(False)); s0 = mm(r.GetTextSize().x); best = (c0, 9, mm(r.GetPosition().x), mm(r.GetPosition().y), r.GetTextAngle().AsDegrees(), s0); a = (cx - 6, cy - 6, cx + 6, cy + 6)
        loc = [[p for p in B if hit(a, p)] for B in (pads, line)]; near = lambda B: loc[0] if B is pads else loc[1]
        for sz in sorted({s0, .8}, reverse=True):
            if sz > s0 + .01: continue
            for ang in (0, 90):
                r.SetTextSize(V(sz, sz)); r.SetTextThickness(FM(max(.1, sz * .15))); r.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); r.SetPosition(V(cx, cy)); t = box(r.GetBoundingBox(), -.05); t = (t[0] - cx, t[1] - cy, t[2] - cx, t[3] - cy)
                for i in range(-50, 51):
                    for j in range(-50, 51):
                        x, y = cx + i * .1, cy + j * .1; q = (x + t[0], y + t[1], x + t[2], y + t[3]); out = max(q[0] - bb[2], bb[0] - q[2], q[1] - bb[3], bb[1] - q[3])
                        if out > .6: continue
                        d = math.dist((x, y), (cx, cy)) + (.3 if ang else 0) + (s0 - sz)
                        if best[0] == 0 and d >= best[1]: continue
                        c = cost(n, q, near)
                        if (c, d) < best[:2]: best = (c, d, x, y, ang, sz)
            if best[0] == 0: break
        _, _, x, y, ang, sz = best; r.SetTextSize(V(sz, sz)); r.SetTextThickness(FM(max(.1, sz * .15))); r.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); r.SetPosition(V(x, y)); N[n] = (f, r, box(r.GetBoundingBox(), -.05)); (moved if best[1] < 9 else left).append((n, c0, best[0]))
b.Save(sys.argv[2]); print('names moved', len(moved), 'still touching', [m for m in moved + left if m[2]])
