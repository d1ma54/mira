#!/usr/bin/env python3
"""vias_2912.py IN OUT : the hand part of the via clean-up (29.12.2026, asked by the project manager); run before via_to_centre_2912.py.
1) the ground via of U101 leaves the +5 V strip of FB103 and goes into the middle of its pin; +5 V, GND and C120, C124, C140 get their vias in the pad centres
2) groups of parallel vias on the supplies become 1..4 (0.3 mm hole carries about 1 A, the largest supply takes 0.72 A)"""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; L = b.GetLayerName; VT, ARC = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; KEEP = []; RECT = {}
V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); P = lambda v: (v.x / 1e6, v.y / 1e6); near = lambda a, c, e=.012: math.dist(a, c) < e; short = lambda n: n.split('/')[-1]
def mark(net, *qs): RECT.setdefault(short(net), []).extend(qs)
def off(o): mark(o.GetNetname(), P(o.GetStart()), P(o.GetEnd())); b.Remove(o); KEEP.append(o)
def novia(net, *qs):
    for q in qs:
        h = [t for t in b.GetTracks() if t.Type() == VT and short(t.GetNetname()) == net and near(P(t.GetPosition()), q)]; assert len(h) == 1, (net, q, len(h)); off(h[0])
def notrack(net, lay, *ps):
    """tracks and arcs by their two ends"""
    for a, c in ps:
        h = [t for t in b.GetTracks() if t.Type() != VT and short(t.GetNetname()) == net and L(t.GetLayer()) == lay and (near(P(t.GetStart()), a) and near(P(t.GetEnd()), c) or near(P(t.GetStart()), c) and near(P(t.GetEnd()), a))]; assert len(h) == 1, (net, lay, a, c, len(h)); off(h[0])
def clear(net, lay, x0, y0, x1, y1):
    n = 0; I = lambda q: x0 <= q[0] <= x1 and y0 <= q[1] <= y1
    for t in list(b.GetTracks()):
        if t.Type() != VT and short(t.GetNetname()) == net and L(t.GetLayer()) == lay and I(P(t.GetStart())) and I(P(t.GetEnd())): off(t); n += 1
    assert n, (net, lay)
def netof(n): return next(x for k, x in b.GetNetInfo().NetsByName().items() if short(str(k)) == n)
def via(net, q, w=.5):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(q)); v.SetDrill(300000); v.SetWidth(round(w * 1e6)); v.SetNet(netof(net)); b.Add(v); mark(net, q)
def track(net, lay, pts, w, R=()):
    """straight pieces, corner i rounded with radius R[i]"""
    R = list(R) + [0] * len(pts); out = []; last = pts[0]
    def add(o): o.SetWidth(round(w * 1e6)); o.SetLayer(b.GetLayerID(lay)); o.SetNet(netof(net)); b.Add(o)
    def line(a, c):
        if math.dist(a, c) > .001: t = pcbnew.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(c)); add(t)
    for i in range(1, len(pts)):
        if i == len(pts) - 1 or not R[i - 1]: line(last, pts[i]); last = pts[i]; continue
        a, c, d = pts[i - 1], pts[i], pts[i + 1]; u = [(a[k] - c[k]) / math.dist(a, c) for k in (0, 1)]; v = [(d[k] - c[k]) / math.dist(d, c) for k in (0, 1)]; th = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); s = R[i - 1] / math.tan(th / 2)
        p, q = [tuple(c[k] + z[k] * s for k in (0, 1)) for z in (u, v)]; h = [u[k] + v[k] for k in (0, 1)]; n = math.hypot(*h); D = R[i - 1] / math.sin(th / 2); m = tuple(c[k] + h[k] / n * (D - R[i - 1]) for k in (0, 1))
        line(last, p); o = pcbnew.PCB_ARC(b); o.SetStart(V(p)); o.SetMid(V(m)); o.SetEnd(V(q)); add(o); last = q
    mark(net, *pts)
def shift(ref, dx, dy):
    f = b.FindFootprintByReference(ref); [mark(p.GetNetname(), P(p.GetPosition())) for p in f.Pads() if p.GetNetname()]; f.Move(V((dx, dy))); [mark(p.GetNetname(), P(p.GetPosition())) for p in f.Pads() if p.GetNetname()]
