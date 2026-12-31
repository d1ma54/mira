#!/usr/bin/env python3
"""pcb_3112.py NETLIST.xml IN.kicad_pcb OUT.kicad_pcb : brings the board to the schematic of 0.3.0 and sets the new parts (31.12.2026)."""
import sys, os, copy, math, pcbnew, xml.etree.ElementTree as E
X, I, O = sys.argv[1:4]; b = pcbnew.LoadBoard(I); LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../hardware/libraries/MIRA.pretty'); V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
# x, y, side, angle of the new parts; and parts that give way
NEW = {'C110': (119.1, 66.2, 'B', 90), 'C111': (37.72, 69.6, 'B', 180), 'C112': (44.3, 71.3, 'B', 90), 'R423': (116.4, 68.3, 'B', 0), 'C412': (112.7, 60.0, 'B', 0), 'C335': (71.535, 65.9, 'B', 180), 'C336': (74.9, 66.4, 'F', -90),
       'R325': (61.52, 70.1, 'F', -90), 'R326': (64.7, 69.05, 'B', -90), 'R327': (58.75, 68.2, 'F', -90), 'C334': (59.58, 70.45, 'F', 0), 'D304': (58.0, 78.5, 'B', 0)}
MOVE = {'C313': (0, .6), 'R118': (-.7, 0), 'R119': (-.7, 0)}
r = E.parse(X).getroot(); comp = {c.get('ref'): c for c in r.iter('comp')}
for ref, c in comp.items():
    f = b.FindFootprintByReference(ref); val = c.findtext('value'); fl = {q.get('name'): (q.text or '') for q in c.iter('field')}; dnp = any(p.get('name') == 'dnp' for p in c.iter('property'))
    if f is None:
        lib = c.findtext('footprint').split(':')[1]; f = pcbnew.FootprintLoad(LIB, lib); f.SetFPID(pcbnew.LIB_ID('MIRA', lib)); f.SetReference(ref); b.Add(f); x, y, s, a = NEW[ref]; f.SetPosition(V(x, y))
        if s == 'B': f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(a); sp = c.find('sheetpath'); f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps') + c.findtext('tstamps').split()[0])); f.SetSheetname(sp.get('names')); f.SetSheetfile(next((p.get('value') for p in c.iter('property') if p.get('name') == 'Sheetfile'), ''))
        like = b.FindFootprintByReference('C333'); w = like.Reference()
        for t in (f.Reference(),): t.SetTextSize(w.GetTextSize()); t.SetTextThickness(w.GetTextThickness()); t.SetVisible(w.IsVisible()); t.SetLayer(w.GetLayer() if s == 'B' else b.GetLayerID('F.Fab')); t.SetPosition(f.GetPosition())
        f.Value().SetVisible(False); print('new', ref, lib)
    if f.GetValue() != val: print('value', ref, f.GetValue(), '->', val); f.SetValue(val)
    for k, v in fl.items():
        if k in ('LCSC', 'MPN') or f.HasField(k):
            if k in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description'): continue
            if not f.HasField(k) or f.GetFieldText(k) != v: f.SetField(k, v); f.GetField(k).SetVisible(False)
    f.SetDNP(dnp)
