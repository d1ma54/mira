#!/usr/bin/env python3
"""core_2912.py IN OUT : vias under the FPGA go into the ball centres (29.12.2026, asked by the project manager): six of +1V1, N10, C5, E5, H3, M7, N8, T7.
The seventh +1V1 via between L8 and M8 goes away, its In6 line starts at L10. N9 (configuration clock) cannot: the PLL supply runs under it on B, so its via stands
in the middle between four balls. C221, C222, C223 move 0.1 mm to the left."""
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

def cut(net, x0, y0, x1, y1, *lays):
    """tracks (not vias) of the net with both ends in the box"""
    for l in lays: clear(net, l, x0, y0, x1, y1)
def fvia(net, q): via(net, q, .4)
def micro(net, q):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(q)); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(b.GetLayerID('In6.Cu'), pcbnew.B_Cu); v.SetDrill(100000); v.SetWidth(250000); v.SetNet(netof(net)); b.Add(v); mark(net, q)
name = lambda s: next(short(str(k)) for k in b.GetNetInfo().NetsByName() if s in str(k))
PLL, CCLK, D2, HOLD, D1 = 'Net-(C210-Pad1)', *[next(short(p.GetNetname()) for p in b.FindFootprintByReference('U201').Pads() if p.GetNumber() == k) for k in ('N9', 'M7', 'N8', 'T7')]
# ---- +1V1
novia('+1V1', (86.85, 35.45), (88.06, 39.0), (86.475, 38.985), (87.225, 35.815), (86.475, 35.815), (88.79, 39.0), (85.625, 35.785), (88.4, 31.35))
[fvia('+1V1', q) for q in ((88.825, 39.0), (88.025, 39.0), (86.425, 39.0), (87.225, 35.8), (86.425, 35.8), (85.625, 35.8))]
cut('+1V1', 86.8, 35.4, 87.3, 35.9, 'F.Cu'); cut('+1V1', 86.4, 35.7, 88.1, 39.1, 'In6.Cu')
track('+1V1', 'In6.Cu', [(86.425, 35.8), (86.825, 36.2), (86.825, 38.6), (86.425, 39.0)], .1, [.5, .5]); track('+1V1', 'In6.Cu', [(88.025, 39.0), (87.84, 39.0), (87.44, 38.6), (86.825, 38.6), (86.425, 39.0)], .1, [.3, .3, .5])
cut('+1V1', 84.7, 32.3, 87.3, 35.5, 'In6.Cu'); notrack('+1V1', 'In6.Cu', ((82.9, 34.2), (84.776, 34.2)))
X = 85.225; track('+1V1', 'In6.Cu', [(87.2, 32.35), (86.65, 32.35), (86.1, 32.9), (86.1, 33.15), (X, 34.025), (X, 35.4), (85.625, 35.8)], .1, [.3, .3, .3, .3, .5])
track('+1V1', 'In6.Cu', [(82.9, 34.2), (84.8, 34.2), (X, 34.625), (X, 35.2)], .1, [.3, .5]); track('+1V1', 'In6.Cu', [(X - .17071, 34.45429), (X, 34.625), (X, 34.38358)], .1, [.1])
cut('+1V1', 87.1, 31.3, 88.5, 32.4, 'B.Cu'); notrack('+1V1', 'In6.Cu', ((89.643, 31.35), (88.4, 31.35))); micro('+1V1', (87.2, 31.69))
track('+1V1', 'B.Cu', [(87.2, 32.35), (87.2, 31.69)], .1); track('+1V1', 'In6.Cu', [(87.2, 31.69), (87.54, 31.35), (89.643, 31.35)], .1, [.3])
# ---- N10 GND and the PLL supply beside it
novia('GND', (85.725, 34.308)); fvia('GND', (85.625, 34.2)); notrack('GND', 'F.Cu', ((85.625, 34.2), (85.725, 34.3))); notrack('GND', 'B.Cu', ((85.625, 35.08), (85.725, 34.308))); notrack('GND', 'In1.Cu', ((85.371, 33.946), (85.725, 34.3)))
track('GND', 'B.Cu', [(85.625, 34.2), (85.625, 35.08)], .2); track('GND', 'In1.Cu', [(85.371, 33.946), (85.625, 34.2)], .1)
notrack(PLL, 'B.Cu', ((85.425, 33.85), (85.425, 30.05)), ((85.875, 33.85), (86.191, 34.166)), ((85.425, 33.85), (85.163, 34.112)), ((85.425, 33.85), (85.875, 33.85)), ((84.951, 34.2), (84.024, 34.2)), ((86.191, 34.166), (86.325, 34.49)), ((85.308, 33.967), (85.425, 33.684)), ((85.425, 33.58), (85.695, 33.85)), ((85.163, 34.112), (84.951, 34.2)), ((85.591, 33.85), (85.308, 33.967)))
Y = 33.75; track(PLL, 'B.Cu', [(85.425, 30.05), (85.425, Y), (85.88, Y), (86.325, Y + .445), (86.325, 34.49)], .16, [.27, .3, .3])
track(PLL, 'B.Cu', [(84.024, 34.2), (84.975, 34.2), (85.425, Y)], .1, [.3]); [track(PLL, 'B.Cu', [(85.425 - .1171, Y + .1171), (85.425, Y), q], .1, [.4]) for q in ((85.425, Y - .16569), (85.425 + .16569, Y))]
# ---- N9, M7, N8, T7
novia(CCLK, (86.675, 33.95)); notrack(CCLK, 'F.Cu', ((86.675, 33.95), (86.425, 34.2))); notrack(CCLK, 'In6.Cu', ((87.137, 33.488), (86.675, 33.95))); fvia(CCLK, (86.825, 33.8)); track(CCLK, 'F.Cu', [(86.425, 34.2), (86.825, 33.8)], .1); track(CCLK, 'In6.Cu', [(86.825, 33.8), (87.137, 33.488)], .1)
novia(D2, (87.925, 35.1)); notrack(D2, 'F.Cu', ((87.925, 35.1), (88.025, 35.0))); notrack(D2, 'In6.Cu', ((88.737, 34.288), (87.925, 35.1))); fvia(D2, (88.025, 35.0)); track(D2, 'In6.Cu', [(88.737, 34.288), (88.025, 35.0)], .1)
novia(HOLD, (87.475, 34.2), (88.475, 35.0)); notrack(HOLD, 'F.Cu', ((87.475, 34.2), (87.225, 34.2))); cut(HOLD, 87.4, 34.1, 88.5, 35.1, 'B.Cu'); notrack(HOLD, 'In6.Cu', ((90.525, 35.0), (88.475, 35.0))); fvia(HOLD, (87.225, 34.2)); micro(HOLD, (88.505, 35.0))
track(HOLD, 'B.Cu', [(87.225, 34.2), (87.82, 34.2), (88.505, 34.9), (88.505, 35.0)], .1, [.3]); track(HOLD, 'In6.Cu', [(88.505, 35.0), (90.525, 35.0)], .1)
novia(D1, (88.275, 32.05)); notrack(D1, 'F.Cu', ((88.275, 32.05), (88.025, 31.8))); notrack(D1, 'In6.Cu', ((91.225, 34.7), (88.663, 32.138)), ((88.451, 32.05), (88.275, 32.05)), ((88.663, 32.138), (88.451, 32.05))); fvia(D1, (88.025, 31.8)); track(D1, 'In6.Cu', [(88.025, 31.8), (88.325, 31.8), (91.225, 34.7)], .1, [.3])
novia('PB_SDOA', (91.275, 38.2)); notrack('PB_SDOA', 'F.Cu', ((91.275, 38.2), (91.225, 38.2))); notrack('PB_SDOA', 'B.Cu', ((91.351, 38.2), (91.275, 38.2))); fvia('PB_SDOA', (91.225, 38.2)); track('PB_SDOA', 'B.Cu', [(91.351, 38.2), (91.225, 38.2)], .1)
# ---- C5, E5
novia('SRR_RCK', (89.875, 42.2), (89.875, 43.75)); novia('SRR_CLR_N', (89.475, 40.6)); notrack('SRR_RCK', 'F.Cu', ((89.625, 42.2), (89.875, 42.2))); notrack('SRR_CLR_N', 'F.Cu', ((89.625, 40.6), (89.475, 40.6)))
notrack('SRR_RCK', 'In6.Cu', ((89.875, 42.2), (89.875, 43.75))); notrack('SRR_RCK', 'B.Cu', ((89.875, 43.75), (90.687, 44.562)), ((89.875, 43.75), (89.275, 44.35)))
fvia('SRR_RCK', (89.625, 42.2)); fvia('SRR_CLR_N', (89.625, 40.6)); micro('SRR_RCK', (89.625, 44.0)); track('SRR_RCK', 'In6.Cu', [(89.625, 42.2), (89.625, 44.0)], .1)
track('SRR_RCK', 'B.Cu', [(89.625, 44.0), (90.125, 44.0), (90.687, 44.562)], .1, [.3]); track('SRR_RCK', 'B.Cu', [(89.625, 44.0), (89.275, 44.35)], .1)
cut('SRR_CLR_N', 89.4, 40.5, 89.9, 44.45, 'In6.Cu'); notrack('SRR_CLR_N', 'In6.Cu', ((89.475, 40.6), (93.551, 40.6)), ((89.825, 46.25), (89.825, 44.4))); track('SRR_CLR_N', 'In6.Cu', [(89.625, 40.6), (93.551, 40.6)], .1)
track('SRR_CLR_N', 'In6.Cu', [(89.625, 40.6), (90.025, 41.0), (90.025, 44.3), (89.825, 44.5), (89.825, 46.25)], .1, [.3, .3, .3])
# the row C221, C222, C223 moves 0.1 mm with its copper: C223.1 stood on the hole of C5; SLOT_ID1 goes round C221
E = -.1
for t in b.GetTracks():
    if t.Type() == VT or L(t.GetLayer()) != 'B.Cu' or short(t.GetNetname()) not in ('+3V3', 'GND'): continue
    a, c = P(t.GetStart()), P(t.GetEnd()); inside = lambda q: 85.9 < q[0] < 89.1 and 41.1 < q[1] < 43.4; mv = lambda q: (q[0] + E, q[1])
    if inside(a) and inside(c) and t.Type() == ARC: m = P(t.GetMid()); t.SetStart(V(mv(a))); t.SetMid(V(mv(m))); t.SetEnd(V(mv(c)))
    elif inside(a) or inside(c):
        if inside(a): t.SetStart(V(mv(a)))
        if inside(c): t.SetEnd(V(mv(c)))
    else: continue
    mark(t.GetNetname(), P(t.GetStart()), P(t.GetEnd()))
