#!/usr/bin/env python3
"""power_planes.py IN OUT : +1V8, the two AVDD rails of the scope ADCs and +1V1 as copper areas instead of 0.1-0.16 mm tracks.
+1V8 : In3 strip along the top edge from L102; the ferrites FB401/402/501/502 move to the free strip on the back.
AVDD, DRVDD: In3 areas under each ADC. +1V1: In4 strip along the top edge from L101, In3 finger to the core balls. New through vias 0.4/0.3 (0.5/0.3 where it fits),
in pads of their own net; every place is checked against all copper before it is used."""
import sys, math, pcbnew
mm, FM = pcbnew.ToMM, pcbnew.FromMM
b = pcbnew.LoadBoard(sys.argv[1]); KEEP = []
def netn(r, n): return next(p.GetNetname() for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n)
AVA, AVB, DVA, DVB = netn('U401', '1'), netn('U501', '1'), netn('U401', '14'), netn('U501', '14')
# --- 1. old thin +1V8 goes, except the short back-side links at the regulator
n = 0
for t in list(b.GetTracks()):
    if t.GetNetname() != '+1V8': continue
    local = t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.B_Cu and max(mm(t.GetStart().x), mm(t.GetEnd().x)) < 35
    if t.Type() == pcbnew.PCB_VIA_T: local = (round(mm(t.GetX()), 2), round(mm(t.GetY()), 2)) == (28.15, 38.85)
    if not local: b.Remove(t); KEEP.append(t); n += 1
print('+1V8: old items removed', n)
for t in list(b.GetTracks()):               # the 0.4 mm +1V1 line to the FPGA: the strip replaces it
    if t.GetNetname() == '+1V1' and t.Type() != pcbnew.PCB_VIA_T and mm(t.GetWidth()) > .39 and not (max(mm(t.GetStart().x), mm(t.GetEnd().x)) < 35.5 and min(mm(t.GetStart().y), mm(t.GetEnd().y)) > 31): b.Remove(t); KEEP.append(t)
# C210 (10 uF of VCCAUX) stood 47 mm from the FPGA at x 135: now beside the VCCAUX line, 2 mm from the ball field
AUX = netn('U201', 'G11')
for t in list(b.GetTracks()):
    x0, x1 = sorted((mm(t.GetStart().x), mm(t.GetEnd().x))); y0 = min(mm(t.GetStart().y), mm(t.GetEnd().y))
    if t.GetNetname() == AUX and (x1 > 98.5): b.Remove(t); KEEP.append(t)
    elif t.GetNetname() == '+1V1' and x1 > 35.4 and y0 < 31 and (t.Type() != pcbnew.PCB_VIA_T or t.GetViaType() == pcbnew.VIATYPE_MICROVIA): b.Remove(t); KEEP.append(t)
f = b.FindFootprintByReference('C210'); f.SetPosition(pcbnew.VECTOR2I(FM(92.0), FM(26.1)))
def line(net, layer, w, *pts):
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(FM(a[0]), FM(a[1]))); t.SetEnd(pcbnew.VECTOR2I(FM(c[0]), FM(c[1]))); t.SetWidth(FM(w)); t.SetLayer(layer); t.SetNet(b.FindNet(net)); b.Add(t)
line(AUX, pcbnew.B_Cu, .16, (92.0, 27.0125), (92.0, 27.95))
for ref, x in (('FB401', 61.5), ('FB402', 68.2), ('FB501', 111.5), ('FB502', 105.4)):   # ferrites: pad 2 (+1V8) north, pad 1 south
    f = b.FindFootprintByReference(ref); old = f.GetPosition()
    f.SetPosition(pcbnew.VECTOR2I(FM(x), FM(26.6)))
    P1, P2 = [next(q for q in f.Pads() if q.GetNumber() == k) for k in '12']
    for _ in range(4):
        if abs(P1.GetX() - P2.GetX()) < 1000 and P2.GetY() < P1.GetY(): break
        f.Rotate(f.GetPosition(), pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T))
    print(ref, 'moved from', (mm(old.x), mm(old.y)), 'pad 2', mm(P2.GetY()), 'pad 1', mm(P1.GetY()))
for z in list(b.Zones()):
    if z.IsTeardropArea() and z.GetNetname() == '+1V8': b.Remove(z); KEEP.append(z)
