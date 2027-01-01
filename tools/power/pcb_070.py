#!/usr/bin/env python3
"""pcb_070.py NETLIST.xml IN.kicad_pcb OUT.kicad_pcb : brings the card of 0.6.0 to the schematic of 0.7.0 (01.01.2027).
IN is the board of 0.6.0 before the lines were laid (pcb_060.py, copper_060.py). New parts by the table PLACE, all nets, values and order numbers again, and the copper that is drawn by hand:
fuse of the standby branch, guards of +5 V and +3.3 V, short wide gate lines of Q301, ground of U301 beside its pad, pads of U303 as TI draws them. Places are in mm from the corner of the card."""
import sys, os, math, collections, pcbnew, xml.etree.ElementTree as E
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(HERE, '../../hardware/libraries/MIRA.pretty'); NET = sys.argv.pop(1); T0 = open(os.path.join(HERE, 'copper_060.py')).read(); exec(T0[:T0.index('# ---------------------------------------------------------------- 24 V input')])
# x, y, side, angle.  Back side: 0 = pin 1 on the left, 180 = on the right, 90 = below, -90 = above (seen through the board); front the same
PLACE = {
 'F101': (20.6, 28.6, 'B', 0),                                                          # between the bus of the contacts and the diode of the standby branch
 'D203': (102.75, 4.9, 'B', 0), 'D204': (118.5, 4.9, 'B', 0),                           # beside the EN pins
 'U205': (111.3, 15.6, 'B', 90), 'R217': (110.35, 18.6, 'B', -90), 'C231': (111.3, 12.6, 'B', 90),
 'U206': (127.05, 15.6, 'B', 90), 'R218': (126.1, 18.6, 'B', -90), 'C232': (127.05, 12.6, 'B', 90),      # the same 15.75 mm to the right
 'R429': (85.75, 7.0, 'B', 90), 'R430': (89.9, 3.95, 'B', 180), 'R405': (100.75, 29.9, 'B', -90),
 'R326': (44.85, 19.0, 'B', -90),                                                      # under the gate, on the back: on the front runs the strip of +18 V
 'R404': (47.15, 14.25, 'B', 180),                                                    # 0.25 mm up: its clock line comes straight out of the hole
 'TP403': (56.5, 21.55, 'F', 0),
 'TP112': (128.5, 32.5, 'F', 0), 'TP404': (65.5, 29.0, 'F', 0), 'TP405': (68.1, 29.85, 'F', 0), 'TP406': (44.4, 31.6, 'F', 0), 'TP407': (88.6, 32.5, 'F', 0), 'TP408': (92.6, 32.5, 'F', 0),
}
r = E.parse(NET).getroot(); comp = {c.get('ref'): c for c in r.iter('comp')}; kn = lambda n: n if n[0] == '/' else n.replace('/', '{slash}'); new_ = {kn(n.get('name')): {(x.get('ref'), x.get('pin')) for x in n.iter('node')} for n in r.iter('net')}
like = b.FindFootprintByReference('C333').Reference(); moved = set(PLACE)
def put(ref, x, y, s, a):
    c = comp[ref]; lib = c.findtext('footprint').split(':')[1]; f = pcbnew.FootprintLoad(LIB, lib); f.SetFPID(pcbnew.LIB_ID('MIRA', lib)); f.SetReference(ref); b.Add(f); f.SetPosition(V(x, y))
    if s == 'B': f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a); sp = c.find('sheetpath'); f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps') + c.findtext('tstamps').split()[0])); f.SetSheetname(sp.get('names')); f.SetSheetfile(next((p.get('value') for p in c.iter('property') if p.get('name') == 'Sheetfile'), ''))
    t = f.Reference(); t.SetTextSize(like.GetTextSize()); t.SetTextThickness(like.GetTextThickness()); t.SetVisible(True); f.Value().SetVisible(False); return f
# ---------------------------------------------------------------- copper that gives way: looked up by the old nets, before the pads get the new ones
notrack(IN24, B, 24.6, 29.7); novia(IN24, (24.6, 29.95)); cut(zone(IN24, B, 25, 30.5), box(23.2, 26.9, 27.2, 32.78)); novia('GND', (20.31, 28.94), (22.03, 28.18), (128.0, 12.45)); notrack('GND', F, 20.45, 28.94); notrack('GND', F, 22.03, 28.35); notrack(IN24, F, 24.75, 29.95)
for n in ('Net-(U301-DR1L)', 'Net-(U301-DR1H)', 'Net-(Q301B-G)', 'Net-(U301-BOOT1)'):          # gate lines and boot line of U301 are drawn again, only the pieces at the chip stay
    for t in [t for t in b.GetTracks() if t.GetNetname() == n]:
        q = P(t.GetStart()) if t.Type() == VT else P(t.GetCenter())
        if t.Type() != VT and t.GetLayer() == F and q[0] > 48.2 and q[1] > 11.9 or t.Type() == VT and math.dist(q, (49.05, 12.11)) < .1 or n.endswith('BOOT1)') and t.GetLayer() == F and q[0] > 50.7: continue
        b.Remove(t); KEEP.append(t)