for z in b.Zones():                           # the standby plane was 1.8 mm wide between these two: 4 mm now
    if z.IsOnLayer(b.GetLayerID('In2.Cu')) and z.GetNetname() in ('+24V', '-18V'):
        o = z.Outline().Outline(0); C = [(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]
        n = [q for c in C for q in (((118.35, 75.65), (118.35, 62.0), (117.15, 62.0)) if abs(c[0] - 117.15) < .01 and c[1] > 70 else ((113.9, c[1]),) if abs(c[0] - 115.05) < .01 else (c,))]; assert n != C
        z.Outline().RemoveAllContours(); z.Outline().NewOutline(); [z.Outline().Append(V(*q)) for q in n]; z.SetNeedRefill(True)
for z in b.Zones():                           # the output of the +18 V converter: 1.5 mm wide on the way to the shunt, between the pads of C310
    if z.GetNetname() == 'Net-(U301-ISP)' and not z.GetIsRuleArea():
        o = z.Outline().Outline(0); C = [(round(pcbnew.ToMM(o.CPoint(i).x), 2), round(pcbnew.ToMM(o.CPoint(i).y), 2)) for i in range(o.PointCount())]; m = {(65.85, 69.35): (67.4, 69.35), (65.85, 70.15): (67.4, 70.75), (64.9, 70.15): (64.95, 70.75), (64.9, 73.65): (64.95, 73.65)}; assert set(m) <= set(C)
        z.Outline().RemoveAllContours(); z.Outline().NewOutline(); [z.Outline().Append(V(*m.get(q, q))) for q in C]; z.SetNeedRefill(True)
f = b.FindFootprintByReference('R301'); f.SetPosition(V(78.0, 65.2)); f.Flip(V(78.0, 65.2), pcbnew.FLIP_DIRECTION_LEFT_RIGHT); f.SetOrientationDegrees(180)      # frees the left side of U301; the pull-down may stand anywhere on EN_18
for ref, (dx, dy) in MOVE.items(): f = b.FindFootprintByReference(ref); p = f.GetPosition(); f.SetPosition(pcbnew.VECTOR2I(p.x + pcbnew.FromMM(dx), p.y + pcbnew.FromMM(dy)))
old = {}; nn = 0
for n in r.iter('net'):
    name = n.get('name'); name = name if name[0] == '/' else name.replace('/', '{slash}'); net = b.FindNet(name)
    if net is None: net = pcbnew.NETINFO_ITEM(b, name); b.Add(net)
    for x in n.iter('node'):
        for p in b.FindFootprintByReference(x.get('ref')).Pads():
            if p.GetNumber() == x.get('pin') and p.GetNetname() != name: old.setdefault(p.GetNetname(), name); p.SetNet(net); nn += 1
print('pads with a new net', nn, old)
f = b.FindFootprintByReference('R304'); f.SetOrientationDegrees(f.GetOrientationDegrees() + 180)      # FB looks at R305 now, the 18 V sense line no longer crosses it
f = b.FindFootprintByReference('C109'); f.SetOrientationDegrees(0); f.SetPosition(V(44.9 + 1.475, 59.65))      # the capacitor of the standby supply stands right above the choke pad
aon = b.FindNet('+3V3_AON'); BL = b.GetLayerID('B.Cu')
for a, c, w in (((44.9, 64.65), (44.9, 59.65), .92), ((44.9, 59.65), (43.3, 59.65), .92), ((43.3, 59.2), (43.3, 60.1), .48)): t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(BL); t.SetNet(aon); b.Add(t)
for y in (59.2, 60.1): v = pcbnew.PCB_VIA(b); v.SetPosition(V(43.3, y)); v.SetDrill(300000); v.SetWidth(600000); v.SetNet(aon); b.Add(v)
m18 = b.FindNet('Net-(D302-A)'); gnd = b.FindNet('GND'); FL = b.GetLayerID('F.Cu')      # the bulk capacitor C329 hung on a 0.2 mm track: now 0.76 mm through the pad of C324
for a, c in (((92.25, 71.15), (92.25, 67.6)), ((92.25, 67.6), (97.275, 67.6)), ((97.275, 67.6), (97.275, 66.35)), ((97.275, 66.35), (98.6, 66.35)), ((97.275, 63.35), (98.6, 63.35))): t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(pcbnew.FromMM(.76)); t.SetLayer(FL); t.SetNet(m18); b.Add(t)
t = pcbnew.PCB_TRACK(b); t.SetStart(V(91.975, 56.25)); t.SetEnd(V(93.4, 56.25)); t.SetWidth(pcbnew.FromMM(.76)); t.SetLayer(FL); t.SetNet(b.FindNet('Net-(D302-K)')); b.Add(t)
for n, q in ((gnd, (111.3, 56.3)), (gnd, (111.3, 57.3)), (gnd, (111.3, 58.3)), (b.FindNet('+18V'), (80.0, 80.9)), (b.FindNet('+18V'), (81.5, 80.9))): v = pcbnew.PCB_VIA(b); v.SetPosition(V(*q)); v.SetDrill(300000); v.SetWidth(600000); v.SetNet(n); b.Add(v)
print('C109.1', pcbnew.ToMM(b.FindFootprintByReference('C109').FindPadByNumber('1').GetPosition().x), b.FindFootprintByReference('C109').FindPadByNumber('1').GetNetname())
n18 = b.FindNet('+18V'); B = b.GetLayerID('B.Cu'); t = pcbnew.PCB_TRACK(b); t.SetStart(V(56, 78.5)); t.SetEnd(V(56, 82.0)); t.SetWidth(pcbnew.FromMM(1.6)); t.SetLayer(B); t.SetNet(n18); b.Add(t)
for x in (55.2, 56.0, 56.8): v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, 82.0)); v.SetDrill(300000); v.SetWidth(600000); v.SetNet(n18); b.Add(v)
print('via on the +18 V plane', [z.Outline().Contains(V(x, 82.0)) for z in b.Zones() if z.GetNetname() == '+18V' and z.IsOnLayer(b.GetLayerID('In2.Cu')) for x in (55.2, 56.8)])
# ---- after the review of 31.12: slanting bars between a pad and its via become straight, the via moves onto the axis (0.4 mm at most)
mm = pcbnew.ToMM; Q = lambda v: (mm(v.x), mm(v.y)); VT = pcbnew.PCB_VIA_T; KEEP2 = []
def cut(o): b.Remove(o); KEEP2.append(o)
def bar(net, l, a, c, w): t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(l); t.SetNet(net); b.Add(t)
def hole(net, q): v = pcbnew.PCB_VIA(b); v.SetPosition(V(*q)); v.SetDrill(300000); v.SetWidth(600000); v.SetNet(net); b.Add(v)
near = lambda t, q, e=.03: math.dist(Q(t.GetPosition()), q) < e
for t in [t.Cast() for t in b.GetTracks()]:
    if t.Type() == VT or t.GetNetname() not in ('Net-(D101-A1)', 'Net-(D102-K)') or t.GetWidth() != 1000000: continue
    cut(t)                                                                   # the pour alone carries the input current: 1 mV more
