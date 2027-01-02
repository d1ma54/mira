#!/usr/bin/env python3
"""copper_060.py IN.kicad_pcb OUT.kicad_pcb : the wide copper of Power 0.6.0 that is drawn by hand (01.01.2027), after pcb_060.py and before the signals are laid.
24 V bus on both sides, clamps of the low rails, protected fan switch, SW2 without spare copper, -18 V over six vias, ground under the card fingers. Places are in mm from the corner of the card."""
import sys, math, pcbnew
IN, OUT = sys.argv[1:3]; b = pcbnew.LoadBoard(IN); mm, FM = pcbnew.ToMM, pcbnew.FromMM; X0, Y0 = 20.0, 50.05; KEEP = []; VT = pcbnew.PCB_VIA_T
V = lambda x, y: pcbnew.VECTOR2I(FM(round(x + X0, 4)), FM(round(y + Y0, 4))); P = lambda v: (mm(v.x) - X0, mm(v.y) - Y0)
F, I1, I2, B = (b.GetLayerID(n) for n in ('F.Cu', 'In1.Cu', 'In2.Cu', 'B.Cu')); IN24, N18A = 'Net-(D101-A1)', 'Net-(D302-A)'
def net(n): q = b.FindNet(n); assert q, n; return q
def zone(n, layer, x, y): L = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == n and z.IsOnLayer(layer) and z.Outline().Contains(V(x, y))]; assert len(L) == 1, (n, x, y, len(L)); return L[0]
def poly(p): s = pcbnew.SHAPE_POLY_SET(); s.NewOutline(); [s.Append(V(*q)) for q in p]; return s
box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def grow(z, *pp): o = z.Outline(); [o.BooleanAdd(poly(p)) for p in pp]; o.Simplify(); assert o.OutlineCount() == 1, (z.GetNetname(), o.OutlineCount()); z.SetNeedRefill(True)
def cut(z, *pp): o = z.Outline(); [o.BooleanSubtract(poly(p)) for p in pp]; o.Simplify(); z.SetNeedRefill(True); print('   ', z.GetNetname(), 'outlines', o.OutlineCount())
def redraw(z, p): o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); [o.Append(V(*q)) for q in p]; z.SetNeedRefill(True)
def new(n, layer, p, like, prio):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net(n)); z.SetAssignedPriority(prio); z.SetLocalClearance(like.GetLocalClearance()); z.SetPadConnection(like.GetPadConnection()); z.SetThermalReliefGap(like.GetThermalReliefGap()); z.SetThermalReliefSpokeWidth(like.GetThermalReliefSpokeWidth()); z.SetMinThickness(like.GetMinThickness())
    z.SetCornerSmoothingType(like.GetCornerSmoothingType()); z.SetCornerRadius(like.GetCornerRadius()); z.SetIslandRemovalMode(like.GetIslandRemovalMode()); z.Outline().NewOutline(); [z.Outline().Append(V(*q)) for q in p]; b.Add(z); KEEP.append(z); return z
def drop(z): b.Remove(z); KEEP.append(z)
def via(n, *at):
    for p in at: v = pcbnew.PCB_VIA(b); v.SetPosition(V(*p)); v.SetWidth(FM(.6)); v.SetDrill(FM(.3)); v.SetNet(net(n)); b.Add(v); KEEP.append(v)
def novia(n, *at):
    for p in at:
        L = [t for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == n and math.dist(P(t.GetPosition()), p) < .1]; assert len(L) == 1, (n, p, len(L)); b.Remove(L[0]); KEEP.append(L[0])
def notrack(n, layer, x, y):                              # the piece of copper that runs over this point
    L = [t for t in b.GetTracks() if t.Type() != VT and t.GetNetname() == n and t.GetLayer() == layer and t.HitTest(V(x, y))]; assert L, (n, x, y)
    for t in L: b.Remove(t); KEEP.append(t)