notrack('+3V3_AON', B, 44.6, 14.5); novia('+3V3_AON', (45.2, 14.5))                        # R405 has left
# U303: eight pads 0.1375 mm further out; the straight lines follow
f = b.FindFootprintByReference('U303'); (x, y), a = P(f.GetPosition()), f.GetOrientationDegrees(); OLD = {p.GetNumber(): P(p.GetPosition()) for p in f.Pads() if p.GetNumber()}; t = P(f.Reference().GetPosition()), f.Reference().GetTextAngle(); b.Remove(f); KEEP.append(f); g = put('U303', x, y, 'F', a); g.Reference().SetPosition(V(*t[0])); g.Reference().SetTextAngle(t[1])
NEW = {p.GetNumber(): P(p.GetPosition()) for p in g.Pads() if p.GetNumber()}; k = 0; TRK = [t for t in b.GetTracks() if t.Type() != VT]
ends = lambda t: ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd))
def pull(t, e, dx):                                       # the end e of a piece goes sideways by dx: a level piece gets longer or shorter, an upright piece and an arc move as a whole and pull the next piece
    a, c = P(t.GetStart()), P(t.GetEnd())
    if t.Type() != pcbnew.PCB_ARC_T and abs(a[1] - c[1]) < .002: next(s for q, s in ends(t) if math.dist(P(q()), e) < .01)(V(e[0] + dx, e[1])); return
    o = c if math.dist(a, e) < .01 else a; L = [q for q in TRK if q is not t and q.GetLayer() == t.GetLayer() and q.GetNetCode() == t.GetNetCode() and any(math.dist(P(z()), o) < .01 for z, s in ends(q))]; t.Move(pcbnew.VECTOR2I(FM(dx), 0)); assert L, ('ends in the air', t.GetNetname(), o)
    for q in L: pull(q, o, dx)
for n in '12345678':
    for t in [t for t in TRK if any(math.dist(P(z()), OLD[n]) < .03 for z, s in ends(t))]: pull(t, next(P(z()) for z, s in ends(t) if math.dist(P(z()), OLD[n]) < .03), NEW[n][0] - OLD[n][0]); k += 1
print('lines of U303 that follow its pads', k)
# ---------------------------------------------------------------- parts, values, nets
for ref, (x, y, s, a) in PLACE.items():
    f = b.FindFootprintByReference(ref)
    if f is None: put(ref, x, y, s, a); continue
    if f.IsFlipped() != (s == 'B'): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a); f.SetPosition(V(x, y))
print('not placed yet:', [c for c in comp if not b.FindFootprintByReference(c)])
for ref, c in comp.items():
    f = b.FindFootprintByReference(ref)
    if not f: continue
    val = c.findtext('value'); W = {q.get('name'): (q.text or '') for q in c.iter('field')}; PR = {p.get('name') for p in c.iter('property')}
    if f.GetValue() != val: f.SetValue(val)
    for k, v in W.items():
        if k in ('Reference', 'Value', 'Footprint'): continue
        if not f.HasField(k) or f.GetFieldText(k) != v: f.SetField(k, v); f.GetField(k).SetVisible(False)
    f.SetDNP('dnp' in PR); f.SetExcludedFromBOM('exclude_from_bom' in PR)
for name, L in new_.items():
    q = b.FindNet(name)
    if q is None: q = pcbnew.NETINFO_ITEM(b, name); b.Add(q)
    for ref, pin in L:
        f = b.FindFootprintByReference(ref)
        for p in f.Pads() if f else []:
            if p.GetNumber() == pin: p.SetNet(q)
