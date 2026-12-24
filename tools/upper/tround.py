#!/usr/bin/env python3
# tround.py pcb [shrink.json [net,net...]] : round every T/X junction of tracks on all copper layers with tangent arcs.
#  1. drop old corner fills at junctions (short diagonals / arcs whose both ends sit on other tracks of the net)
#  2. split tracks where another track of the net ends on their interior (true nodes)
#  3. at each free node of degree >= 3: for each pair of neighbouring straight branches (< 170 deg apart) add an arc
#     tangent to both; radius chosen so the arc and the two tracks leave no hole: the joint becomes one smooth piece.
#  shrink.json: {"x,y,layer": factor} from the DRC pass (0 = no fillet there)
import sys, math, json, collections, pcbnew
mm = pcbnew.ToMM; FM = pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1])
SH = json.load(open(sys.argv[2])) if len(sys.argv) > 2 else {}
NETS = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else None      # optional: only these nets, by the last part of the name
V = lambda p: pcbnew.VECTOR2I(int(round(p[0])), int(round(p[1])))
P = lambda v: (v.x, v.y)
TOL = 2000  # nm
pads = collections.defaultdict(list); vias = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads(): pads[p.GetNetCode()].append(p)
def groups():
    g = collections.defaultdict(list)
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T: continue
        if t.GetNetCode() <= 0 or NETS and t.GetNetname().split('/')[-1] not in NETS: continue
        t = t.Cast()
        g[(t.GetLayer(), t.GetNetCode())].append(t)
    return g
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T: vias[t.GetNetCode()].append(t)
def anchored(net, lay, v):
    if any(p.IsOnLayer(lay) and p.HitTest(v) for p in pads[net]): return True
    return any(math.dist(P(v), P(q.GetPosition())) < q.GetWidth(lay) / 2 for q in vias[net])
def on_interior(t, v):
    a, e = P(t.GetStart()), P(t.GetEnd())
    if math.dist(a, P(v)) < TOL or math.dist(e, P(v)) < TOL: return False
    if t.Type() != pcbnew.PCB_TRACE_T: return False
    L = math.dist(a, e)
    if L < 1: return False
    u = ((e[0] - a[0]) / L, (e[1] - a[1]) / L); w = (v.x - a[0], v.y - a[1])
    s = w[0] * u[0] + w[1] * u[1]; d = abs(w[0] * u[1] - w[1] * u[0])
    return 0 < s < L and d < TOL
def on_net(L, t, v):
    return any(o is not t and (on_interior(o, v) or any(math.dist(P(v), P(x)) < TOL for x in (o.GetStart(), o.GetEnd()))) for o in L)
# ---- 1. old corner fills
removed = 0; KEEP = []
for (lay, net), L in groups().items():
    for t in list(L):
        a, e = t.GetStart(), t.GetEnd()
        if math.dist(P(a), P(e)) > FM(1.2): continue
        if anchored(net, lay, a) or anchored(net, lay, e): continue
        others = [o for o in L if o is not t]
        ha = [o for o in others if on_interior(o, a)]; he = [o for o in others if on_interior(o, e)]
        if t.Type() == pcbnew.PCB_TRACE_T:
            dx, dy = e.x - a.x, e.y - a.y
            if abs(abs(dx) - abs(dy)) > FM(0.01): continue   # diagonals only
        if not (ha and he) or any(x is y for x in ha for y in he): continue
        # the two host tracks must meet (a real junction) close by
        meet = any(math.dist(P(x), P(y)) < TOL for o1 in ha for o2 in he for x in (o1.GetStart(), o1.GetEnd()) for y in (o2.GetStart(), o2.GetEnd()))
        if not meet: continue
        KEEP.append(t); L[:] = [o for o in L if o is not t]; removed += 1
