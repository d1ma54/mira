#!/usr/bin/env python3
"""pcb_071.py NETLIST.xml IN.kicad_pcb OUT.kicad_pcb : brings the card of 0.7.0 to 0.7.1 (02.01.2027). IN is the board of 0.7.0 with all lines laid, before the joints are rounded (ortho/emit.py with lines_070.txt).
Chokes for 75 V on the same pads, more paste under U303, U104 and L303, a capacitor of its own at both line clamps, the line of the thermistor under U201 on the inner layer, second ground holes, no copper where the panel is broken off.
Places are in mm from the corner of the card."""
import sys, os, math, pcbnew, xml.etree.ElementTree as E
HERE = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(HERE, '../../hardware/libraries/MIRA.pretty'); NET = sys.argv.pop(1); T0 = open(os.path.join(HERE, 'copper_060.py')).read(); exec(T0[:T0.index('# ---------------------------------------------------------------- 24 V input')])
AON, PA1, EF = '+3V3_AON', 'Net-(U401-PA1{slash}ADC1)', next(n for n in map(str, b.GetNetsByName()) if n.endswith('EFUSE_SHDN_N'))
# x, y, side, angle: 0 = pin 1 on the left, 180 = pin 1 on the right, seen from the front
PLACE = {'C116': (78.20, 24.40, 'B', 180), 'C117': (95.01, 31.43, 'F', 0), 'TP110': (97.20, 32.15, 'F', 0)}
NEWLIB = ('U303', 'U104', 'L201', 'L202', 'L301', 'L303')
r = E.parse(NET).getroot(); comp = {c.get('ref'): c for c in r.iter('comp')}; kn = lambda n: n if n[0] == '/' else n.replace('/', '{slash}'); nets = {kn(n.get('name')): {(x.get('ref'), x.get('pin')) for x in n.iter('node')} for n in r.iter('net')}; like = b.FindFootprintByReference('C333').Reference()
def put(ref, x, y, s, a):
    c = comp[ref]; lib = c.findtext('footprint').split(':')[1]; f = pcbnew.FootprintLoad(LIB, lib); f.SetFPID(pcbnew.LIB_ID('MIRA', lib)); f.SetReference(ref); b.Add(f); f.SetPosition(V(x, y))
    if s == 'B': f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a); sp = c.find('sheetpath'); f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps') + c.findtext('tstamps').split()[0])); f.SetSheetname(sp.get('names')); f.SetSheetfile(next((p.get('value') for p in c.iter('property') if p.get('name') == 'Sheetfile'), ''))
    t = f.Reference(); t.SetTextSize(like.GetTextSize()); t.SetTextThickness(like.GetTextThickness()); t.SetVisible(True); f.Value().SetVisible(False); return f
def gone(n, layer, *pts):                                 # every piece that runs over one of these points
    U = {}
    for q in pts:
        L = [t for t in b.GetTracks() if t.Type() != VT and t.GetNetname() == n and t.GetLayer() == layer and t.HitTest(V(*q))]; assert L, (n, q); U.update({t.m_Uuid.AsString(): t for t in L})
    for t in U.values(): b.Remove(t); KEEP.append(t)
# ---------------------------------------------------------------- footprints that changed in the library: the same place, the same pads
for ref in NEWLIB:
    f = b.FindFootprintByReference(ref); x, y = P(f.GetPosition()); old = {p.GetNumber(): (P(p.GetPosition()), p.GetSizeX(), p.GetSizeY(), p.GetLocalZoneConnection()) for p in f.Pads() if p.GetNumber()}; b.Remove(f); KEEP.append(f); g = put(ref, x, y, 'B' if f.IsFlipped() else 'F', f.GetOrientationDegrees()); n = 0
    for p in g.Pads():
        if p.GetNumber(): q = old[p.GetNumber()]; assert math.dist(P(p.GetPosition()), q[0]) < .001 and (p.GetSizeX(), p.GetSizeY()) == q[1:3], (ref, p.GetNumber()); p.SetLocalZoneConnection(q[3]); n += 1
    assert n == len(old); print(ref, g.GetFPID().GetUniStringLibId(), n, 'pads at their old places')
# ---------------------------------------------------------------- new and moved parts, values, nets
for ref, (x, y, s, a) in PLACE.items():
    f = b.FindFootprintByReference(ref)
    if f is None: put(ref, x, y, s, a)
    else: f.SetPosition(V(x, y))