def path(n, layer, w, pts, r=.8):
    cur = pts[0]
    def seg(a, c):
        if math.dist(a, c) > 1e-4: t = pcbnew.PCB_TRACK(b); t.SetStart(V(*a)); t.SetEnd(V(*c)); t.SetWidth(FM(w)); t.SetLayer(layer); t.SetNet(net(n)); b.Add(t); KEEP.append(t)
    for i in range(1, len(pts) - 1):
        p, q, s = pts[i - 1], pts[i], pts[i + 1]; u, v = ([(z[k] - q[k]) / math.dist(z, q) for k in (0, 1)] for z in (p, s)); R = min(r, math.dist(p, q) / (2 if i > 1 else 1), math.dist(s, q) / (2 if i < len(pts) - 2 else 1)); a, c = ([q[k] + R * z[k] for k in (0, 1)] for z in (u, v)); f = R * (1 - math.sqrt(.5)); m = [q[k] + f * (u[k] + v[k]) for k in (0, 1)]
        seg(cur, a); t = pcbnew.PCB_ARC(b); t.SetStart(V(*a)); t.SetMid(V(*m)); t.SetEnd(V(*c)); t.SetWidth(FM(w)); t.SetLayer(layer); t.SetNet(net(n)); b.Add(t); KEEP.append(t); cur = c
    seg(cur, pts[-1])