for t in [t.Cast() for t in b.GetTracks()]:                                  # two loose bars at C109: the 0.92 mm track does the work
    if t.Type() != VT and t.GetNetname() in ('+3V3_AON', 'GND') and t.GetWidth() == 480000 and abs(mm(t.GetStart().x) - 44.6) < .02 and mm(t.GetStart().y) < 61: cut(t)
for v in [v for v in b.GetTracks() if v.Type() == VT and v.GetNetname() in ('+3V3_AON', 'GND') and (near(v, (44.6, 58.65)) or near(v, (44.6, 60.25)))]: cut(v)
n = 0
for t in [t.Cast() for t in b.GetTracks()]:
    if t.Type() != pcbnew.PCB_TRACE_T or t.GetWidth() < 400000: continue
    a, c = Q(t.GetStart()), Q(t.GetEnd())
    if min(abs(a[0] - c[0]), abs(a[1] - c[1])) < .01: continue
    vv = [(v, e, o) for v in b.GetTracks() if v.Type() == VT and v.GetNetCode() == t.GetNetCode() for e, o in ((a, c), (c, a)) if near(v, e)]
    if not vv: print('slanting bar without a via', t.GetNetname(), a, c); continue
    v, e, o = vv[0]; p = min((p for p in b.GetPads() if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(t.GetLayer()) and min(p.GetSizeX(), p.GetSizeY()) > 7e5), key=lambda p: math.dist(Q(p.GetPosition()), o)); bb = p.GetBoundingBox(); w = mm(t.GetWidth()) / 2
    x = min(max(e[0], mm(bb.GetLeft()) + w), mm(bb.GetRight()) - w); y = min(max(e[1], mm(bb.GetTop()) + w), mm(bb.GetBottom()) - w); px, py = Q(p.GetPosition())
    if abs(y - e[1]) <= abs(x - e[0]) or p.GetParentFootprint().GetReference() == 'C225': q, r = (e[0], round(y, 3)), (px, round(y, 3))
    else: q, r = (round(x, 3), e[1]), (round(x, 3), py)
    v.SetPosition(V(*q)); t.SetStart(V(*q)); t.SetEnd(V(*r)); n += 1
    if math.dist(q, e) > .45: print('via moved', t.GetNetname(), p.GetParentFootprint().GetReference(), e, q)