print('not placed:', [c for c in comp if not b.FindFootprintByReference(c)], 'too many:', [f.GetReference() for f in b.GetFootprints() if f.GetReference() not in comp and not f.GetReference().startswith('FID')])
for ref, c in comp.items():
    f = b.FindFootprintByReference(ref); val = c.findtext('value'); W = {q.get('name'): (q.text or '') for q in c.iter('field')}; PR = {p.get('name') for p in c.iter('property')}
    if f.GetValue() != val: print('   value', ref, f.GetValue(), '->', val); f.SetValue(val)
    for k, v in W.items():
        if k in ('Reference', 'Value', 'Footprint'): continue
        if not f.HasField(k) or f.GetFieldText(k) != v: f.SetField(k, v); f.GetField(k).SetVisible(False)
    f.SetDNP('dnp' in PR); f.SetExcludedFromBOM('exclude_from_bom' in PR)
for name, L in nets.items():
    q = b.FindNet(name)
    if q is None: q = pcbnew.NETINFO_ITEM(b, name); b.Add(q); print('   new net', name)
    for ref, pin in L:
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetNumber() == pin: p.SetNet(q)
at = lambda s: next(P(p.GetPosition()) for p in b.FindFootprintByReference(s.split('.')[0]).Pads() if p.GetNumber() == s.split('.')[1])
# ---------------------------------------------------------------- U105, clamp of the fan signals: the 3.3 V comes over the pad of C116 to the hole between the pins, and only there
(x1, y1), (x2, y2) = at('C116.1'), at('C116.2'); novia(AON, (78.97, 23.55)); notrack(AON, F, 78.97, 23.9); notrack(AON, F, 77.8, 23.65); path(AON, F, .2, [(76.6, 23.65), (78.97, 23.65), (78.97, 24.4)], .3)
gone(AON, F, (76.2, 24.78), (76.229, 24.971), (76.4, 25.0), (76.677, 25.073), (76.75, 25.5))         # a second way beside the inner area
gone(AON, B, (77.5, 23.75), (79.066, 23.984), (79.3, 24.7), (79.476, 25.324), (80.2, 25.5), (80.9, 26.0))
path(AON, B, .2, [(76.5, 23.75), (x1, 23.75), (x1, y1)], .2); path(AON, B, .2, [(x1, y1), (79.3, y1), (79.3, 24.9)], .2); path(AON, B, .2, [(79.3, 24.9), (79.3, 25.4), (80.9, 25.4)], .5); path(AON, B, .4, [(80.9, 25.4), at('U105.5')]); path('GND', B, .3, [(x2, y2), (77.05, 24.4)])
def area(layers, *boxes):                                       # a place without copper
    for q in boxes:
        z = pcbnew.ZONE(b); z.SetIsRuleArea(True); s = pcbnew.LSET(); [s.AddLayer(l) for l in layers]; z.SetLayerSet(s); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(len(layers) > 1); z.SetDoNotAllowVias(len(layers) > 1); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        z.SetZoneName('panel_tab' if len(layers) > 1 else 'feed_over_C116'); z.Outline().NewOutline(); [z.Outline().Append(V(*c)) for c in box(*q)]; b.Add(z); KEEP.append(z)