at = lambda r: next(P(p.GetPosition()) for p in b.FindFootprintByReference(r.split('.')[0]).Pads() if p.GetNumber() == r.split('.')[1])
for r_ in ('F101.1', 'F101.2', 'D203.1', 'D203.2', 'U205.1', 'U205.3', 'U205.4', 'U205.5', 'U205.6', 'R217.1', 'R217.2', 'C231.1', 'C231.2', 'R429.1', 'R430.1', 'R326.1', 'R326.2', 'R405.1', 'R405.2'): print('  ', r_, tuple(round(z, 2) for z in at(r_)), next(p.GetNetname() for p in b.FindFootprintByReference(r_.split('.')[0]).Pads() if p.GetNumber() == r_.split('.')[1]))
# ---------------------------------------------------------------- fuse of the standby branch: bus of the contacts -> F101 -> D104, one straight strip each
path(IN24, B, 1.0, [at('F101.1'), (at('F101.1')[0], 33.4)]); path('Net-(D104-A)', B, 1.0, [at('F101.2'), at('D104.2')])
for y in (30.05, 30.70): path('GND', F, .5, [(22.0, y), (23.7, y)]); via('GND', (23.7, y))          # ground of the clamp D101: its two holes stood where F101 is now
# ---------------------------------------------------------------- the guards: 3.3 V from the inner layer over the capacitor to the pin, the rail from the supply area straight over the resistor to SENSE, ground beside SET
for u, rs, c, rail in (('U205', 'R217', 'C231', 'Net-(U202-IN+)'), ('U206', 'R218', 'C232', 'Net-(U204-IN+)')):
    v, g, s, z = at(c + '.1'), at(c + '.2'), at(u + '.4'), at(rs + '.2'); via('+3V3_AON', (v[0] + .9, v[1])); path('+3V3_AON', B, .3, [(v[0] + .9, v[1]), v]); path('+3V3_AON', B, .25, [v, at(u + '.5')])
    via('GND', (s[0], v[1])); path('GND', B, .25, [g, (s[0], g[1]), (s[0], v[1])], .4); path('GND', B, .25, [(s[0], v[1]), s]); path('GND', B, .25, [s, (s[0], 15.6), (at(u + '.2')[0], 15.6), at(u + '.2')], .4)
    path('Net-(%s-SENSE)' % u, B, .2, [at(u + '.3'), at(rs + '.1')]); path(rail, B, .25, [z, (z[0], 20.45)])
# the feed of BIAS: from the inductor to R215 on the front, without vias; the same at R216
for l, r_ in (('L201.2', 'R215.2'), ('L202.2', 'R216.2')): p0, p1 = at(r_), at(l); x = p0[0] + 1.05; path('Net-(U202-IN+)' if l[3] == '1' else 'Net-(U204-IN+)', F, .25, [p0, (x, p0[1]), (x, p1[1]), p1], .5)
# ---------------------------------------------------------------- gates of Q301: 0.3 mm wide, two holes per line, R326 right at the gate
DH, DL, BO = 'Net-(U301-DR1H)', 'Net-(U301-DR1L)', 'Net-(U301-BOOT1)'; yh = at('R325.2')[1]; via(DH, (48.28, 11.40), (42.55, yh)); path(DH, F, .2, [(48.28, 12.15), (48.28, 11.40)]); path(DH, B, .3, [(48.28, 11.40), (43.5, 11.40), (43.5, yh), (42.55, yh)], .6); path(DH, F, .3, [(42.55, yh), at('R325.2')])
q4, r1, r2 = at('Q301.4'), at('R326.1'), at('R326.2'); path(DL, B, .3, [(49.05, 12.11), (44.05, 12.11), (44.05, r2[1]), r2]); via('Net-(Q301B-G)', (r1[0], q4[1])); path('Net-(Q301B-G)', F, .3, [q4, (r1[0], q4[1])]); path('Net-(Q301B-G)', B, .3, [(r1[0], q4[1]), r1])
xb = at('C301.2')[0]; via(BO, (xb, 10.70), (50.65, 10.0)); path(BO, F, .2, [at('C301.2'), (xb, 10.70)]); path(BO, B, .2, [(xb, 10.70), (50.65, 10.70), (50.65, 10.0)], .5)
# ---------------------------------------------------------------- ground of U301: pad 24, pin 9 and pin 10 on one straight line with a hole 1 mm from the pad; SW2 without a neck
x = at('U301.24')[0]; via('GND', (x, 14.78)); KEEP[-1].SetWidth(FM(.5)); path('GND', F, .25, [at('U301.24'), (x, 14.78)]); path('GND', F, .25, [(x, 14.78), at('U301.9')]); path('GND', F, .25, [at('U301.9'), (x, 16.65)]); path('GND', F, .25, [(x, 16.65), (x, 17.4)]); via('GND', (x, 16.65), (x, 17.4))
path('GND', F, .25, [at('U301.10'), (at('U301.10')[0], 16.1), (x, 16.1)], .25); grow(zone('Net-(C302-Pad1)', F, 52.0, 11.8), box(51.47, 12.6, 52.02, 12.84))
for n, x, y in (('Net-(Q301A-S)', 38.75, 17.55), ('Net-(Q301A-S)', 39.6, 17.675), ('Net-(C334-Pad1)', 38.75, 19.7)): notrack(n, F, x, y)      # the snubber carries every edge of SW1: short and wide
p0 = at('R327.1'); path('Net-(Q301A-S)', F, .6, [p0, (40.0, p0[1])]); path('Net-(C334-Pad1)', F, .6, [at('R327.2'), at('C334.1')])
cut(zone('+18V', I2, 57.0, 24.0), box(52.0, 17.5, 64.4, 18.55))                          # the inner 3.3 V passes above it: a line of PG_P18 had cut the area in two
via('GND', (80.90, 23.05)); path('GND', B, .3, [at('U105.2'), (80.90, 23.05)])             # ground of the clamps of the fan signals: straight up, 1.2 mm
for t in b.GetTracks():                                          # the feedback line of U301 stands 0.12 mm higher: the sense line of +18 V and the answer of U405A pass below it
    if t.GetNetname() == 'Net-(U301-FB)':
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            q = get(); y = pcbnew.ToMM(q.y) - 50.05
            if 18.7 < y < 19.13 and t.GetClass() != 'PCB_ARC': put(pcbnew.VECTOR2I(q.x, q.y - FM(.12)))
        if t.GetClass() == 'PCB_ARC' and 18.9 < pcbnew.ToMM(t.GetMid().y) - 50.05 < 19.1: t.Move(pcbnew.VECTOR2I(0, -FM(.12)))