def area(net, lay, q, pts):
    """the supply area at point q gets a new outline, or goes away with pts = None"""
    z = [z for z in b.Zones() if not z.IsTeardropArea() and short(z.GetNetname()) == net and L(z.GetFirstLayer()) == lay and z.Outline().Contains(V(q))]; assert len(z) == 1, (net, lay, len(z)); z = z[0]
    if pts is None: b.Remove(z); KEEP.append(z); return
    s = pcbnew.SHAPE_POLY_SET(); s.NewOutline(); [s.Append(V(p)) for p in pts]; z.Outline().RemoveAllContours(); z.Outline().Append(s)
box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
# ---- 1) the converters
novia('+5V', (22.625, 30.957), (27.565, 30.957)); novia('GND', (24.795, 40.3), (25.637, 33.355), (24.65, 34.7), (29.59, 34.7))
clear('+5V', 'F.Cu', 22.5, 30.8, 29.9, 40.7); clear('+5V', 'B.Cu', 22.5, 30.8, 22.7, 33.5); clear('+5V', 'B.Cu', 27.5, 30.8, 27.6, 33.5); clear('+5V', 'In6.Cu', 27.4, 27.1, 27.8, 31)
clear('GND', 'F.Cu', 24.3, 32.3, 26.0, 34.7); clear('GND', 'F.Cu', 25.8, 36.7, 26.8, 38.9); clear('GND', 'F.Cu', 29.8, 33.8, 30.5, 34.3); notrack('GND', 'F.Cu', ((30.477, 33.355), (30.477, 33.835))); notrack('GND', 'B.Cu', ((24.795, 39.188), (24.795, 40.3)))
notrack('+3.3VA', 'F.Cu', ((29.815, 36.535), (36.115, 36.535)))
X, Y1, Y2, YD = 27.565, 30.8, 32.0, 34.2                                          # the column of +5 V on the front stands on the line of the back: one via for both
shift('C140', X - 27.7, Y2 - 32.38); shift('D103', X - 27.7, YD - 34.58); [shift(q, X - 27.7, 0) for q in ('C105', 'C106', 'FB103')]; shift('U105', 0, -.2)
G = 25.875 + X - 27.7; D = 24.4 + X - 27.7
via('+5V', (22.625, 33.42)); via('+5V', (X, Y2)); via('GND', (G, Y2)); via('GND', (24.45, 35.05), .4); via('GND', (29.39, 35.05), .4); via('GND', (24.795, 39.188))
track('+5V', 'F.Cu', [(X, Y2), (X, Y1), (22.625, Y1), (22.625, 33.42)], .5, [.8, .9])
for a, c in ((Y2, YD), (YD, 36.78), (36.78, 38.64), (38.64, 40.57)): track('+5V', 'F.Cu', [(X, a), (X, c)], .7)
track('+5V', 'F.Cu', [(X, 38.64), (29.82, 38.64)], .5); [track('+5V', 'F.Cu', [(X, 38.64 + k), (X, 38.64), (X + .75, 38.64)], .5, [.6]) for k in (-.75, .75)]
track('+5V', 'B.Cu', [(X, Y2), (X, 33.42)], .4); a = [t for t in b.GetTracks() if t.Type() == ARC and t.GetNetname() == '+5V' and near(P(t.GetStart()), (27.7, 27.2)) or t.Type() == ARC and t.GetNetname() == '+5V' and near(P(t.GetEnd()), (27.7, 27.2))]; assert len(a) == 1; off(a[0])
track('+5V', 'In6.Cu', [(X, Y2), (X, 25.7), (29.2, 25.7)], .21, [1.5])
track('GND', 'F.Cu', [(D, YD), (D, Y2), (G, Y2)], .4, [.8]); track('GND', 'F.Cu', [(G, 36.78), (G, 38.79)], .5); [track('GND', 'F.Cu', [(G, y), (26.65, y)], .4) for y in (36.78, 38.79)]; novia('GND', (26.785, 36.78), (26.785, 38.79)); [via('GND', (26.65, y), .4) for y in (36.78, 38.79)]
clear('GND', 'B.Cu', 26.3, 35.6, 26.9, 36.9); track('GND', 'B.Cu', [(26.385, 35.65), (26.385, 36.05), (26.65, 36.315), (26.65, 36.78)], .2, [.2, .2])
clear('+1V1', 'In6.Cu', 25.8, 34.9, 26.5, 41.6); track('+1V1', 'In6.Cu', [(26.385, 34.95), (26.385, 35.4), (26.15, 35.635), (26.15, 40.3), (25.95, 40.5), (25.95, 41.5)], .16, [.15, .3, .3, .3])
novia('GND', (30.477, 33.355)); track('GND', 'F.Cu', [(29.39, 34.035), (29.39, 35.05)], .4)      # pin 1 of U105 shares the via of C124
track('+3.3VA', 'F.Cu', [(29.815, 36.335), (36.115, 36.335)], .4)
novia('GND', (33.75, 35.8)); notrack('GND', 'B.Cu', ((33.75, 37.21), (33.75, 35.8))); via('GND', (33.75, 35.65)); track('GND', 'B.Cu', [(33.75, 37.21), (33.75, 35.65)], .5)
# +3.3VA on In1 makes room for the ground of C120
clear('+3.3VA', 'In1.Cu', 20.7, 27.2, 25.5, 44.3); novia('+3.3VA', (20.8, 44.25)); X = 23.65
track('+3.3VA', 'In1.Cu', [(25.4, 27.3), (X, 27.3), (X, 44.25), (22.1, 44.25)], .7, [1.5, 1.5]); track('+3.3VA', 'In1.Cu', [(22.1, 44.25), (21.45, 44.25)], .7)
novia('Net-(FB103-Pad1)', (21.45, 38.55), (22.05, 38.55)); area('Net-(FB103-Pad1)', 'F.Cu', (24, 40.5), [(21.1, 38.85), (22.4, 38.85), (22.4, 40.1), (26.55, 40.1), (26.55, 41.04), (21.1, 41.04)])
# ---- 2) groups
novia('+15V', (152.625, 45.35)); novia('-15V', (151.575, 48.3), (151.575, 49.0)); notrack('-15V', 'In6.Cu', ((151.575, 46.9), (151.575, 49.0))); track('-15V', 'In6.Cu', [(151.575, 46.9), (151.575, 47.6)], .4)
novia('+1V1', (25.95, 42.15), (87.45, 26.35), (89.05, 26.35), (90.65, 26.35)); notrack('+1V1', 'B.Cu', ((25.95, 42.15), (26.845, 42.15)))
novia('+3.3VA', (33.6, 27.3)); notrack('+3.3VA', 'F.Cu', ((34.25, 27.3), (33.6, 27.3)))
novia('+3V3', (128.3, 28.05), (52.625, 35.8), (52.425, 37.1), (131.325, 39.35)); notrack('+3V3', 'F.Cu', ((128.95, 28.05), (128.3, 28.05)))
notrack('+3V3', 'F.Cu', ((56.175, 38.95), (54.471, 37.246)), ((54.471, 37.246), (54.118, 37.1)), ((54.118, 37.1), (52.425, 37.1)), ((56.175, 37.95), (54.982, 37.95)), ((54.982, 37.95), (54.629, 37.804)), ((54.629, 37.804), (52.625, 35.8)))
for y in (37.95, 38.45): track('+3V3', 'F.Cu', [(56.175, y), (56.175, y + .5)], .1)                                   # pins 3..7 of U301 are fixed settings: one line, one via
notrack('+3V3', 'In1.Cu', ((129.525, 39.35), (131.325, 39.35)))
novia('GND', (128.325, 30.15))                                                                                              # nothing was joined to it
novia('Net-(FB103-Pad1)', (142.95, 52.55), (142.95, 53.45), (145.65, 52.55), (145.65, 53.45), *[(136.55, y) for y in (83.75, 84.45)], (137.1, 85.2), (137.65, 85.2), (138.2, 85.2)); [via('Net-(FB103-Pad1)', (x, 85.2)) for x in (137.4, 138.25)]
novia('Net-(FB104-Pad1)', (140.0, 85.05), (140.57, 85.05), (141.13, 85.05), (141.7, 85.13), *[(x, y) for x in (140.6, 141.2) for y in (27.6, 28.5)]); [via('Net-(FB104-Pad1)', q) for q in ((139.95, 85.05), (140.8, 85.05), (141.65, 85.05), (139.637, 28.05), (140.6, 28.05))]
for l in ('F.Cu', 'B.Cu'): area('Net-(FB103-Pad1)', l, (137, 85.5), box(136.25, 84.9, 138.55, 85.85))
area('Net-(FB104-Pad1)', 'F.Cu', (141, 28), box(139.2, 27.575, 140.9, 28.525))
for ref, n1, a1, a2 in (('FB401', 'Net-(D410-K2)', [(61.2, 27.438), (62.2, 27.837), (61.5, 28.137)], [(60.7, 25.1), (61.5, 25.1), (62.3, 25.1)]), ('FB402', 'Net-(C468-Pad1)', [(67.5, 27.738), (68.2, 28.038), (68.9, 27.738)], [(67.4, 25.1), (68.2, 25.1), (69.0, 25.1)]),
                        ('FB501', 'Net-(D510-K2)', [(110.8, 28.438), (111.5, 28.137), (112.2, 28.438)], [(110.8, 25.7), (111.5, 25.4), (112.2, 25.7)]), ('FB502', 'Net-(C568-Pad1)', [(104.7, 28.438), (105.4, 28.137), (106.1, 28.438)], [(104.6, 25.1), (105.4, 25.1), (106.2, 25.1)])):
    shift(ref, 0, .683)                                                                                                    # clear of +5 V on In6 and of PB_SDOB on the front
    for pad, net, old in (('1', n1, a1), ('2', '+1V8', a2)):                                                               # one via in the middle of the pad; the copper patch round the pad is not needed any more
        q = next(P(p.GetPosition()) for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == pad); novia(net, *old); area(net, 'B.Cu', (q[0], old[0][1]), None); via(net, q)