area((I2,), (78.75, 24.85, 82.8, 26.85))
# ---------------------------------------------------------------- U106, clamp of the lines to the front panel: hole from the inner 3.3 V, pad of C117, hole to the pin, all on one line; the off line of the eFuse goes above TP110 and no longer round it
(x1, y1), (x2, y2) = at('C117.1'), at('C117.2'); p5, p2 = at('U106.5'), at('U106.2'); novia(AON, (94.45, 31.75)); notrack(AON, B, 94.2, 31.75)
gone(EF, F, (95.95, 29.85), (95.833, 30.383), (95.267, 30.617), (95.15, 31.6), (95.384, 32.866), (96.4, 33.1), (97.233, 32.983), (97.35, 32.62), (97.467, 32.267), (105.0, 32.15))
via(AON, (x1, 30.72), (x1, 32.13)); [v.SetWidth(FM(.5)) for v in KEEP[-2:]]; path(AON, F, .3, [(x1, 30.72), (x1, y1)]); path(AON, F, .3, [(x1, y1), (x1, 32.13)]); path(AON, B, .4, [p5, (x1, p5[1]), (x1, 32.13)], .3); grow(zone('-18V', I2, 92, 31), box(93.8, 31.25, 95.1, 32.35))
path(EF, F, .2, [(95.95, 29.5), (95.95, 30.4), (98.35, 30.4), (98.35, 32.15), (113.25, 32.15)], .4)
novia('GND', (96.8, 30.9)); gone('GND', B, (95.8, 31.75), (96.566, 31.516), (96.8, 30.93)); via('GND', (96.8, 31.0)); KEEP[-1].SetWidth(FM(.5))
path('GND', B, .3, [p2, (96.8, p2[1]), (96.8, 31.0)], .35); path('GND', F, .3, [(x2, y2), (96.8, y2), (96.8, 31.0)], .3)
# ---------------------------------------------------------------- thermistor: its line ran on the front between C203 and the ground pins of U201; now it runs on the inner layer along the edge of the 24 V area
gone(PA1, F, (102.2, 4.4), (102.054, 5.304), (100.4, 5.45), (98.484, 5.684), (98.25, 9.0), (98.162, 12.462), (97.9, 12.55), (97.638, 12.638), (97.55, 13.5))
path(PA1, I2, .2, [(102.2, 3.85), (102.2, 4.6), (98.2, 4.6), (98.2, 12.6), (97.55, 12.6), (97.55, 14.1)], .4)
# ---------------------------------------------------------------- second ground holes; holes of 0.5 mm get 0.6 mm where 0.22 mm to the neighbours stay
novia('GND', (38.7, 16.345)); notrack('GND', F, 38.7, 16.0); via('GND', (38.33, 16.35), (38.98, 16.35)); path('GND', F, .4, [at('C306.2'), (at('C306.2')[0], 16.35)]); path('GND', F, .4, [(38.33, 16.35), (38.98, 16.35)])
novia('GND', (90.4, 22.375)); via('GND', (90.3, 22.375), (90.95, 22.375))
for n, x, y in ((AON, 84.85, 6.2), ('PG_P18', 48.9, 14.5)): L = [t for t in b.GetTracks() if t.Type() == VT and t.GetNetname().endswith(n) and math.dist(P(t.GetPosition()), (x, y)) < .02]; assert len(L) == 1, (n, len(L)); L[0].SetWidth(FM(.6)); KEEP.append(L[0])
novia(AON, (73.4, 31.05)); notrack(AON, F, 73.4, 31.5)          # a hole at R318 that led nowhere
# ---------------------------------------------------------------- where the panel is broken off: no copper within 0.8 mm of the edge, on no layer
area((F, I1, I2, B), (17.9, 0, 26.4, .8), (129.2, 0, 133.5, .8), (.15, 0, .95, 22.0), (132.7, 0, 133.5, 22.0))         # the outline runs from x 0.15 to 133.5; tb = b.GetTitleBlock(); tb.SetRevision('${VERSION}'); tb.SetDate('2027-01-02'); b.SetTitleBlock(tb)
# ---------------------------------------------------------------- every new piece and every new pad against all foreign copper, courtyards, holes in pads
ALL = list(b.GetTracks()); L = ALL + list(b.GetPads()); mine = {t.m_Uuid.AsString() for t in KEEP if isinstance(t, pcbnew.PCB_TRACK)}; moved = set(PLACE) | set(NEWLIB); done = set()
for t in [t for t in ALL if t.m_Uuid.AsString() in mine] + [p for p in b.GetPads() if p.GetParentFootprint().GetReference() in moved]:
    for q in L:
        if q.GetNetCode() == t.GetNetCode() or q.GetParentFootprint() and t.GetParentFootprint() and q.GetParentFootprint().GetReference() == t.GetParentFootprint().GetReference(): continue
        for l in (F, B, I2):
            if t.IsOnLayer(l) and q.IsOnLayer(l) and t.GetEffectiveShape(l).Collide(q.GetEffectiveShape(l), FM(.215)):
                w = lambda o: o.GetNetname().split('/')[-1] + ' ' + (o.GetParentFootprint().GetReference() + '.' + o.GetNumber() if isinstance(o, pcbnew.PAD) else o.GetClass()) + ' ' + str([round(z, 2) for z in P(o.GetPosition())]); k = tuple(sorted((w(t), w(q))))
                if k not in done: done.add(k); print('TOO CLOSE', b.GetLayerName(l), *k, sep=' | ')
C = [(f, f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd), f.IsFlipped()) for f in b.GetFootprints()]
for i, (f, c, s) in enumerate(C):
    for g, d, u in C[:i]:
        if s == u and c.OutlineCount() and d.OutlineCount() and 'J101' not in (f.GetReference(), g.GetReference()):
            q = pcbnew.SHAPE_POLY_SET(c); q.BooleanIntersection(d)
            if q.Area() > 1e9: print('COURTYARDS', f.GetReference(), g.GetReference(), round(q.Area() / 1e12, 3), 'mm2')
for p in b.GetPads():
    f = p.GetParentFootprint()
    for t in ALL:
        if t.Type() == VT and t.GetDrill() > FM(.26) and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD and p.GetNumber() and any(p.IsOnLayer(l) and p.GetEffectiveShape(l).Collide(t.GetEffectiveShape(F), 0) for l in (F, B)): print('HOLE IN A PAD', f.GetReference() + '.' + p.GetNumber(), t.GetNetname(), [round(z, 2) for z in P(t.GetPosition())])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(OUT); print('saved')
