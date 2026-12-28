#!/usr/bin/env python3
"""through_caps_reg_2812.py IN OUT LOG.json : the outputs of the small regulators run THROUGH their capacitors too (28.12.2026, approved by the project manager).
+3.3 VA: tab of U105, C141, C142, then the vias. +2.5 V: U103, C131, C132, then the microvia. +2.8 V input: C133, then U104.
+1.1 V: L101, C122, C123 (now on the front, right at the inductor), then the vias into In4. +1.8 V: L102, C127, C126 (both on the back), then the vias into In3."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); KEEP = []; P = lambda v: (v.x / 1e6, v.y / 1e6); V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); area = collections.defaultdict(list)
F, BK = 'F.Cu', 'B.Cu'; UP, LF, U, D = (1, 0), (-1, 0), (0, -1), (0, 1); U403 = next(str(n) for n in b.GetNetsByName() if str(n).endswith('Net-(U403B-+)'))
def place(ref, a, b_=None, side=None):          # pad 1 at a, turned so that pad 2 looks towards b_
    f = b.FindFootprintByReference(ref); best = None
    if side is not None and f.IsFlipped() != (side == BK): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    for k in (0, 90, 180, 270):
        f.SetOrientationDegrees(k); q = {p.GetNumber(): P(p.GetPosition()) for p in reversed(list(f.Pads())) if p.GetNumber()}; d = (q['2'][0] - q['1'][0], q['2'][1] - q['1'][1]); s = d[0] * b_[0] + d[1] * b_[1]
        if best is None or s > best[0]: best = (s, k)
    f.SetOrientationDegrees(best[1]); q = next(P(p.GetPosition()) for p in f.Pads() if p.GetNumber() == '1'); o = P(f.GetPosition()); f.SetPosition(V((o[0] + a[0] - q[0], o[1] + a[1] - q[1])))
# ---- old copper away
def box(t): return P(t.GetPosition()) if t.GetClass() == 'PCB_VIA' else tuple((x + y) / 2 for x, y in zip(P(t.GetStart()), P(t.GetEnd())))
near = lambda q, l, d=.06: any(math.dist(q, a) < d for a in l)
for t in list(b.GetTracks()):
    n = t.GetNetname(); s = n.split('/')[-1]; x, y = q = box(t); v = t.GetClass() == 'PCB_VIA'; l = '' if v else b.GetLayerName(t.GetLayer()); go = False
    if s == '+3.3VA': go = (v and near(q, [(29.82, 36.13), (29.82, 36.53), (29.82, 36.94)])) or l == 'In1.Cu' and x < 31 and y < 45 or l == F and abs(x - 36.12) < .02 and y < 40
    elif s == '+2V5': go = v and near(q, [(35.81, 35.06)])
    elif s == '+3V3': go = l == BK and 37.8 < x < 39.7 and abs(y - 40.27) < .03 or t.GetClass() == 'PCB_ARC' and l == BK and math.dist(P(t.GetStart()), (38.115, 40.268)) < .03 or t.GetClass() == 'PCB_ARC' and l == BK and math.dist(P(t.GetEnd()), (38.115, 40.268)) < .03
    elif s == '+1V1': go = v and x > 31 and x < 33
    elif s == '+1V8': go = v and near(q, [(31.48, 40.4), (32.12, 40.4), (32.77, 40.4)]) or l == F and 31 < x < 33 and 40 < y < 42
    elif s == 'GND': go = v and near(q, [(32.4, 35.16), (32.4, 38.58), (33.95, 42.4)]) or l == BK and near(q, [(33.085, 31.41), (33.085, 35.16), (33.085, 38.58)]) or l == F and near(q, [(33.95, 41.885)])
    elif n == U403: go = v and near(q, [(25.44, 43.4), (27.84, 43.4)]) or l == F and 25 < x < 28 and abs(y - 43.4) < .05 or l == 'In4.Cu' and x < 25.6 and y > 43 or l == 'In1.Cu' and 27.8 < x < 29 and 43.3 < y < 44.6
    if go: b.Remove(t); KEEP.append(t)
for z in list(b.Zones()):
    c = P(z.GetBoundingBox().GetCenter()); n = z.GetNetname(); s = n.split('/')[-1]; go = False; f = z.IsOnLayer(pcbnew.F_Cu); k = z.IsOnLayer(pcbnew.B_Cu)
    if z.IsTeardropArea():
        go = s == '+3.3VA' and c[1] < 45 and (z.IsOnLayer(pcbnew.In1_Cu) and c[0] < 31 or f and 35.5 < c[0] < 37) or s == '+3V3' and k and 37.5 < c[0] < 39.9 and 39.9 < c[1] < 40.7 or s in ('+1V1', '+1V8') and 31 < c[0] < 35 and c[1] < 45 or \
            s == 'GND' and 32 < c[0] < 34.7 and (k and 31 < c[1] < 39.5 or f and 40.5 < c[1] < 43) or n == U403 and 24.5 < c[0] < 29 and 43 < c[1] < 45 or s == '+2V5' and math.dist(c, (35.9, 35.06)) < .5
    elif s == '+1V8' and k and z.GetAssignedPriority() == 24: go = True
    elif s == '+1V1' and k and z.GetAssignedPriority() == 23:
        o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); [o.Append(V(q)) for q in ((25.7, 40.95), (27.7, 40.95), (27.7, 44.9), (25.7, 44.9))]
    elif s == '+1V1' and z.IsOnLayer(pcbnew.In4_Cu):          # the vias of the inductor must not touch the plane: only those behind the capacitors do
        o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); [o.Append(V(q)) for q in ((24.6, 23.7), (90.7, 23.7), (90.7, 27.2), (39.2, 27.2), (39.2, 45.0), (28.4, 45.0), (28.4, 40.8), (24.6, 40.8))]
    if go: b.Remove(z); KEEP.append(z)
# ---- new copper
def track(n, l, w, a, e):
    t = pcbnew.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(e)); t.SetWidth(round(w * 1e6)); t.SetLayer(b.GetLayerID(l)); t.SetNet(b.FindNet(n)); b.Add(t)
def bend(n, l, w, a, c, e, r):          # arc of radius r in the corner c between the directions to a and e; gives back its two ends
    u, v = [((q[0] - c[0]) / math.dist(q, c), (q[1] - c[1]) / math.dist(q, c)) for q in (a, e)]; phi = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); k = r / math.tan(phi / 2); m = (u[0] + v[0], u[1] + v[1]); L = math.hypot(*m); d = r / math.sin(phi / 2) - r
    p, q = (c[0] + u[0] * k, c[1] + u[1] * k), (c[0] + v[0] * k, c[1] + v[1] * k); x = pcbnew.PCB_ARC(b); x.SetStart(V(p)); x.SetMid(V((c[0] + m[0] / L * d, c[1] + m[1] / L * d))); x.SetEnd(V(q)); x.SetWidth(round(w * 1e6)); x.SetLayer(b.GetLayerID(l)); x.SetNet(b.FindNet(n)); b.Add(x); return p, q
def path(n, l, w, *pts):          # points; a corner given as (x, y, r) is rounded
    at = pts[0][:2]
    for i, c in enumerate(pts[1:-1], 1):
        if len(c) == 3: p, q = bend(n, l, w, at, c[:2], pts[i + 1][:2], c[2]); track(n, l, w, at, p); at = q
        else: track(n, l, w, at, c); at = c
    track(n, l, w, at, pts[-1][:2])
def via(n, x, y, d=.5, h=.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V((x, y))); v.SetWidth(round(d * 1e6)); v.SetDrill(round(h * 1e6)); v.SetNet(b.FindNet(n)); b.Add(v)
def micro(n, x, y, top, bot):
    v = pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(b.GetLayerID(top), b.GetLayerID(bot)); v.SetPosition(V((x, y))); v.SetWidth(250000); v.SetDrill(100000); v.SetNet(b.FindNet(n)); b.Add(v); area[n].append((x, y))
def thru(n, x, y, d=.5, h=.3): via(n, x, y, d, h); area[n].append((x, y))
# ---- +3.3 VA
A = '+3.3VA'; path(A, F, .4, (36.115, 36.53), (36.115, 31.41), (36.115, 29.2), (36.115, 27.3, .8), (34.9, 27.3), (34.25, 27.3), (33.6, 27.3)); [thru(A, x, 27.3) for x in (34.9, 34.25, 33.6)]
path(A, 'In1.Cu', .7, (34.9, 27.3), (34.25, 27.3), (33.6, 27.3), (23.9, 27.3, 1.5), (23.9, 44.25, 1.5), (22.1, 44.25), (21.45, 44.25), (20.8, 44.25)); area[A] += [(x, 44.25) for x in (22.1, 21.45, 20.8)]
# ---- +2.5 V
n = '+2V5'; micro(n, 35.81, 37.95, 'In6.Cu', BK); x0 = next(t for t in b.GetTracks() if t.GetNetname() == n and t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.In6_Cu and math.dist(box(t), (36.49, 35.06)) < .1); e = max(P(x0.GetStart()), P(x0.GetEnd())); b.Remove(x0); KEEP.append(x0)
path(n, 'In6.Cu', .2, (35.81, 37.95), (35.81, 35.06, .8), e)
# ---- U104 input
n = '+3V3'; track(n, BK, .3, (37.815, 40.2675), (37.815, 40.568)); path(n, 'In6.Cu', .4, (39.69, 40.27), (35.84, 40.27, .8), (35.84, 38.83)); micro(n, 35.84, 38.83, 'In6.Cu', BK); area[n] += [(39.69, 40.27), (37.81, 40.27)]
# ---- +1.1 V, front
n = '+1V1'; Y1, Y2 = 44.01, 42.19
place('C122', (27.3, Y1), U, F); place('C123', (29.3, Y1), U, F)
path(n, F, .5, (25.95, 41.5), (25.95, 42.15), (25.95, 42.8), (25.95, Y1, .6), (27.3, Y1), (29.3, Y1), (30.4, Y1)); track(n, F, .5, (30.4, Y1), (30.4, 44.6)); thru(n, 30.4, Y1); thru(n, 30.4, 44.6); bend(n, F, .5, (29.9, Y1), (30.4, Y1), (30.4, 44.6), .55); area[n] += [(25.95, 42.15), (25.95, 42.8)]
path('GND', F, .4, (27.3, Y2), (27.815, Y2), (29.3, Y2), (29.8, Y2)); [(path('GND', F, .4, (x, Y2), (x, 41.45)), thru('GND', x, 41.45, .4, .3)) for x in (27.815, 29.8)]
[bend('GND', F, .4, (27.815 + k, Y2), (27.815, Y2), (27.815, 41.45), .4) for k in (-.5, 1)]; bend('GND', F, .4, (29.3, Y2), (29.8, Y2), (29.8, 41.45), .4)
thru(U403, 24.95, 43.6, .45, .3); path(U403, 'In1.Cu', .1, (24.95, 43.6), (28.04, 43.6), (29.04, 44.6)); path(U403, 'In4.Cu', .1, (24.95, 43.6), (24.95, 45.1, .15), (25.59, 45.1))
# ---- +1.8 V, back
n = '+1V8'; X = 33.75; place('C127', (X, 40.67), D, BK); place('C126', (X, 39.03), U, BK)
path(n, BK, .8, (31.79, 42.92), (31.79, 40.67, .8), (X, 40.67)); path(n, BK, .8, (X, 40.67), (X, 39.03)); path(n, BK, .5, (X, 39.03), (32.45, 39.03), (31.8, 39.03)); [thru(n, x, 39.03) for x in (32.45, 31.8)]
path(n, 'In6.Cu', .2, (29.8, 40.4), (31.8, 40.4, .8), (31.8, 39.03))
path('GND', BK, .4, (X, 42.49), (32.77, 42.49)); thru('GND', 32.77, 42.49, .45, .3); path('GND', BK, .5, (X, 37.21), (X, 35.8)); thru('GND', X, 35.8)
for t in list(b.GetTracks()):          # the old piece of the +1.8 V sense line
    if t.GetNetname() == n and t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcbnew.In6_Cu and math.dist(box(t), (30.64, 40.4)) < .05: b.Remove(t); KEEP.append(t)
for r in 'C122 C123 C126 C127 C131 C132 C133 C141 C142 L102 U103 U104 U105'.split():
    for p in b.FindFootprintByReference(r).Pads():
        if p.GetNetname(): area[p.GetNetname()].append(P(p.GetPosition()))
b.Save(sys.argv[2]); json.dump(dict(area=area), open(sys.argv[3], 'w')); print('done')
