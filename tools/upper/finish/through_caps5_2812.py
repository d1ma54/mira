#!/usr/bin/env python3
"""through_caps5_2812.py IN OUT LOG.json : +5 V and +3.3 V from the slot run THROUGH their input capacitors, as +-18 V do (28.12.2026, asked by the project manager).
+3.3 V: the vias into the plane move from FB104 to the far end of the row, behind D104, C107, C108.
+5 V: the ferrite moves to the bottom of the column, then C106 (U105 leaves here), C105, D103, C140, and only behind them the vias to U101, U102 and the precise ADCs."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); KEEP = []; P = lambda v: (v.x / 1e6, v.y / 1e6); V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); area = collections.defaultdict(list)
F, BK, F3 = 'F.Cu', 'B.Cu', 'Net-(FB103-Pad1)'; UP, LF = (1, 0), (-1, 0)
def place(ref, a, b_=None):          # pad 1 at a, turned so that pad 2 looks towards b_
    f = b.FindFootprintByReference(ref); best = None
    for k in (0, 90, 180, 270):
        f.SetOrientationDegrees(k); q = {p.GetNumber(): P(p.GetPosition()) for p in reversed(list(f.Pads())) if p.GetNumber()}; d = (q['2'][0] - q['1'][0], q['2'][1] - q['1'][1]); s = d[0] * b_[0] + d[1] * b_[1]
        if best is None or s > best[0]: best = (s, k)
    f.SetOrientationDegrees(best[1]); q = next(P(p.GetPosition()) for p in f.Pads() if p.GetNumber() == '1'); o = P(f.GetPosition()); f.SetPosition(V((o[0] + a[0] - q[0], o[1] + a[1] - q[1])))
# ---- old copper away
def box(t): return P(t.GetPosition()) if t.GetClass() == 'PCB_VIA' else tuple((x + y) / 2 for x, y in zip(P(t.GetStart()), P(t.GetEnd())))
near = lambda q, l: any(math.dist(q, a) < .12 for a in l)
OLDG = [(25.52, 33.35), (24.4, 34.47), (25.485, 39.2), (25.485, 37.19)]          # ground stubs of D103, C105, C106
for t in list(b.GetTracks()):
    n = t.GetNetname(); x, y = q = box(t); v = t.GetClass() == 'PCB_VIA'; l = '' if v else b.GetLayerName(t.GetLayer()); go = False
    if n == '+5V': go = l == F
    elif n == '+3V3': go = v and 136 < x < 137.3 and 27 < y < 29 or l == F and x > 130 and abs(y - 28.05) < .02
    elif n == F3: go = v and x < 23 and y < 34
    elif n == 'GND' and l == F: go = near(q, OLDG) or t.GetClass() == 'PCB_ARC' and (24.3 < x < 25.5 and 33 < y < 34.5 or 30.4 < x < 31.1 and 30.9 < y < 33.4)
    if go: b.Remove(t); KEEP.append(t)
for z in list(b.Zones()):
    c = P(z.GetBoundingBox().GetCenter()); n = z.GetNetname(); go = False
    if z.IsTeardropArea(): go = n == '+5V' and z.IsOnLayer(pcbnew.F_Cu) or n == '+3V3' and c[0] > 129 and c[1] < 29 or n == F3 and c[0] < 25 or n == 'GND' and z.IsOnLayer(pcbnew.F_Cu) and (23.5 < c[0] < 27 and 32.5 < c[1] < 40 or 30.3 < c[0] < 31.6 and 30.2 < c[1] < 33.3)
    elif z.IsOnLayer(pcbnew.F_Cu) and z.GetAssignedPriority() == 31:
        if n == '+3V3' and c[0] > 130: go = True
        if n == F3 and c[0] < 25:
            o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); [o.Append(V(q)) for q in ((21.1, 38.2), (22.4, 38.2), (22.4, 40.1), (26.55, 40.1), (26.55, 41.04), (21.1, 41.04))]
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
# ---- +3.3 V
Y = 28.05; EX = (129.6, 128.95, 128.3)
path('+3V3', F, .7, (138.06, Y), (135.0, Y), (132.9, Y), (130.85, Y), *[(x, Y) for x in EX]); [via('+3V3', x, Y) for x in EX]
# ---- +5 V
X = 27.7; T = 30.96; place('FB103', (26.13, 40.57), UP); place('C106', (X, 38.79), LF); place('C105', (X, 36.78), LF); place('D103', (X, 34.58), LF); place('C140', (X, 32.38), LF)
[via(F3, x, y) for x in (21.45, 22.05) for y in (38.55, 39.2, 39.85)]
q = next(P(p.GetPosition()) for p in b.FindFootprintByReference('FB103').Pads() if p.GetNumber() == '2')
path('+5V', F, .7, q, (X, 38.84), (X, 36.78), (X, 34.58), (X, 32.38), (X, T)); path('+5V', F, .5, (X, 38.84), (29.82, 38.84)); path('+5V', F, .5, (X, T), (23.0, T), (22.8, T)); bend('+5V', F, .5, (23, T), (X, T), (X, 33), 1.0)
path('GND', F, .5, (25.88, 36.78), (25.88, 37.19), (25.88, 38.79), (25.88, 39.2)); [path('GND', F, .5, (25.88, y), (25.09, y)) for y in (37.19, 39.2)]
path('GND', F, .4, (24.4, 34.58), (24.4, 32.38, .8), (25.64, 32.38), (25.88, 32.38)); path('GND', F, .4, (25.64, 32.38), (25.64, 33.35))
[bend('+5V', F, .5, (X, 38.84 + k), (X, 38.84), (29.82, 38.84), .6) for k in (-1, 1)]; [bend('GND', F, .5, (25.88, 37.19 + k), (25.88, 37.19), (25.09, 37.19), .4) for k in (-1, 1)]
bend('GND', F, .4, (25.3, 32.38), (25.64, 32.38), (25.64, 33.35), .4); bend('GND', F, .4, (25.88, 32.38), (25.64, 32.38), (25.64, 33.35), .24)
for r in 'FB103 FB104 C105 C106 C107 C108 C140 D103 D104'.split():
    for p in b.FindFootprintByReference(r).Pads():
        if p.GetNetname(): area[p.GetNetname()].append(P(p.GetPosition()))
area['+5V'] += [(29.82, 38.84), (22.8, T), (X, T)]; area['+3V3'] += [(x, Y) for x in EX]; area['GND'] += [(25.09, 37.19), (25.09, 39.2), (25.64, 33.35), (29.82, 34.23), (30.48, 33.35)]
b.Save(sys.argv[2]); json.dump(dict(area=area), open(sys.argv[3], 'w')); print('done')