# ---------------------------------------------------------------- 24 V input: the bus of the contacts on both sides, two vias at every contact
z = zone(IN24, F, 10, 33.5); cut(z, box(4.0, 23.0, 8.5, 28.3)); grow(z, box(4.25, 28.85, 6.5, 33.2), box(9.05, 30.1, 10.3, 33.2), box(31.1, 30.7, 32.9, 33.2))
z = zone(IN24, B, 25, 28.5); grow(z, box(4.3, 32.78, 33.3, 34.2), box(23.95, 30.0, 26.35, 33.0))
for x in (5.2, 11.97, 13.67, 17.07, 18.77, 22.17, 28.97, 32.37): via(IN24, (x - .42, 33.15), (x + .42, 33.15))
via('GND', (7.35, 31.5), (8.1, 31.5), (7.73, 28.1)); [path('GND', F, .6, [(7.73, 29.8), (7.73, y)]) for y in (28.1,)]; path('GND', F, .6, [(7.73, 29.8), (7.73, 31.5)]); path('GND', F, .6, [(7.35, 31.5), (8.1, 31.5)])
novia('GND', (33.0, 31.95))
# ---------------------------------------------------------------- clamps of the low rails
path('+3V3_AON', B, .9, [(24.9, 9.6), (24.9, 5.65)]); via('GND', (29.2, 7.5), (30.1, 7.5)); path('GND', B, .6, [(29.2, 5.65), (29.2, 7.5)]); path('GND', B, .6, [(30.1, 5.65), (30.1, 7.5)])
like = zone('GND', B, 60, 30); p = zone(IN24, B, 25, 28.5)
new('+5V', B, [(113.35, 30.2), (115.55, 30.2), (115.55, 33.4), (119.3, 33.4), (119.3, 35.0), (113.8, 35.0), (113.8, 33.4), (113.35, 33.0)], p, 50)
new('+3V3', B, [(122.35, 30.2), (123.45, 30.2), (123.45, 27.7), (125.7, 27.7), (125.7, 30.45), (124.55, 30.45), (124.55, 33.4), (123.7, 34.0), (123.7, 35.0), (120.4, 35.0), (120.4, 33.4), (122.35, 33.4)], p, 51)
for x0, y0 in ((118.75, 31.25), (127.8, 31.25)): x = x0 - 1.75; via('GND', (x, y0 + .15), (x, y0 + .9)); [path('GND', B, .6, [(x0, y0 + d), (x, y0 + d)]) for d in (.15, .9)]
# ---------------------------------------------------------------- fans: 24 V over the capacitor to the switch, its output to both contacts
drop(zone('+24V', B, 100, 18.5))
via('+24V', (104.85, 17.4), (104.85, 18.2)); new('+24V', B, [(104.45, 17.05), (105.95, 17.05), (105.95, 16.1), (106.6, 16.1), (106.6, 18.55), (104.45, 18.55)], p, 53)
z = zone('+24V', I2, 100, 15); cut(z, box(98.0, 19.2, 105.0, 26.0)); grow(z, box(104.0, 16.5, 105.65, 19.2))
new('Net-(U104-OUT)', B, [(105.7, 15.45), (107.35, 15.45), (107.35, 15.25), (109.5, 15.25), (109.5, 17.0), (108.9, 17.0), (107.35, 16.0), (107.35, 15.8), (105.7, 15.8)], p, 52)
path('Net-(U104-OUT)', B, .6, [(109.2, 15.55), (109.2, 19.15), (99.3, 19.15), (99.3, 32.9), (101.25, 32.9), (101.25, 36.6)]); via('Net-(U104-OUT)', (100.55, 32.9), (101.25, 33.45)); path('Net-(U104-OUT)', F, .6, [(100.55, 32.9), (101.25, 32.9), (101.25, 36.6)])
via('GND', (103.6, 13.25), (104.6, 13.25)); [path('GND', B, .6, [(x, 14.9), (x, 13.25)]) for x in (103.6, 104.6)]; path('GND', B, .3, [(104.1, 14.97), (106.25, 14.97)])
# ---------------------------------------------------------------- +18 V converter: SW2 only where its current runs
redraw(zone('Net-(C302-Pad1)', F, 52, 6), [(49.5, 3.55), (54.3, 3.55), (54.3, 8.35), (56.1, 8.35), (56.1, 10.35), (54.6, 10.35), (54.6, 9.0), (53.0, 9.0), (53.0, 11.0), (52.45, 11.0), (52.45, 11.48), (51.05, 11.48), (51.05, 8.35), (49.5, 8.35)])
via('GND', (58.2, 11.1), (58.2, 11.9)); [path('GND', F, .6, [(57.06, y), (58.2, y)]) for y in (11.1, 11.9)]
z = zone('+18V', F, 60.7, 31); grow(z, box(60.5, 29.95, 62.75, 31.0)); via('+18V', (62.35, 30.45))
# ---------------------------------------------------------------- 3.3 V of every chip comes through the pad of its capacitor: this short line is the only way to the pin (the program that lays the rest keeps its distance from it)
for pts in ([(69.175, 15.1), (69.175, 16.69)], [(63.96, 15.95), (63.96, 18.025)], [(50.1, 16.23), (50.1, 17.638)], [(62.95, 25.675), (61.1, 25.675), (61.1, 26.862)], [(53.4, 27.4), (54.763, 27.4)], [(76.0, 25.99), (74.15, 25.99), (74.15, 26.862)], [(96.525, 2.025), (95.15, 2.025)], [(81.15, 5.42), (81.15, 7.125)], [(102.525, 29.98), (102.525, 30.95)], [(23.075, 2.65), (22.05, 2.65)]): path('+3V3_AON', B, .2, pts, .3)
for pts in ([(102.525, 30.95), (104.375, 30.95), (104.375, 30.5)], [(120.125, 30.5), (120.125, 31.2), (119.01, 31.2), (119.01, 32.0)], [(22.05, 2.65), (22.05, 3.25)], [(119.01, 32.0), (119.01, 33.96), (125.05, 33.96), (125.05, 34.8)]): path('+3V3_AON', F, .2, pts, .25)
via('+3V3_AON', (102.525, 30.95), (22.05, 2.65))
for z in [z for z in b.Zones() if z.GetIsRuleArea() and z.GetZoneName().startswith(('U202:', 'U402:'))]: drop(z)
z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetLayer(I2); z.SetZoneName('U202: 3.3 V through C214')      # round this via the supply layer stays away
o = z.Outline(); o.RemoveAllContours(); o.NewOutline(); [o.Append(V(102.525 + .6 * math.cos(k * math.pi / 8), 30.95 + .6 * math.sin(k * math.pi / 8))) for k in range(16)]; b.Add(z); KEEP.append(z)
# ---------------------------------------------------------------- -18 V converter
z = zone(N18A, B, 72, 12); grow(z, box(77.6, 12.9, 80.35, 13.75), box(78.95, 12.9, 80.35, 14.4)); via(N18A, (79.35, 14.0), (80.05, 14.0))
cut(zone('Net-(U303-VIN)', F, 66.5, 5.9), box(67.0, 5.2, 67.5, 7.0))                                       # the input of U303: only through the pad of C322, not past its corner
notrack(N18A, F, 78.3, 13.3); cut(zone(N18A, F, 79.5, 15), box(78.0, 12.62, 78.72, 14.3), box(78.0, 18.45, 80.7, 18.8)); path(N18A, F, .6, [(77.28, 13.3), (78.12, 13.3)]); via(N18A, (78.12, 13.3))
via('GND', (91.4, 14.9), (91.4, 15.7)); [path('GND', F, .6, [(92.35, y), (91.4, y)]) for y in (14.9, 15.7)]      # ground of the clamp D303: two vias right beside its pad; the line of the -18 V lamp passes between them and C328
z = zone('-18V', F, 88.6, 19.7); grow(z, box(86.95, 20.4, 90.85, 21.65), box(89.9, 18.75, 90.85, 21.65)); via('-18V', (90.45, 19.45), (90.45, 20.25), (87.95, 21.2), (88.7, 21.2), (89.45, 21.2))
z = zone('-18V', F, 87.9, 27.7); grow(z, box(86.75, 28.6, 89.15, 29.6)); novia('-18V', (87.95, 28.95)); via('-18V', (87.55, 29.1), (88.35, 29.1))
# ---------------------------------------------------------------- measuring places of the supplies
grow(zone('+24V', F, 37, 10), box(37.5, 9.25, 39.0, 10.75)); path('+5V', F, .5, [(114.84, 32.42), (114.84, 34.8)]); path('+3V3', F, .5, [(120.79, 32.2), (122.74, 32.2), (122.74, 30.9)]); via('+18V', (66.5, 33.5)); path('+18V', F, .5, [(66.5, 31.9), (66.5, 33.5)])
path('-18V', F, .5, [(86.0, 32.0), (86.0, 29.1), (87.55, 29.1)], .5); via('+3V3_AON', (25.75, 7.75)); path('+3V3_AON', B, .4, [(24.9, 7.75), (25.75, 7.75)]); path('+3V3_AON', F, .4, [(25.75, 7.75), (27.25, 7.75)])
via('GND', (31.75, 9.4)); path('GND', F, .5, [(31.75, 7.75), (31.75, 9.4)])
# pull-ups of the tacho lines: 3.3 V on the slot side, each with its own via, so that the lines from the controller reach them without crossing it
for x in (77.45, 79.15, 80.85, 82.55): via('+3V3_AON', (x, 33.3)); path('+3V3_AON', B, .4, [(x, 32.38), (x, 33.3)])
# tacho lines on the slot side, mirrored about the middle of the group: RN101 -> pull-up -> round it -> contact; all on the back, no vias
for i, (rx, px, d) in enumerate(((77.45, 79.25, -1), (79.15, 79.75, -1), (80.85, 80.25, 1), (82.55, 80.75, 1)), 1):
    n = f'Net-(J101-FAN_TACH{i})'; path(n, B, .2, [(px, 29.2), (px, 29.87), (rx, 29.87), (rx, 30.725)] if i in (1, 4) else [(px, 29.2), (px, 30.725), (rx, 30.725)], .35)
    path(n, B, .2, [(rx, 30.725), (rx + .85 * d, 30.725), (rx + .85 * d, 34.05), (rx, 34.05), (rx, 36.2)], .35)