for t in KEEP: b.Remove(t)
print('old corner fills removed', removed)
# ---- 2. split at T points
split = 0
for (lay, net), L in groups().items():
    changed = True
    while changed:
        changed = False
        ends = [v for t in L for v in (t.GetStart(), t.GetEnd())]
        for t in list(L):
            if t.Type() != pcbnew.PCB_TRACE_T: continue
            hit = [v for v in ends if on_interior(t, v)]
            # an overhang (a stub shorter than 1.5 track widths with a free far end) is not a branch: leave it alone
            def free_stub(v):
                for far in (t.GetStart(), t.GetEnd()):
                    if math.dist(P(v), P(far)) < 1.5 * t.GetWidth() and not anchored(net, lay, far) and sum(math.dist(P(far), P(x)) < TOL for x in ends) == 1: return True
                return False
            hit = [v for v in hit if not free_stub(v)]
            if not hit: continue
            v = hit[0]
            n = pcbnew.PCB_TRACK(b); n.SetStart(v); n.SetEnd(t.GetEnd()); n.SetWidth(t.GetWidth()); n.SetLayer(lay); n.SetNet(t.GetNet()); b.Add(n)
            t.SetEnd(v); L.append(n); split += 1; changed = True; break
print('tracks split', split)
# ---- 3. fillets
def rlim(phi, w):
    s = math.sin(phi / 2)
    return (w / 2 + (w / 2) / s) / (1 / s - 1)
made = []; skipped = 0
for (lay, net), L in groups().items():
    ends = collections.defaultdict(list)
    for t in L:
        for k, v in ((0, t.GetStart()), (1, t.GetEnd())): ends[(round(v.x / TOL), round(v.y / TOL))].append((t, k))
    for key, inc in ends.items():
        if len(inc) < 3: continue
        C = P(inc[0][0].GetStart() if inc[0][1] == 0 else inc[0][0].GetEnd())
        if anchored(net, lay, V(C)): continue
        br = []
        for t, k in inc:
            if t.Type() != pcbnew.PCB_TRACE_T: br.append(None); continue
            o = P(t.GetEnd() if k == 0 else t.GetStart()); l = math.dist(C, o)
            if l < 1: continue
            br.append(((o[0] - C[0]) / l, (o[1] - C[1]) / l, l, t.GetWidth(), t))
        if None in br or len(br) < 3: skipped += 1; continue
        br.sort(key=lambda q: math.atan2(q[1], q[0]))
        for i in range(len(br)):
            u1, u2 = br[i], br[(i + 1) % len(br)]
            phi = (math.atan2(u2[1], u2[0]) - math.atan2(u1[1], u1[0])) % (2 * math.pi)
            if phi > math.radians(170) or phi < math.radians(20): continue
            w = min(u1[3], u2[3])
            sk = '%.3f,%.3f,%s' % (mm(C[0]), mm(C[1]), b.GetLayerName(lay))
            f = SH.get(sk, 1.0)
            if f <= 0: continue
            r = min(2.5 * w, 0.9 * rlim(phi, w)) * f
            tn = math.tan(phi / 2)
            Lt = min(r / tn, 0.9 * u1[2], 0.9 * u2[2]); r = Lt * tn
            if r < w * 0.6: continue
            T1 = (C[0] + u1[0] * Lt, C[1] + u1[1] * Lt); T2 = (C[0] + u2[0] * Lt, C[1] + u2[1] * Lt)
            bs = (u1[0] + u2[0], u1[1] + u2[1]); n = math.hypot(*bs); bs = (bs[0] / n, bs[1] / n)
            d = r / math.sin(phi / 2); O = (C[0] + bs[0] * d, C[1] + bs[1] * d); M = (O[0] - bs[0] * r, O[1] - bs[1] * r)
            a = pcbnew.PCB_ARC(b); a.SetStart(V(T1)); a.SetMid(V(M)); a.SetEnd(V(T2)); a.SetWidth(w); a.SetLayer(lay); a.SetNet(u1[4].GetNet()); b.Add(a)
            made.append(dict(k=sk, x=mm(M[0]), y=mm(M[1]), r=round(mm(r), 3)))
b.Save(sys.argv[1]); json.dump(made, open(sys.argv[1] + '.fillets.json', 'w'))
print('fillet arcs', len(made), 'nodes skipped (arc branch)', skipped)
