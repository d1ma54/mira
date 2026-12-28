#!/usr/bin/env python3
"""through_caps_2812.py IN OUT LOG.json : +18 V, -18 V and +-15 V run THROUGH the pads of their capacitors (28.12.2026, asked by the project manager).
Before, the capacitors stood on a branch: 24-26 mm of track from the regulator input. Now the ferrite is at the bottom of the column, where the supply arrives, one track goes
up through C101, C102, C150, D101, C151 into the input of U106 (turned by 180 degrees), and the same on the back for U107. The outputs run the same way."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); KEEP = []; P = lambda v: (v.x / 1e6, v.y / 1e6); V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); area = collections.defaultdict(list)
K1, K2, A1, A2, S1, S2, F1, F2 = 'Net-(D101-K)', 'Net-(D102-A)', 'Net-(U106-ADJ)', 'Net-(U107-ADJ)', 'Net-(C155-Pad1)', 'Net-(C165-Pad1)', 'Net-(FB101-Pad1)', 'Net-(FB102-Pad1)'
F, BK = 'F.Cu', 'B.Cu'
def place(ref, a, b_=None):          # pad 1 at a, turned so that pad 2 looks towards b_
    f = b.FindFootprintByReference(ref); best = None
    for k in (0, 90, 180, 270):
        f.SetOrientationDegrees(k); q = {p.GetNumber(): P(p.GetPosition()) for p in reversed(list(f.Pads())) if p.GetNumber()}; d = (q['2'][0] - q['1'][0], q['2'][1] - q['1'][1]); s = d[0] * b_[0] + d[1] * b_[1]
        if best is None or s > best[0]: best = (s, k)
    f.SetOrientationDegrees(best[1]); q = next(P(p.GetPosition()) for p in f.Pads() if p.GetNumber() == '1'); o = P(f.GetPosition()); f.SetPosition(V((o[0] + a[0] - q[0], o[1] + a[1] - q[1])))
# ---- C161: 0402 50 V like C151 and C164 instead of 0201 25 V
o = b.FindFootprintByReference('C161'); n = b.FindFootprintByReference('C164').Duplicate(False).Cast(); n.SetReference('C161'); n.SetPath(o.GetPath()); nets = {p.GetNumber(): p.GetNet() for p in o.Pads() if p.GetNumber()}
for p in n.Pads(): p.SetNet(nets[p.GetNumber()])
b.Remove(o); KEEP.append(o); b.Add(n)
# ---- old copper away
def box(t): return P(t.GetPosition()) if t.GetClass() == 'PCB_VIA' else tuple((x + y) / 2 for x, y in zip(P(t.GetStart()), P(t.GetEnd())))
for t in list(b.GetTracks()):
    n = t.GetNetname(); s = n.split('/')[-1]; x, y = box(t); v = t.GetClass() == 'PCB_VIA'; l = '' if v else b.GetLayerName(t.GetLayer()); go = False
    if n in (K1, K2, A1, A2, S1, S2): go = True
    elif s == '+15V': go = x > 137 and y < 47.5 and not (v and x > 152 and y > 44.5) and (v or l in (F, 'In1.Cu'))
    elif s == '-15V': go = x > 137 and y < 47.2 and (l == BK or l == 'In6.Cu' and (x < 143.5 or y < 46) or v and (y < 46))
    elif s == 'GND' and 138.7 < x < 139 and 47.3 < y < 48.01 and l == F: go = True          # stub of C154 at its old place
    elif s == 'GND': go = x > 138 and y < 44.5 and (v and math.dist((x, y), (142.1, 42.14)) > .05 or l in (F, BK) and t.GetWidth() >= 290000)
    elif n == F1: go = l == F and y < 44.8
    elif n == F2: go = y < 60 and (v and y < 32 or l in (BK, 'In4.Cu') and x > 136 and y < 54)
    if go: b.Remove(t); KEEP.append(t)
near = {'+15V', '-15V', 'GND', K1, K2, A1, A2, S1, S2, F1, F2}
for z in list(b.Zones()):
    c = P(z.GetBoundingBox().GetCenter())
    if z.IsTeardropArea() and z.GetNetname() in near and c[0] > 136 and c[1] < (44.9 if z.GetNetname() == 'GND' else 47.6): b.Remove(z); KEEP.append(z)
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
def jog(n, l, w, x0, y0, x1, y1, r=1.0):          # vertical track that steps aside by two equal arcs in the middle
    d = abs(x1 - x0); t = math.acos(1 - d / 2 / r); h = 2 * r * math.sin(t); s = 1 if x1 > x0 else -1; dn = 1 if y1 > y0 else -1; ya = (y0 + y1 - dn * h) / 2; at = lambda k, c, g: (x0 + s * r * (1 - math.cos(g)), ya + dn * r * math.sin(g)) if k == 0 else (x1 - s * r * (1 - math.cos(g)), ya + dn * (h - r * math.sin(g)))
    track(n, l, w, (x0, y0), (x0, ya)); track(n, l, w, (x1, ya + dn * h), (x1, y1))
    for k in (0, 1):
        a = pcbnew.PCB_ARC(b); a.SetStart(V(at(k, 0, 0))); a.SetMid(V(at(k, 0, t / 2))); a.SetEnd(V(at(k, 0, t))); a.SetWidth(round(w * 1e6)); a.SetLayer(b.GetLayerID(l)); a.SetNet(b.FindNet(n)); b.Add(a)
def pour(n, l, x0, y0, x1, y1):          # copper under a regulator that takes the heat of the tab
    z = next(z for z in b.Zones() if z.GetNetname() == '+3V3' and z.IsOnLayer(pcbnew.F_Cu) and not z.IsTeardropArea()).Duplicate(False).Cast(); z.SetLayer(b.GetLayerID(l)); z.SetNet(b.FindNet(n)); o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); [o.Append(V(q)) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]; z.SetAssignedPriority(33); b.Add(z)
def via(n, x, y, d=.5, h=.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V((x, y))); v.SetWidth(round(d * 1e6)); v.SetDrill(round(h * 1e6)); v.SetNet(b.FindNet(n)); b.Add(v)
X, G, R, U, D, LF, UP = 138.23, 141.18, 31.33, (0, -1), (0, 1), (-1, 0), (1, 0)
rows = dict(c1=40.33, c2=37.92, c3=35.51, d=33.10); PIN = 37.63
# ---- both sides: ferrite, three capacitors, diode, 100n, regulator input
for l, fb, c, d, n, src in ((F, 'FB101', ('C101', 'C102', 'C150', 'C151'), 'D101', K1, F1), (BK, 'FB102', ('C103', 'C104', 'C160', 'C161'), 'D102', K2, F2)):
    place(fb, (X, 43.885), U)
    for r, k in zip(c, ('c1', 'c2', 'c3')): place(r, (X, rows[k]), UP)
    place(d, (X, rows['d']) if l == F else (141.53, rows['d']), UP if l == F else LF); place(c[3], (141.95, R), U)
    path(n, l, .5, (X, 42.315), (X, 40.33), (X, 37.92), (X, 35.51), (X, 33.10), (X, R, 1.0), (141.95, R), (143.79 if l == F else 146.09, R))
    path('GND', l, .5, (G, rows['c1']), (G, rows['c2']), (G, rows['c3'])); [track('GND', l, .5, (G, rows[k]), (142.1, rows[k])) for k in ('c2', 'c3')]
    jog('GND', l, .5, 141.53, rows['d'], G, rows['c3']); path('GND', l, .3, (141.95, 30.31), (141.95, 29.5))
[via('GND', 142.1, rows[k]) for k in ('c2', 'c3')]; via('GND', 141.95, 29.5)
path(F1, F, .3, (137.1, 44.7), (X, 44.7, .55), (X, 43.885)); path(F2, BK, .3, (140.55, 43.885), (X, 43.885)); via(F2, 140.55, 43.885); track(F2, 'In4.Cu', .3, (140.55, 43.885), (140.55, 54.25))
# ---- +15 V, front
u = b.FindFootprintByReference('U106'); u.SetOrientationDegrees(u.GetOrientationDegrees() + 180); q = next(P(p.GetPosition()) for p in u.Pads() if p.GetNumber() == '1'); o = P(u.GetPosition()); u.SetPosition(V((o[0] + 148.4 - q[0], o[1] + R - q[1])))
place('C154', (150.25, PIN), U); place('C153', (151.9, 40.15), LF); place('D105', (151.9, 42.6), LF); place('R122', (145.55, 39.8), D); place('C155', (145.55, 43.4), LF)
path('+15V', F, .5, (146.09, PIN), (150.25, PIN), (151.9, PIN, 1.0), (151.9, 40.15), (151.9, 42.6), (151.9, 43.35)); track('+15V', F, .5, (146.09, R), (146.09, PIN)); t = math.radians(60); r = .36 / (1 - math.cos(t)); y0 = 43.35
for (cx, cy, a0, a1) in ((151.9 + r, y0, 180, 120), (152.62 - r, y0 + 2 * r * math.sin(t), -60, 0)):
    a = pcbnew.PCB_ARC(b); pt = lambda g: (cx + r * math.cos(math.radians(g)), cy + r * math.sin(math.radians(g))); a.SetStart(V(pt(a0))); a.SetMid(V(pt((a0 + a1) / 2))); a.SetEnd(V(pt(a1))); a.SetWidth(500000); a.SetLayer(pcbnew.F_Cu); a.SetNet(b.FindNet('+15V')); b.Add(a)
path('+15V', F, .5, (152.62, y0 + 2 * r * math.sin(t)), (152.62, 44.7), (152.62, 46.0)); path('+15V', F, .3, (146.09, PIN), (145.55, PIN), (145.55, 39.8)); track(S1, F, .3, (145.55, 41.45), (145.55, 43.4))
path('GND', F, .4, (150.25, 36.61), (150.25, 35.8, .4), (151.6, 35.8)); via('GND', 151.6, 35.8); path('GND', F, .4, (148.95, 40.15), (149.95, 40.15, .25), (149.95, 39.6)); via('GND', 149.95, 39.6); jog('GND', F, .4, 148.6, 42.6, 148.95, 40.15)
path('GND', F, .5, (G, rows['c1']), (G, 42.14, .5), (142.1, 42.14)); path('GND', F, .4, (142.1, 42.14), (142.6, 42.14, .4), (142.6, 43.4))
place('R120', (146.09, 29.0), UP); place('R121', (149.9, 29.0), UP); place('C152', (150.21, R), UP)
track('+15V', F, .3, (146.09, R), (146.09, 29.0)); track(A1, F, .21, (147.74, 29.0), (149.9, 29.0)); track(A1, F, .21, (148.4, R), (148.4, 29.0)); track(A1, F, .21, (148.4, R), (150.21, R)); [bend(A1, F, .21, (148.4, R), (148.4, 29.0), e, .5) for e in ((147.74, 29.0), (149.9, 29.0))]
path('GND', F, .4, (151.73, 29.0), (151.73, 30.35), (151.73, R, .4), (151.23, R)); via('GND', 151.73, 30.35)
# ---- -15 V, back
u = b.FindFootprintByReference('U107'); o = P(u.GetPosition()); q = next(P(p.GetPosition()) for p in u.Pads() if p.GetNumber() == '1'); u.SetPosition(V((o[0] + 148.4 - q[0], o[1] + PIN - q[1])))
track(K2, BK, .5, (146.09, R), (146.09, PIN)); Y = 44.2
place('R130', (143.79, 39.65), UP); place('C164', (143.79, 40.85), LF); place('C163', (145.5, Y), U); place('D106', (147.9, Y - 3.3), D); place('R132', (149.84, Y), U); place('C165', (151.77, 42.55), U); place('R131', (150.85, PIN), U); place('C162', (152.3, PIN), U)
path('-15V', BK, .5, (143.79, PIN), (143.79, 39.65), (143.79, 40.85), (143.79, Y, 1.0), (145.5, Y), (147.9, Y), (149.84, Y), (150.65, Y)); via('-15V', 150.65, Y); track('-15V', 'In6.Cu', .3, (150.65, Y), (150.65, 46.8))
path(A2, BK, .21, (148.4, PIN), (148.4, 39.65, .8), (145.44, 39.65)); path(A2, BK, .21, (148.4, PIN), (150.85, PIN), (152.3, PIN)); track(S2, BK, .3, (149.84, 42.55), (151.77, 42.55))
path('GND', BK, .5, (G, rows['c1']), (G, 42.14, .5), (142.1, 42.14)); path('GND', BK, .3, (142.77, 40.85), (142.77, 39.12, .4), (G, 39.12)); track('GND', BK, .4, (145.5, 41.25), (147.9, 41.25)); track('GND', BK, .4, (147.9, 40.9), (147.9, 41.95)); via('GND', 147.9, 41.95)
[bend('GND', BK, .3, (143.0, 39.12), (G, 39.12), (G, 39.12 + k), .35) for k in (-1, 1)]; [bend('GND', BK, .4, (145.5, 41.25), (147.9, 41.25), (147.9, 41.25 + k), .33) for k in (-1, 1)]
path('GND', BK, .4, (151.77, 39.6), (149.95, 39.6)); path('GND', BK, .4, (150.85, 35.8), (151.6, 35.8), (152.3, 35.8, .4), (152.3, 36.61))
pour('+15V', F, 142.9, 32.7, 149.6, 39.0); pour(K2, BK, 142.9, 29.9, 149.6, 36.3)
for r in 'FB101 FB102 C101 C102 C103 C104 C150 C160 C151 C161 D101 D102 U106 U107 C152 C153 C154 C155 D105 R120 R121 R122 C162 C163 C164 C165 D106 R130 R131 R132'.split():
    for p in b.FindFootprintByReference(r).Pads():
        if p.GetNetname(): area[p.GetNetname()].append(P(p.GetPosition()))
for n, q in (('GND', (142.1, 42.14)), ('GND', (142.1, 37.92)), ('GND', (142.1, 35.51)), ('GND', (141.95, 29.5)), ('GND', (151.6, 35.8)), ('GND', (149.95, 39.6)), ('GND', (151.73, 30.35)), ('GND', (147.9, 41.95)), (F2, (140.55, 43.885)), (F1, (137.1, 44.7)), ('-15V', (150.65, Y)), ('+15V', (152.62, 44.7))): area[n].append(q)
b.Save(sys.argv[2]); json.dump(dict(area=area), open(sys.argv[3], 'w')); print('parts placed', 30)