# their 3.3 V: from the via of the clamp U105 on the front, between the pads of R319, one rail through the four vias to R318; -18 V reaches R319 straight from TP107
via('+3V3_AON', (80.9, 25.4)); KEEP[-1].SetWidth(FM(.5)); path('+3V3_AON', B, .4, [(80.9, 26.54), (80.9, 25.4)])
path('+3V3_AON', F, .3, [(80.9, 25.4), (80.9, 30.95), (77.345, 30.95), (77.345, 33.3)]); path('+3V3_AON', F, .3, [(73.395, 32.0), (73.395, 33.3), (82.55, 33.3)]); path('-18V', F, .25, [(78.165, 32.0), (86.0, 32.0)])
# +18 V controller: lines that leave its pins straight
path('/+18 V and -18 V rails/PG_P18', F, .2, [(49.812, 14.25), (49.2, 14.25), (49.2, 14.5), (47.475, 14.5), (47.475, 15.3)], .125); via('/+18 V and -18 V rails/PG_P18', (48.9, 14.5)); KEEP[-1].SetWidth(FM(.5)); path('/+18 V and -18 V rails/EN_18', F, .2, [(49.812, 13.78), (46.9, 13.78), (46.9, 13.4)], .2); via('/+18 V and -18 V rails/EN_18', (46.9, 13.4)); KEEP[-1].SetWidth(FM(.5))
for q in ((48.18, 13.37), (48.1, 13.4), (49.0, 13.25), (48.23, 13.3)): notrack('+24V', F, *q) if any(t.Type() != VT and t.GetNetname() == '+24V' and t.GetLayer() == F and t.HitTest(V(*q)) for t in b.GetTracks()) else None
notrack('+24V', B, 48.7, 13.4); novia('+24V', (47.99, 13.4)); via('+24V', (47.99, 13.2)); KEEP[-1].SetWidth(FM(.5)); path('+24V', F, .2, [(49.812, 13.25), (47.99, 13.25)]); path('+24V', B, .2, [(49.4, 13.4), (48.8, 13.4), (48.8, 13.2), (47.99, 13.2)], .1)
path('GND', F, .25, [(53.487, 14.25), (55.05, 14.25)]); via('GND', (55.05, 14.25)); path('+3V3_AON', B, .3, [(57.175, 15.9), (56.15, 15.9), (56.15, 12.45)], .6); via('+3V3_AON', (56.15, 12.45))
# 3.3 V of the clamp U106: a via between its two rows of pads; the inner -18 V line goes round it below, 0.85 mm wide there, and leaves the +18 V line beside it 0.8 mm
redraw(zone('-18V', I2, 92, 25), [(83.15, 18.5), (93.9, 18.5), (93.9, 32.25), (95.0, 32.25), (95.0, 30.8), (113.1, 30.8), (113.1, 35.3), (110.0, 35.3), (110.0, 32.3), (95.9, 32.3), (95.9, 33.1), (93.0, 33.1), (93.0, 32.3), (90.05, 32.3), (90.05, 29.8), (83.15, 29.8)])
via('+3V3_AON', (94.45, 31.75)); KEEP[-1].SetWidth(FM(.5)); path('+3V3_AON', B, .4, [(93.36, 31.75), (94.45, 31.75)])
# its ground: a via right beside the pad, above the inner -18 V line; the call line of the indicator board goes round it
path('GND', B, .3, [(95.64, 31.75), (96.8, 31.75), (96.8, 30.9)]); via('GND', (96.8, 30.9)); KEEP[-1].SetWidth(FM(.5))
# ---------------------------------------------------------------- the comparator of -18 V: every resistor stands at its own pin, straight lines from centre to centre
for n, q in (('/+18 V and -18 V rails/PG_N18', [(71.92, 26.3), (74.03, 26.3)]), ('Net-(U305A-+)', [(71.92, 28.84), (74.03, 28.84)]), ('Net-(U305A-+)', [(71.92, 28.84), (71.92, 30.34)]), ('Net-(U305B--)', [(70.28, 30.34), (70.28, 31.84)]),
             ('/+18 V and -18 V rails/VMON_N18', [(75.04, 32.0), (76.52, 32.0)]), ('+3V3_AON', [(70.28, 26.3), (70.28, 28.84)]), ('+3V3_AON', [(73.4, 32.0), (73.4, 31.05)]), ('+3V3_AON', [(69.35, 26.3), (70.28, 26.3)]), ('+3V3_AON', [(78.97, 23.55), (78.97, 24.4)]), ('+3V3_AON', [(78.97, 24.4), (78.97, 26.3)]), ('GND', [(77.95, 24.4), (77.05, 24.4)]), ('GND', [(71.92, 31.84), (71.92, 32.85)])): path(n, F, .2, q)
