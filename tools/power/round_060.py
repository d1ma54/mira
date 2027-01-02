#!/usr/bin/env python3
"""round_060.py IN.kicad_pcb TEES.json OUT.kicad_pcb : joints that the writer of tracks could not round (two lines a little apart, hand-laid copper, little room) get the largest
arc that fits: .6 … .1 mm, at least .222 mm to foreign copper. TEES.json = list of tools/upper/finish/tees.py. An arc runs between two straight tracks of one net that are
square to each other, tangent to both; nothing is moved or taken away."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm, FM = pcbnew.ToMM, pcbnew.FromMM; V = lambda p: pcbnew.VECTOR2I(FM(float(p[0])), FM(float(p[1]))); P = lambda v: (mm(v.x), mm(v.y)); ARC, TR, VIA = pcbnew.PCB_ARC_T, pcbnew.PCB_TRACE_T, pcbnew.PCB_VIA_T
LN = {b.GetLayerName(l): l for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)}; T = [t.Cast() for t in b.GetTracks()]; PADS = list(b.GetPads()); ZN = [z for z in b.Zones() if not z.GetIsRuleArea()]
def copper(net, l, q):
    v = V(q); return any(t.GetNetname() == net and t.IsOnLayer(l) and t.HitTest(v) for t in T) or any(p.GetNetname() == net and p.IsOnLayer(l) and p.HitTest(v) for p in PADS) or any(z.GetNetname() == net and z.IsOnLayer(l) and z.HitTestFilledArea(l, v, 0) for z in ZN)
def free(net, l, pts, w, cl=.222):
    s = pcbnew.SHAPE_LINE_CHAIN(); [s.Append(V(p)) for p in pts]; d = FM(cl + w / 2) - 1000; x = [p[0] for p in pts]; y = [p[1] for p in pts]; B = pcbnew.BOX2I(V((min(x) - 1, min(y) - 1)), pcbnew.VECTOR2I(FM(max(x) - min(x) + 2), FM(max(y) - min(y) + 2)))
    for o in T + PADS:
        if o.GetNetname() == net or not o.IsOnLayer(l) or not o.GetBoundingBox().Intersects(B): continue
        if o.GetEffectiveShape(l).Collide(s, d): return False
    for z in ZN:                                                             # foreign supply areas do not give way in a file that is already filled
        if z.GetNetname() not in (net, 'GND') and z.IsOnLayer(l) and z.GetBoundingBox().Intersects(B) and z.GetFilledPolysList(l).Collide(s, d): return False
    return True
J = json.load(open(sys.argv[2])); done = []; seen = set()
for q in J:
    l = LN[q['layer']]; net = next((n for n in {t.GetNetname() for t in T} if n == q['net'] or n.split('/')[-1] == q['net'].split('/')[-1]), None); c = (q['x'], q['y'])
    if (net, l, round(c[0], 1), round(c[1], 1)) in seen: continue
    seen.add((net, l, round(c[0], 1), round(c[1], 1))); H, S = [], []
    for t in T:
        if t.Type() != TR or t.GetNetname() != net or t.GetLayer() != l: continue
        a, e = P(t.GetStart()), P(t.GetEnd()); w = mm(t.GetWidth())
        if abs(a[1] - e[1]) < .003 and abs(a[0] - e[0]) > .02: H.append([a[1], min(a[0], e[0]), max(a[0], e[0]), w])
        elif abs(a[0] - e[0]) < .003 and abs(a[1] - e[1]) > .02: S.append([a[0], min(a[1], e[1]), max(a[1], e[1]), w])
    def join(X):                                                             # pieces of one line that follow each other
        X.sort(key=lambda z: (round(z[0], 2), z[1])); o = []
        for z in X:
            if o and abs(o[-1][0] - z[0]) < .004 and z[1] <= o[-1][2] + .004: o[-1][2] = max(o[-1][2], z[2]); o[-1][3] = min(o[-1][3], z[3])
            else: o.append(list(z))
        return o
    H, S = join(H), join(S)
    for h in H:
        if abs(h[0] - c[1]) > .35: continue
        for s in S:
            Q = (s[0], h[0]); w = min(h[3], s[3])
            if math.dist(Q, c) > .36: continue
            for ux in (-1, 1):
                for uy in (-1, 1):
                    def ok(R): return h[1] - .004 <= Q[0] + ux * R <= h[2] + .004 and s[1] - .004 <= Q[1] + uy * R <= s[2] + .004
                    for R in (.6, .5, .4, .35, .3, .25, .2, .15, .1):
                        if not ok(R): continue
                        f = R * (1 - math.sqrt(.5)); m = (Q[0] + ux * f, Q[1] + uy * f); inner = (Q[0] + ux * (w / 2 + .12 * w), Q[1] + uy * (w / 2 + .12 * w))
                        if copper(net, l, inner) and copper(net, l, (Q[0] + ux * (w / 2 + .03), Q[1] + uy * (w / 2 + .03))): break
                        a, e = (Q[0] + ux * R, Q[1]), (Q[0], Q[1] + uy * R)
                        if not free(net, l, [a, m, e], w): continue
                        o = pcbnew.PCB_ARC(b); o.SetStart(V(a)); o.SetMid(V(m)); o.SetEnd(V(e)); o.SetWidth(FM(w)); o.SetLayer(l); o.SetNet(b.FindNet(net)); b.Add(o); T.append(o); done.append((net.split('/')[-1], q['layer'][0], round(Q[0] - 20, 2), round(Q[1] - 50.05, 2), R)); break
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[3]); print('arcs added', len(done), *done, sep='\n  ')
