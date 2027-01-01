#!/usr/bin/env python3
"""pcb_060.py NETLIST.xml IN.kicad_pcb OUT.kicad_pcb : brings the board of 0.5.0 to the schematic of 0.6.0 (01.01.2027).
Parts: old ones off, new ones on, places by the table PLACE, nets, values, order numbers. Copper: the thin tracks of every net in LAY and of every ground or standby stub whose pad moved are taken off,
ortho/prep.py and ortho/lay.cpp lay them again; all other copper stays as it is. Places are in mm from the corner of the card."""
import sys, os, math, collections, pcbnew, xml.etree.ElementTree as E
NET, IN, OUT = sys.argv[1:4]; b = pcbnew.LoadBoard(IN); HERE = os.path.dirname(os.path.abspath(__file__)); LIB = os.path.join(HERE, '../../hardware/libraries/MIRA.pretty'); mm, FM = pcbnew.ToMM, pcbnew.FromMM; X0, Y0 = 20.0, 50.05
V = lambda x, y: pcbnew.VECTOR2I(FM(round(x + X0, 4)), FM(round(y + Y0, 4))); P = lambda v: (mm(v.x) - X0, mm(v.y) - Y0); VT = pcbnew.PCB_VIA_T; KEEP = []
GONE = ['C110', 'D103', 'JP401', 'Q103', 'Q104', 'R110', 'R111']
SWAP = ['C307', 'C228', 'U101', 'U407', 'U402', 'U403', 'J101']                     # other package, or the library footprint has changed
# x, y, side, angle.  Back side: 0 = pin 1 on the left, 180 = on the right, 90 = below, -90 = above (seen through the board); front the same
PLACE = {
 # 24 V input: the gate switch stands between the connector bus and the gate of Q101; pads for bench wires
 'Q102': (10.6, 29.4, 'F', 0), 'C101': (6.25, 29.8, 'F', 0), 'TP101': (32.0, 30.7, 'F', 0), 'TP102': (32.0, 27.45, 'F', 0), 'R125': (21.6, 14.0, 'B', 0), 'C115': (20.9, 15.4, 'B', 180),
 # lights in one row along the top edge
 'D109': (27.95, 1.6, 'F', 0), 'R126': (28.74, 4.05, 'F', 90), 'D105': (31.0, 1.6, 'F', 0), 'R120': (31.79, 4.05, 'F', 90), 'D301': (76.15, 1.6, 'F', 180), 'R309': (76.15, 3.1, 'F', 180), 'D305': (79.45, 1.6, 'F', 180), 'R329': (79.45, 3.1, 'F', 180),
 'D401': (97.35, 1.6, 'F', 180), 'D402': (97.35, 3.15, 'F', 180), 'J401': (97.35, 5.35, 'F', 0), 'R206': (111.55, 3.1, 'F', 180), 'R212': (127.3, 3.1, 'F', 180),
 # clamps of the low rails
 'D108': (27.5, 5.65, 'B', 0), 'C106': (23.9, 2.65, 'B', 0), 'D106': (116.6, 31.2, 'B', 0), 'D107': (125.6, 31.2, 'B', 0), 'C228': (121.1, 30.3, 'B', 90), 'C214': (103.35, 29.98, 'B', 0),
 # fans: protected switch, TACH lines, gate resistor
 'U104': (104.1, 15.3, 'B', 0), 'C113': (107.07, 17.85, 'B', 180), 'C114': (106.25, 11.95, 'B', 90), 'R121': (101.95, 12.5, 'B', 90), 'R123': (100.0, 14.1, 'B', -90), 'R122': (97.4, 18.1, 'B', 180), 'R112': (97.4, 19.6, 'B', 0),
 'RN101': (80.0, 28.7, 'B', -90), 'U105': (80.9, 25.4, 'B', -90), 'R124': (83.55, 25.2, 'F', 0),
 # front panel lines
 'U106': (94.5, 31.75, 'B', 180), 'RN102': (94.5, 28.9, 'B', -90), 'R407': (92.8, 26.1, 'B', -90), 'R406': (94.5, 26.1, 'B', -90), 'R408': (96.2, 26.1, 'B', -90), 'R422': (86.85, 31.3, 'B', 90), 'R428': (88.5, 31.3, 'B', 90),
 # +5 V, +3.3 V: resistor at EN, pull-down on the way; 2.2 Ohm at BIAS
 'R213': (108.35, 5.82, 'F', 180), 'R214': (124.10, 5.82, 'F', 180), 'R201': (110.0, 4.2, 'B', 0), 'R207': (125.75, 4.2, 'B', 0), 'R215': (111.4, 11.42, 'F', 0), 'R216': (127.15, 11.42, 'F', 0),
 # +18 V converter: boot and VCC capacitors at their pins, COMP short and on the front only
 'C302': (54.45, 9.75, 'F', 180), 'C307': (56.15, 11.5, 'F', 0), 'C309': (57.55, 13.45, 'F', 0), 'R306': (57.55, 15.0, 'F', 0), 'C308': (60.7, 15.0, 'F', 0),
 # -18 V converter: empty places for a snubber at D302, its thermistor on the back under D302
 'R328': (79.76, 8.75, 'F', -90), 'C338': (79.76, 12.1, 'F', -90), 'TH402': (76.6, 8.4, 'B', 90),
 # the comparator of -18 V and its resistors stand below the crowded strip between U404 and U401
 'U305': (76.5, 28.2, 'F', 0), 'C332': (78.46, 24.4, 'F', 180), 'R322': (71.1, 26.3, 'F', 0), 'R317': (71.1, 28.84, 'F', 0), 'R320': (71.1, 30.34, 'F', 180), 'R321': (71.1, 31.84, 'F', 0), 'R318': (74.22, 32.0, 'F', 0), 'R319': (77.34, 32.0, 'F', 0), 'R113': (82.6, 31.0, 'F', 0),
 # controller: series arrays at the pins, capacitors at the ADC pins, lights, watchdog
 'RN401': (79.2, 17.5, 'B', 180), 'RN402': (79.2, 20.0, 'B', 180), 'R424': (78.0, 15.25, 'B', 180), 'R425': (77.5, 22.6, 'B', 180), 'C339': (94.95, 13.3, 'B', 0), 'C413': (94.95, 14.35, 'B', 0), 'C414': (94.95, 15.4, 'B', 0),
 'R402': (97.6, 13.25, 'B', 180), 'R403': (97.6, 14.75, 'B', 180), 'R426': (97.6, 16.25, 'B', 180), 'R427': (93.75, 5.75, 'B', 0), 'R409': (93.75, 7.2, 'B', 0), 'R410': (93.75, 8.65, 'B', 0), 'C412': (92.7, 10.15, 'B', 0), 'C410': (97.35, 2.025, 'B', 0),
 # permits: the two STOP loops mirrored, each with its own buffer; U408 below U405, beside U407
 'U407': (60.15, 28.0, 'B', 90), 'C409': (62.95, 26.5, 'B', -90), 'C404': (65.45, 28.0, 'B', 0), 'U409': (73.2, 28.0, 'B', 90), 'C416': (76.0, 26.5, 'B', -90), 'R421': (68.85, 29.7, 'B', 0), 'R420': (68.85, 31.4, 'B', 0),
 # measuring places, all on the front: supplies and ground 1.5 mm, signals 1.0 mm
 'TP103': (39.0, 10.0, 'F', 0), 'TP104': (114.85, 32.42, 'F', 0), 'TP105': (120.79, 32.2, 'F', 0), 'TP106': (66.5, 31.9, 'F', 0), 'TP107': (86.0, 32.0, 'F', 0), 'TP108': (27.25, 7.75, 'F', 0), 'TP109': (31.75, 7.75, 'F', 0), 'TP110': (96.25, 32.0, 'F', 0),
 'TP111': (27.0, 22.2, 'F', 0), 'TP201': (114.12, 6.0, 'F', 0), 'TP202': (129.87, 6.0, 'F', 0), 'TP301': (42.5, 22.05, 'F', 0), 'TP302': (75.2, 24.2, 'F', 0), 'TP401': (62.25, 32.4, 'F', 0), 'TP402': (64.9, 18.2, 'F', 0), 'TP403': (56.5, 21.5, 'F', 0),
 'U408': (55.9, 27.4, 'B', 180), 'C415': (53.4, 27.91, 'B', 270), 'R301': (52.5, 29.85, 'B', 180), 'R330': (58.0, 15.9, 'B', 180), 'R114': (77.45, 31.55, 'B', 90), 'R115': (79.15, 31.55, 'B', 90), 'R116': (80.85, 31.55, 'B', 90), 'R117': (82.55, 31.55, 'B', 90), 'R423': (58.0, 14.3, 'B', 180), 'C408': (63.135, 15.95, 'B', 180), 'C407': (70.0, 15.1, 'B', 0), 'C406': (50.1, 15.72, 'B', 90), 'C228': (118.5, 32.0, 'F', 180), 'U404': (71.65, 20.5, 'B', 180),
}
# nets whose copper now belongs to the node before the shunt; the name stays with the BIAS pin
RENAME = {'Net-(U201-BIAS)': 'Net-(U202-IN+)', 'Net-(U203-BIAS)': 'Net-(U204-IN+)'}
# unchanged nets that are laid again all the same: they cross the whole card or stand in the way
LAY = ['MON_SCL', 'MON_SDA', 'STOP_A', 'STOP_B', 'UART_RX', 'UART_TX', 'Net-(J401-NRST)', 'Net-(J401-SWCLK)', 'Net-(J401-SWDIO)', 'Net-(U404A-Y)', 'Net-(U404B-Y)', 'Net-(U201-SYNC/MODE)', 'Net-(U401-PC1)', 'Net-(U305B--)', 'Net-(U101-PGTH)']
TEST = {}
# ---------------------------------------------------------------- nets of both netlists
r = E.parse(NET).getroot(); comp = {c.get('ref'): c for c in r.iter('comp')}; kn = lambda n: n if n[0] == '/' else n.replace('/', '{slash}'); short = lambda n: n.split('/')[-1] if n[0] == '/' else n.replace('{slash}', '/')
new = {kn(n.get('name')): {(x.get('ref'), x.get('pin')) for x in n.iter('node')} for n in r.iter('net')}; old = collections.defaultdict(set); [old[p.GetNetname()].add((p.GetParentFootprint().GetReference(), p.GetNumber())) for p in b.GetPads() if p.GetNumber()]
PLANE = ('GND', '+3V3_AON'); POWER = {z.GetNetname() for z in b.Zones() if not z.GetIsRuleArea()} | {'Net-(D104-K)', 'Net-(U103-SW)'} | set(RENAME.values())
moved = set(); at0 = {f.GetReference(): (P(f.GetPosition()), f.GetOrientationDegrees(), f.IsFlipped()) for f in b.GetFootprints()}
# ---------------------------------------------------------------- parts
for ref in GONE: f = b.FindFootprintByReference(ref); moved.add(ref); b.Remove(f); KEEP.append(f)
like = b.FindFootprintByReference('C333').Reference()
def put(ref, x, y, s, a):
    c = comp[ref]; lib = c.findtext('footprint').split(':')[1]; f = pcbnew.FootprintLoad(LIB, lib); f.SetFPID(pcbnew.LIB_ID('MIRA', lib)); f.SetReference(ref); b.Add(f); f.SetPosition(V(x, y))
    if s == 'B': f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a); sp = c.find('sheetpath'); f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps') + c.findtext('tstamps').split()[0])); f.SetSheetname(sp.get('names')); f.SetSheetfile(next((p.get('value') for p in c.iter('property') if p.get('name') == 'Sheetfile'), ''))
    t = f.Reference(); t.SetTextSize(like.GetTextSize()); t.SetTextThickness(like.GetTextThickness()); t.SetVisible(True); f.Value().SetVisible(False); return f