print('bars straightened', n)
FL, BL = b.GetLayerID('F.Cu'), b.GetLayerID('B.Cu'); D4, SW, ISP = (b.FindNet(x) for x in ('Net-(D104-K)', 'Net-(U103-SW)', 'Net-(U301-ISP)'))
# standby converter: the input runs through the pad of C107 to the pin, 0.48 mm = 80 % of the pin; the switch line is as wide
for a, c in (((48.625, 78.65), (48.625, 73.4)), ((48.625, 73.4), (47.15, 73.4)), ((47.15, 73.4), (47.15, 71.8)), ((47.15, 71.8), (44.3, 71.8)), ((46.013, 71.8), (46.013, 70.85))): bar(D4, BL, a, c, .48)
for a, c in (((46.013, 69.9), (46.013, 69.1)), ((46.013, 69.1), (49.4, 69.1)), ((49.4, 69.1), (49.4, 64.65))): bar(SW, BL, a, c, .48)
# C335 stands right across its two vias; ground vias of the lower switch and of the converter are back
for x, net in ((71.025, gnd), (72.045, ISP)): bar(net, BL, (x, 65.9), (x, 66.7), .4); hole(net, (x, 66.7))
bar(gnd, BL, (47.85, 59.65), (49.0, 59.65), .92); bar(gnd, BL, (49.0, 59.2), (49.0, 60.1), .48)      # C109 returns through two vias of its own
for q in ((49.0, 59.2), (49.0, 60.1), (71.025, 64.73), (62.785, 69.0), (62.785, 69.7)): hole(gnd, q)
for t in [t for t in b.GetTracks() if t.GetNetCode() == gnd.GetNetCode() and all(70.6 < q[0] < 72.1 and 62.9 < q[1] < 67.6 for q in (Q(t.GetStart()), Q(t.GetEnd()))) and (not near(t, (71.025, 64.73), .01) and not near(t, (71.025, 66.7), .01) if t.Type() == VT else t.GetWidth() < 300000)]: cut(t)
for a, c in (((71.025, 63.8), (71.025, 64.73)), ((71.025, 64.73), (71.025, 65.438)), ((71.025, 65.438), (71.025, 66.7)), ((71.025, 65.438), (71.525, 65.438))): bar(gnd, FL, a, c, .2)      # power ground of U301: pad 24, pins 9 and 10, two vias on one line
f = b.FindFootprintByReference('R405'); f.SetPosition(V(mm(f.GetPosition().x) - .03, mm(f.GetPosition().y)))      # the gate line passes in one straight run
f = b.FindFootprintByReference('C406'); f.SetPosition(V(70.07, mm(f.GetPosition().y)))      # 0.2 mm to the left, room for C335
# corners of wide lines are rounded, 0.8 mm where there is room
cnt = 0
for t in [t.Cast() for t in b.GetTracks()]:
    if t in KEEP2 or t.Type() != pcbnew.PCB_TRACE_T or t.GetWidth() < 400000: continue
    for u in [u.Cast() for u in b.GetTracks()]:
        if u.Type() != pcbnew.PCB_TRACE_T or u.GetNetCode() != t.GetNetCode() or u.GetLayer() != t.GetLayer() or u.GetWidth() != t.GetWidth() or t.m_Uuid.AsString() >= u.m_Uuid.AsString(): continue
        A, C = (Q(t.GetStart()), Q(t.GetEnd())), (Q(u.GetStart()), Q(u.GetEnd()))
        for i in (0, 1):
            for k in (0, 1):
                c = A[i]; d1 = [A[1 - i][z] - c[z] for z in (0, 1)]; d2 = [C[1 - k][z] - c[z] for z in (0, 1)]; l1, l2 = math.hypot(*d1), math.hypot(*d2)
                if math.dist(c, C[k]) > .002 or min(l1, l2) < .5 or abs(d1[0] * d2[0] + d1[1] * d2[1]) > .01 * l1 * l2: continue
                if sum(1 for z in b.GetTracks() if z.GetNetCode() == t.GetNetCode() and z.GetLayer() == t.GetLayer() and z.Type() == pcbnew.PCB_TRACE_T and z.GetWidth() >= 400000 and min(math.dist(Q(z.GetStart()), c), math.dist(Q(z.GetEnd()), c)) < .002) != 2 or any(p.HitTest(V(*c)) and p.IsOnLayer(t.GetLayer()) for p in b.GetPads()): continue
                R = min(.8, l1 / 2, l2 / 2); e1, e2 = [[c[z] + d[z] / l * R for z in (0, 1)] for d, l in ((d1, l1), (d2, l2))]; f = 1 - math.sqrt(.5); m = [c[z] + (d1[z] / l1 + d2[z] / l2) * R * f for z in (0, 1)]
                (t.SetStart if i == 0 else t.SetEnd)(V(*e1)); (u.SetStart if k == 0 else u.SetEnd)(V(*e2)); a = pcbnew.PCB_ARC(b); a.SetStart(V(*e1)); a.SetMid(V(*m)); a.SetEnd(V(*e2)); a.SetWidth(t.GetWidth()); a.SetLayer(t.GetLayer()); a.SetNet(t.GetNet()); b.Add(a); cnt += 1; A = (Q(t.GetStart()), Q(t.GetEnd())); C = (Q(u.GetStart()), Q(u.GetEnd()))
print('wide corners rounded', cnt)
b.Save(O)