via('+3V3_AON', (69.35, 26.3), (73.4, 31.05), (78.97, 23.55)); via('GND', (77.05, 24.4), (71.92, 32.85))
# ---------------------------------------------------------------- the standby 3.3 V crosses the middle of the card on the inner layer as one strip, right below the 24 V area: the signals of this layer cut its plane to pieces
z = zone('+24V', I2, 100, 15); cut(z, box(49.55, 5.75, 96.2, 6.6)); notrack('GND', F, 69.3, 5.7); novia('GND', (69.3, 5.84)); via('GND', (69.3, 5.5)); path('GND', F, .6, [(69.3, 4.45), (69.3, 5.5)])
path('+3V3_AON', I2, .5, [(51.5, 13.6), (51.5, 6.33), (90.3, 6.33), (90.3, 9.1), (94.9, 9.1), (94.9, 14.0)])
path('+3V3_AON', B, .3, [(81.15, 5.42), (82.05, 5.42), (82.05, 6.2), (84.85, 6.2)], .4); via('+3V3_AON', (84.85, 6.2)); KEEP[-1].SetWidth(FM(.5))      # C411 and the watchdog U403: down to this strip beside the pad of L303
# ---------------------------------------------------------------- SYNC/MODE of U201 the same way as at U203: 15.75 mm to the left, without the loop beside the switching node
for t in [t for t in b.GetTracks() if t.GetNetname() == 'Net-(U203-SYNC/MODE)'.replace('/', '{slash}')]: d = t.Duplicate(); d.Move(pcbnew.VECTOR2I(FM(-15.75), 0)); d.SetNet(net('Net-(U201-SYNC{slash}MODE)')); b.Add(d); KEEP.append(d)
# ---------------------------------------------------------------- ground of the switching stages: solid, without bridges
def solid(ref, *pins):
    for p in b.FindFootprintByReference(ref).Pads():
        if not pins or p.GetNumber() in pins: p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