notrack('+3V3', 'B.Cu', ((88.03, 39.8), (88.03, 40.222)), ((88.03, 40.222), (88.143, 40.538)), ((88.143, 40.538), (88.162, 40.562)), ((88.162, 40.562), (88.275, 40.878)), ((88.175, 41.67), (88.275, 40.878)))
track('+3V3', 'B.Cu', [(88.025, 39.8), (88.025, 40.475), (88.175, 40.625), (88.175, 41.67)], .2, [.3, .3])
[shift(q, E, 0) for q in ('C221', 'C222', 'C223')]
novia('I2C_SCL', (85.35, 43.0)); notrack('I2C_SCL', 'B.Cu', ((83.846, 41.496), (85.35, 43.0))); cut('I2C_SCL', 85.3, 42.9, 86.3, 44.5, 'In6.Cu'); micro('I2C_SCL', (85.25, 42.9))
track('I2C_SCL', 'B.Cu', [(83.846, 41.496), (85.25, 42.9)], .1); track('I2C_SCL', 'In6.Cu', [(85.25, 42.9), (85.25, 43.42), (86.25, 44.42)], .1, [.3])
cut('SLOT_ID1', 82.0, 40.9, 85.7, 46.3, 'B.Cu'); track('SLOT_ID1', 'B.Cu', [(82.025, 41.0), (82.65, 41.0), (85.65, 44.0), (85.65, 46.25)], .1, [.3, .3])
gone = 0
for z in list(b.Zones()):
    if z.IsTeardropArea():
        c = P(z.GetBoundingBox().GetCenter())
        if any(math.dist(c, q) < .9 for q in RECT.get(short(z.GetNetname()), ())): b.Remove(z); KEEP.append(z); gone += 1
b.Save(sys.argv[2]); print('teardrops off', gone, 'vias', sum(t.Type() == VT for t in b.GetTracks()))
open(sys.argv[2] + '.args', 'w').write(' '.join('--in "%s" "%s"' % (';'.join('%.2f,%.2f,%.2f,%.2f' % (x - .95, y - .95, x + .95, y + .95) for x, y in qs), n) for n, qs in RECT.items()))