for net, q in (('Net-(D410-K2)', (62, 30)), ('Net-(C468-Pad1)', (68.2, 30)), ('Net-(D510-K2)', (111.5, 30)), ('Net-(C568-Pad1)', (105.4, 30))):          # the border of the areas on In3 follows the ferrites
    z = [z for z in b.Zones() if not z.IsTeardropArea() and z.GetNetname() == net and L(z.GetFirstLayer()) == 'In3.Cu']; assert len(z) == 1; c = z[0].Outline().COutline(0); p = [P(c.CPoint(k)) for k in range(c.PointCount())]; area(net, 'In3.Cu', q, [(x, 27.2 if abs(y - 26.7) < .01 else y) for x, y in p])
z = [z for z in b.Zones() if not z.IsTeardropArea() and z.GetNetname() == '+1V8' and L(z.GetFirstLayer()) == 'In3.Cu']; assert len(z) == 1; c = z[0].Outline().COutline(0); p = [P(c.CPoint(k)) for k in range(c.PointCount())]; area('+1V8', 'In3.Cu', (60, 25), [(x, 26.9 if abs(y - 26.4) < .01 and x > 50 or near((x, y), (39.2, 26.4)) else y) for x, y in p])
gone = 0
for z in list(b.Zones()):
    if z.IsTeardropArea():
        c = P(z.GetBoundingBox().GetCenter())
        if any(math.dist(c, q) < .9 for q in RECT.get(short(z.GetNetname()), ())) or z.GetNetname() == '+3.3VA' and 28.5 < c[0] < 38 and 34 < c[1] < 38.5: b.Remove(z); KEEP.append(z); gone += 1
b.Save(sys.argv[2]); print('teardrops off', gone, 'vias', sum(t.Type() == VT for t in b.GetTracks()))
open(sys.argv[2] + '.args', 'w').write(' '.join('--in "%s" "%s"' % (';'.join('%.2f,%.2f,%.2f,%.2f' % (x - .95, y - .95, x + .95, y + .95) for x, y in qs), n) for n, qs in RECT.items()))