c1 = at('C331.1'); via('GND', (92.0, 28.95), (95.95, 28.2)); path('GND', F, .6, [(92.0, c1[1]), (92.0, 28.95)]); path('GND', F, .5, [(94.6, 28.2), (95.95, 28.2)])      # ground of the big capacitor: two holes of its own, one at each end of the pad
via('+18V', (57.12, 31.53))                                                              # one more hole in the way of +18 V to the slot, beside the pad of C314
# ---------------------------------------------------------------- holes for heat under the chips: own drill, filled and capped, so that the factory finds them
n = 0; HOT = [p for r_ in ('U101', 'U201', 'U203', 'U303') for p in b.FindFootprintByReference(r_).Pads() if p.GetNumber() in ('25', '31', '9') and p.GetSizeX() > FM(1.5)]
for t in b.GetTracks():
    if t.Type() == VT and any(p.HitTest(t.GetPosition()) for p in HOT): t.SetDrill(FM(.25)); t.SetFillingMode(pcbnew.FILLING_MODE_FILLED); t.SetCappingMode(pcbnew.CAPPING_MODE_CAPPED); n += 1
print('holes for heat', n); tb = b.GetTitleBlock(); tb.SetRevision('${VERSION}'); tb.SetDate('2027-01-02'); b.SetTitleBlock(tb)
# ---------------------------------------------------------------- every new piece and every new pad against all foreign copper
ALL = list(b.GetTracks()); L = ALL + list(b.GetPads()); mine = {t.m_Uuid.AsString() for t in KEEP if isinstance(t, pcbnew.PCB_TRACK)}; n = 0; NP = [p for p in b.GetPads() if p.GetParentFootprint().GetReference() in moved | {'U303'}]; done = set()
for t in [t for t in ALL if t.m_Uuid.AsString() in mine] + NP:
    for q in L:
        if q.GetNetCode() == t.GetNetCode() or q.GetParentFootprint() and t.GetParentFootprint() and q.GetParentFootprint().GetReference() == t.GetParentFootprint().GetReference(): continue
        for l in (F, B, I2):
            if t.IsOnLayer(l) and q.IsOnLayer(l) and t.GetEffectiveShape(l).Collide(q.GetEffectiveShape(l), FM(.215)):
                w = lambda o: o.GetNetname().split('/')[-1] + ' ' + (o.GetParentFootprint().GetReference() + '.' + o.GetNumber() if isinstance(o, pcbnew.PAD) else o.GetClass()) + ' ' + str([round(z, 2) for z in P(o.GetPosition())]); k = tuple(sorted((w(t), w(q))))
                if k not in done: done.add(k); print('TOO CLOSE', b.GetLayerName(l), *k, sep=' | ')
C = [(f, f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd), f.IsFlipped()) for f in b.GetFootprints()]
for i, (f, c, s) in enumerate(C):
    for g, d, u in C[:i]:
        if s == u and c.OutlineCount() and d.OutlineCount() and f.GetReference() != 'J101' and g.GetReference() != 'J101':
            q = pcbnew.SHAPE_POLY_SET(c); q.BooleanIntersection(d)
            if q.Area() > 1e10: print('COURTYARDS', f.GetReference(), g.GetReference(), round(q.Area() / 1e12, 2), 'mm2')
for f in b.GetFootprints():                                       # a hole in a pad of the other side
    for p in f.Pads():
        if f.GetReference() not in moved: continue
        for t in ALL:
            if t.Type() == VT and p.IsOnLayer(B if f.IsFlipped() else F) and p.GetEffectiveShape(B if f.IsFlipped() else F).Collide(t.GetEffectiveShape(F), 0): print('HOLE IN A PAD', f.GetReference() + '.' + p.GetNumber(), t.GetNetname(), [round(z, 2) for z in P(t.GetPosition())])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(OUT); print('saved')