for ref in SWAP:
    f = b.FindFootprintByReference(ref); (x, y), a, s = at0[ref]; x, y, s, a = PLACE.get(ref, (x, y, 'B' if s else 'F', a)); t = P(f.Reference().GetPosition()), f.Reference().GetTextAngle(); b.Remove(f); KEEP.append(f); g = put(ref, x, y, s, a); g.Reference().SetPosition(V(*t[0])); g.Reference().SetTextAngle(t[1]); moved.add(ref) if ref not in ('U101', 'J101') else None
for ref, (x, y, s, a) in PLACE.items():
    f = b.FindFootprintByReference(ref)
    if f is None: put(ref, x, y, s, a); moved.add(ref); continue
    if ref in SWAP: continue
    if f.IsFlipped() != (s == 'B'): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetOrientationDegrees(a); f.SetPosition(V(x, y)); moved.add(ref)
for i, (x, y, s) in enumerate(((3.0, 19.0, 'F'), (130.5, 3.0, 'F'), (130.75, 19.0, 'F'), (3.5, 2.5, 'B'), (4.5, 31.25, 'B'), (130.5, 17.0, 'B')), 1):      # marks for the assembly machine: on the board only
    f = pcbnew.FootprintLoad(LIB, 'Fiducial_1mm_Mask2mm'); f.SetFPID(pcbnew.LIB_ID('MIRA', 'Fiducial_1mm_Mask2mm')); f.SetReference('FID%d' % i); f.SetValue('Fiducial'); b.Add(f); f.SetPosition(V(x, y))
    if s == 'B': f.Flip(V(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.Reference().SetVisible(False); f.Value().SetVisible(False); f.SetAttributes(pcbnew.FP_SMD | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
left = [c for c in comp if not b.FindFootprintByReference(c)]; print('not placed yet:', left)
for ref, c in comp.items():
    f = b.FindFootprintByReference(ref)
    if not f: continue
    val = c.findtext('value'); W = {q.get('name'): (q.text or '') for q in c.iter('field')}; PR = {p.get('name') for p in c.iter('property')}
    if f.GetValue() != val: f.SetValue(val)
    for k, v in W.items():
        if k in ('Reference', 'Value', 'Footprint'): continue                 # all the others the same as on the sheet, the check of the board against the sheet compares them
        if not f.HasField(k) or f.GetFieldText(k) != v: f.SetField(k, v); f.GetField(k).SetVisible(False)
    f.SetDNP('dnp' in PR); f.SetExcludedFromBOM('exclude_from_bom' in PR)
# ---------------------------------------------------------------- nets of the copper
for o, n in RENAME.items():
    if b.FindNet(n) is None: b.Add(pcbnew.NETINFO_ITEM(b, n))
    for t in list(b.GetTracks()) + list(b.Zones()):
        if t.GetNetname() == o: t.SetNet(b.FindNet(n))
for name, L in new.items():
    net = b.FindNet(name)
    if net is None: net = pcbnew.NETINFO_ITEM(b, name); b.Add(net)
    for ref, pin in L:
        f = b.FindFootprintByReference(ref)
        for p in f.Pads() if f else []:
            if p.GetNumber() == pin: p.SetNet(net)
changed = {n for n in new if new[n] != old.get(n)} | {n for n in old if n not in new} | {n for n, L in new.items() if any(q[0] in moved for q in L)}
lay = {n for n in changed if n and n not in POWER} | {n for n in new if short(n) in LAY}
# ---------------------------------------------------------------- old copper off
thin = lambda t: t.Type() != VT and t.GetWidth() < 300000
T = [t.Cast() for t in b.GetTracks()]; off = [t for t in T if t.GetNetname() in lay]
near = lambda p, q, e=.02: abs(p[0] - q[0]) < e and abs(p[1] - q[1]) < e
# stubs of planes and supplies: pieces that hang together; a piece goes when one of its pads moved or changed its net, or when a new pad stands on it
padkey = {(p.GetParentFootprint().GetReference(), p.GetNumber()): p for p in b.GetPads()}; PADS = list(b.GetPads())
def clusters(net):
    L = [t for t in T if t.GetNetname() == net and (t.Type() == VT or t.GetWidth() < (700000 if net in PLANE else 300000))]; up = list(range(len(L)))
    def root(i):
        while up[i] != i: i = up[i]
        return i
    for i, t in enumerate(L):
        for j in range(i):
            u = L[j]
            if t.GetEffectiveShape().Collide(u.GetEffectiveShape(), 0) and (t.Type() == VT or u.Type() == VT or t.GetLayer() == u.GetLayer()): up[root(i)] = root(j)
    out = collections.defaultdict(list); [out[root(i)].append(t) for i, t in enumerate(L)]; return list(out.values())
b0 = pcbnew.LoadBoard(IN); OLDP = list(b0.GetPads()); now = {(p.GetParentFootprint().GetReference(), p.GetNumber()): p.GetNetname() for p in PADS}; moved_pads = [(RENAME.get(p.GetNetname(), p.GetNetname()), p) for p in OLDP if p.GetParentFootprint().GetReference() in moved or p.GetNumber() and now.get((p.GetParentFootprint().GetReference(), p.GetNumber())) != RENAME.get(p.GetNetname(), p.GetNetname())]
hit = collections.Counter(); free = []
def clash(t, cl=.2):
    for p in PADS:
        if p.GetParentFootprint().GetReference() not in moved or p.GetNetCode() == t.GetNetCode() and t.Type() != VT: continue
        for l in (pcbnew.F_Cu, pcbnew.B_Cu):
            if t.IsOnLayer(l) and p.IsOnLayer(l) and p.GetEffectiveShape(l).Collide(t.GetEffectiveShape(l), FM(cl if p.GetNetCode() != t.GetNetCode() else .1)): return p
for n in sorted(POWER | {'Net-(D104-K)'}):
    for c in clusters(n):
        if all(t.Type() == VT for t in c) and not (n in PLANE and len(c) == 1): continue
        pads = [p for q, p in moved_pads if q == n and any(p.IsOnLayer(t.GetLayer()) and p.GetEffectiveShape(t.GetLayer()).Collide(t.GetEffectiveShape(t.GetLayer()), 0) for t in c if t.Type() != VT)]; bad = [p for p in (clash(t) for t in c) if p]
        if pads or bad: off += c; hit[n] += 1
        elif n not in PLANE and any(thin(t) for t in c): free.append((n, [tuple(round(z, 1) for z in P(t.GetPosition())) for t in c][:2]))
OFF_VIA = {('GND', 53.51, 27.9), ('+3V3', 123.85, 30.08), ('+3V3', 124.6, 30.08), ('+24V', 99.03, 18.25), ('Net-(D302-A)', 79.55, 11.2), ('Net-(D302-A)', 79.55, 12.1)}     # vias under new pads; copper_060.py puts others beside them
off += [t for t in T if t.Type() == VT and t not in off and any(t.GetNetname() == n and math.dist(P(t.GetPosition()), (x, y)) < .05 for n, x, y in OFF_VIA)]
for t in off: b.Remove(t); KEEP.append(t)
print('nets to lay', len(lay), '; pieces of copper off', len(off), '; stubs of planes off', dict(hit)); print('thin copper of supplies that stays', free)
T = [t.Cast() for t in b.GetTracks()]
for t in T:
    p = clash(t)
    if p: print('IN THE WAY', t.GetNetname(), t.GetClass(), tuple(round(z, 2) for z in P(t.GetPosition())), round(mm(t.GetWidth()) if t.Type() != VT else .6, 2), b.GetLayerName(t.GetLayer()), '<-', p.GetParentFootprint().GetReference() + '.' + p.GetNumber(), p.GetNetname())
# courtyards
C = [(f, f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd), f.IsFlipped()) for f in b.GetFootprints()]
for i, (f, c, s) in enumerate(C):
    for g, d, u in C[:i]:
        if s == u and c.OutlineCount() and d.OutlineCount() and f.GetReference() != 'J101' and g.GetReference() != 'J101':
            q = pcbnew.SHAPE_POLY_SET(c); q.BooleanIntersection(d)
            if q.Area() > 1e10: print('COURTYARDS', f.GetReference(), g.GetReference(), round(q.Area() / 1e12, 2), 'mm2')
for f in b.GetFootprints():                                       # a pad with a hole of the other side
    for p in f.Pads():
        if p.GetDrillSizeX() and f.GetReference() in moved:
            for g, c, s in C:
                if g is not f and s != f.IsFlipped() and c.Collide(p.GetPosition(), p.GetSizeX() // 2 + 50000): print('HOLE UNDER', f.GetReference(), g.GetReference())
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(OUT); print('saved')