# --- 2. areas
def area(name, net, layer, pts, prio):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetZoneName(name); o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(FM(x), FM(y))
    z.SetAssignedPriority(prio); z.SetLocalClearance(FM(0.2)); z.SetMinThickness(FM(0.15)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.CORNER_SMOOTHING_FILLET); z.SetCornerRadius(FM(0.5)); b.Add(z)
I3, I4 = pcbnew.In3_Cu, pcbnew.In4_Cu
B_ = pcbnew.B_Cu
area('+1V8 strip', '+1V8', I3, [(27.4, 23.7), (113.6, 23.7), (113.6, 26.4), (91.0, 26.4), (91.0, 25.7), (86.9, 25.7), (86.9, 26.4), (39.2, 26.4), (39.2, 45.0), (27.4, 45.0)], 20)
area('AVDD ADC A', AVA, I3, [(57.7, 26.7), (66.5, 26.7), (66.5, 43.3), (57.7, 43.3)], 21)
area('AVDD ADC B', AVB, I3, [(107.2, 26.7), (116.0, 26.7), (116.0, 43.3), (107.2, 43.3)], 21)
area('DRVDD ADC A', DVA, I3, [(66.8, 26.7), (69.4, 26.7), (69.4, 42.6), (66.8, 42.6)], 22)
area('DRVDD ADC B', DVB, I3, [(104.3, 26.7), (106.9, 26.7), (106.9, 42.6), (104.3, 42.6)], 22)
area('+1V1 strip', '+1V1', I4, [(24.6, 23.7), (90.7, 23.7), (90.7, 27.2), (39.2, 27.2), (39.2, 45.0), (24.6, 45.0)], 20)
area('+1V1 finger', '+1V1', I3, [(87.2, 26.0), (90.7, 26.0), (90.7, 34.6), (88.5, 34.6), (88.5, 36.2), (85.2, 36.2), (85.2, 34.6), (87.2, 34.6)], 23)
area('+1V8 buck', '+1V8', B_, [(31.0, 39.6), (35.4, 39.6), (35.4, 44.9), (31.0, 44.9)], 24)
area('+1V1 buck', '+1V1', B_, [(26.0, 32.0), (35.4, 32.0), (35.4, 44.9), (26.0, 44.9)], 23)
for ref in ('FB401', 'FB402', 'FB501', 'FB502'):       # back-side copper round each ferrite pad, room for several vias
    for q in b.FindFootprintByReference(ref).Pads():
        x, y = mm(q.GetX()), mm(q.GetY()); y0, y1 = (24.6, y + .45) if q.GetNumber() == '2' else (y - .45, 29.3)
        area(ref + ' pad ' + q.GetNumber(), q.GetNetname(), B_, [(x - 1.3, y0), (x + 1.3, y0), (x + 1.3, y1), (x - 1.3, y1)], 25)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# --- 3. vias
class Cu:
    def __init__(s):
        s.t = [(t, mm(t.GetWidth(t.TopLayer()) if t.Type() == pcbnew.PCB_VIA_T else t.GetWidth()) / 2) for t in b.GetTracks()]
        s.p = [p for f in b.GetFootprints() for p in f.Pads() if p.IsOnCopperLayer()]
    def near(s, x, y, r=2.5):          # only the copper round one pad: the search itself is then quick
        w = pcbnew.BOX2I(pcbnew.VECTOR2I(FM(x - r), FM(y - r)), pcbnew.VECTOR2I(FM(2 * r), FM(2 * r)))
        s.nt = [(t, h, t.GetNetname(), t.GetNetClassName(), t.Type() == pcbnew.PCB_VIA_T) for t, h in s.t if t.GetBoundingBox().Intersects(w)]
        s.np = [(p, p.GetNetname(), p.GetDrillSize().x) for p in s.p if p.GetBoundingBox().Intersects(w)]
CC = Cu(); YARD = [b.FindFootprintByReference(r).GetBoundingBox(False, False) for r in ('U401', 'U501', 'U201')]
def ok(x, y, net, d):
    v = pcbnew.VECTOR2I(FM(x), FM(y)); r = d / 2; tight = any(q.Contains(v) for q in YARD); gap = 0.1 if tight else 0.2
    for t, hw, tn, cls, isv in CC.nt:
        same = tn == net
        need = max(r + gap, .353) if not same else (.15 + mm(t.GetDrillValue()) / 2 + .2 if isv else 0)
        if cls == 'LowCurrent' and not same: need = max(need, r + .5)
        if need and t.HitTest(v, FM(need + .004)): return False
    for p, pn, dr in CC.np:
        if pn != net and p.HitTest(v, FM(max(r + gap, .353) + .004)): return False
        if dr and p.HitTest(v, FM(.45)): return False
    return True