for r in ('U201', 'U203'): solid(r, *map(str, range(24, 31)))
for r in ('C201', 'C202', 'C215', 'C216', 'C330', 'Q301', 'C303', 'C304', 'C305'): solid(r, *{'C330': ('1',), 'Q301': ('3',)}.get(r, ('2',)))
# hand-soldered pins and bench pads: bridges in every layer
for ref, pin in (('J401', '1'), ('J401', '3'), ('TP102', '1')):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNumber() == pin: p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL)
# ---------------------------------------------------------------- every new piece against all foreign copper
L = list(b.GetTracks()) + list(b.GetPads()); n = 0
for t in KEEP:
    if not isinstance(t, (pcbnew.PCB_TRACK, pcbnew.PCB_VIA, pcbnew.PCB_ARC)) or t.GetBoard() is None: continue
    if not any(t.m_Uuid.AsString() == q.m_Uuid.AsString() for q in L[:len(list(b.GetTracks()))]): continue
    for q in L:
        if q.GetNetCode() == t.GetNetCode(): continue
        for l in (F, B, I2):
            if t.IsOnLayer(l) and q.IsOnLayer(l) and t.GetEffectiveShape(l).Collide(q.GetEffectiveShape(l), FM(.245)): print('TOO CLOSE', t.GetNetname(), t.GetClass(), [round(z, 2) for z in P(t.GetPosition())], b.GetLayerName(l), '<->', q.GetNetname(), q.GetClass(), (q.GetParentFootprint().GetReference() + '.' + q.GetNumber()) if q.Type() == pcbnew.PCB_PAD_T else '', [round(z, 2) for z in P(q.GetPosition())]); n += 1; break
print('too close:', n); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(OUT); print('saved')