def via(x, y, net, d):
    v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(FM(x), FM(y))); v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetWidth(pcbnew.F_Cu, FM(d)); v.SetDrill(FM(.3)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v); CC.t.append((v, d / 2)); CC.nt.append((v, d / 2, net, '', True))
def in_pad(ref, num, count):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNumber() != num: continue
        bb = p.GetBoundingBox(); x0, y0, x1, y1 = [mm(q) for q in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]; cx, cy = mm(p.GetX()), mm(p.GetY()); CC.near(cx, cy, 4)
        cand = [(cx + i * .05, cy + j * .05) for i in range(-60, 61) for j in range(-60, 61) if x0 + .15 <= cx + i * .05 <= x1 - .15 and y0 + .15 <= cy + j * .05 <= y1 - .15] or [(cx, cy)]
        cand.sort(key=lambda q: math.dist(q, (cx, cy))); got = []
        for d in (.5, .4):
            for q in cand:
                if len(got) < count and all(math.dist(q, g) > .7 for g in got) and ok(*q, p.GetNetname(), d): via(*q, p.GetNetname(), d); got.append(q)
        print('%s.%s %s: %d of %d vias %s' % (ref, num, p.GetNetname(), len(got), count, [(round(a, 2), round(c, 2)) for a, c in got])); return
def in_area(net, la, lb, box, count, pitch=.75):
    '''vias where both filled areas of the net have copper all round; the middle of the box first'''
    Z = {l: [z.GetFilledPolysList(l) for z in b.Zones() if z.GetNetname() == net and not z.IsTeardropArea() and z.IsOnLayer(l)] for l in (la, lb)}
    x0, y0, x1, y1 = box; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; CC.near(cx, cy, max(x1 - x0, y1 - y0) / 2 + 1); got = []
    full = lambda l, x, y: any(all(p.Contains(pcbnew.VECTOR2I(FM(x + i), FM(y + j))) for i, j in ((0, 0), (.2, 0), (-.2, 0), (0, .2), (0, -.2))) for p in Z[l])
    cand = sorted(((x0 + i * .1, y0 + j * .1) for i in range(int((x1 - x0) / .1) + 1) for j in range(int((y1 - y0) / .1) + 1)), key=lambda q: math.dist(q, (cx, cy)))
    for d in (.5, .4):
        for q in cand:
            if len(got) < count and all(math.dist(q, g) >= pitch for g in got) and full(la, *q) and full(lb, *q) and ok(*q, net, d): via(*q, net, d); got.append(q)
    print(net, b.GetLayerName(la), b.GetLayerName(lb), box, '%d of %d' % (len(got), count), [(round(a, 2), round(c, 2)) for a, c in got])
in_pad('C210', '2', 2); in_area('+1V8', B_, I3, (31, 39.6, 35.4, 44.9), 5); in_area('+1V1', B_, I4, (26, 32, 35.4, 44.9), 6)
for ref in ('FB401', 'FB402', 'FB501', 'FB502'):
    for q in list(b.FindFootprintByReference(ref).Pads()):
        x, y = mm(q.GetX()), mm(q.GetY())
        in_area(q.GetNetname(), B_, I3, (x - 1.3, 24.6, x + 1.3, y + .45) if q.GetNumber() == '2' else (x - 1.3, y - .45, x + 1.3, 29.3), 3)
for r, n_ in (('C466', '1'), ('C467', '1'), ('C461', '1'), ('C462', '1'), ('C463', '1'), ('C468', '1'), ('C469', '1'), ('C470', '1'), ('C561', '1'), ('C562', '1'), ('C563', '1'), ('C564', '1'), ('C566', '1'), ('C567', '1'), ('C568', '1'), ('C569', '1'), ('C570', '1')): in_pad(r, n_, 1)
CC.near(89, 26.6, 4); got = 0                                  # +1V1: In4 strip -> In3 finger
for d in (.5, .4):
    for y in (26.35, 26.6, 26.85):
        for i in range(0, 65):
            x = 87.45 + i * .05
            if got < 6 and ok(x, y, '+1V1', d) and all(math.dist((x, y), (mm(t.GetX()), mm(t.GetY()))) > .7 for t, _ in CC.t if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == '+1V1'): via(x, y, '+1V1', d); got += 1
print('+1V1 strip-finger vias', got)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
