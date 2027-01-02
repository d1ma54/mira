#!/usr/bin/env python3
"""pcb_080.py NETLIST.xml IN.kicad_pcb OUT.kicad_pcb : brings the card of 0.7.1 to 0.8.0 (02.01.2027): a limiter in series with +5V (U207) and +3V3 (U208), shunts 1206, the monitors read the voltage at the slot.
Both outputs are laid alike, the second one 15.75 mm to the right. Unlike the older scripts the places are in mm of the board file."""
import sys, os, math, pcbnew, xml.etree.ElementTree as E
HERE = os.path.dirname(os.path.abspath(__file__)); T1 = open(os.path.join(HERE, 'pcb_071.py')).read(); T1 = T1[T1.index('HERE = '):]; K = T1.index('# ---------------------------------------------------------------- footprints that changed'); H1 = T1[:K]
exec(H1); X0 = Y0 = 0.0; DX = 15.75; G = 'GND'; SCL, PG5, PG3, EN3 = (next(n for n in map(str, b.GetNetsByName()) if n.endswith(e)) for e in ('/MON_SCL', '/PG_5V', '/PG_3V3', '/EN_3V3')); INP = {0: 'Net-(U202-IN+)', DX: 'Net-(U204-IN+)'}; INM = {0: 'Net-(U202-IN-)', DX: 'Net-(U204-IN-)'}; OUT_ = {0: '+5V', DX: '+3V3'}
PLACE = {}; NEWLIB = ()
NAMES = {0: dict(U='U207', RT='R219', RM='R220', RB='R221', RL='R222', RP='R223', CI='C233', CT='C234', CV='C235', CO='C236', RS='R205', MON='U202'), DX: dict(U='U208', RT='R224', RM='R225', RB='R226', RL='R227', RP='R228', CI='C237', CT='C238', CV='C239', CO='C240', RS='R211', MON='U204')}
CX, CY = 129.05, 81.16
SPOT = dict(U=(CX, CY, 270), RT=(130.385, 79.24, 180), RM=(129.365, 78.26, 180), RB=(127.75, 78.77, 270), RL=(CX, 83.09, 180), RP=(126.66, CY - .725, 0), CI=(132.35, 82.85, 0), CT=(130.97, 82.6, 270), CV=(127.13, 82.6, 270), CO=(126.0, 82.5, 270), RS=(132.57, 80.03, 270))
for dx, N in NAMES.items():
    for k, (x, y, a) in SPOT.items(): PLACE[N[k]] = (x + dx, y, 'F', a)
PLACE['C240'] = (141.9, 82.5, 'F', 270)
PLACE.update({'TP104': (135.7, 82.5, 'F', None), 'TP112': (150.9, 82.5, 'F', None), 'FID6': (151.45, 66.2, 'B', None), 'TP105': (140.36, 82.45, 'F', 0), 'C228': (138.38, 82.05, 'F', None), 'D107': (145.95, 82.3, 'B', 0), 'D205': (125.1, 71.0, 'B', 180), 'D206': (140.85, 71.0, 'B', 180)})
# ---------------------------------------------------------------- what goes: the old shunts, pours and holes of both outputs
for ref in ('R205', 'R211', 'TP105', 'D107'): f = b.FindFootprintByReference(ref); b.Remove(f); KEEP.append(f)
for z in list(b.Zones()):
    if z.GetIsRuleArea(): continue
    q = z.GetBoundingBox(); top, n = mm(q.GetTop()), z.GetNetname()
    if z.IsOnLayer(F) and (n in ('+5V', '+3V3') and top > 74 or n in INP.values() and top > 76.5): drop(z)
def sweep(n, x0, y0, x1, y1, layers=(F, B, I2), vias=True):          # all tracks and holes of a net that lie wholly inside
    k = 0
    for t in list(b.GetTracks()):
        if t.GetNetname() != n: continue
        P2 = [P(t.GetPosition())] if t.Type() == VT else [P(t.GetStart()), P(t.GetEnd())]
        if all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in P2) and (vias if t.Type() == VT else t.GetLayer() in layers): b.Remove(t); KEEP.append(t); k += 1
    assert k, (n, x0, y0)
sweep('+5V', 124, 77, 134.9, 84.0); notrack('+5V', F, 134.84, 83.5); sweep('+3V3', 139.9, 77, 147, 84.0); sweep('+3V3', 147.7, 75.6, 147.9, 76.8)
sweep(INP[0], 124.9, 77.0, 135, 80); sweep(INP[DX], 148.9, 77.0, 151, 80); sweep(INP[DX], 140.1, 77.3, 150.4, 77.96, (B,), False)
sweep(SCL, 120.9, 79.7, 136.3, 82.7); sweep(EF, 118.3, 79.5, 135.1, 82.3, (F,)); notrack(EF, F, 135.4, 79.55); novia(G, (137.99, 82.85)); notrack(G, F, 137.99, 82.5); via(G, (137.87, 82.85)); path(G, F, .2, [(137.87, 82.05), (137.87, 82.85)]); sweep('+3V3_AON', 139.0, 80.9, 140.13, 82.06, (F,), False); path('+3V3_AON', F, .2, [(140.125, 80.55), (140.125, 81.25), (138.89, 81.25), (138.89, 82.05)], .25); sweep('+3V3_AON', 138.95, 82.04, 145.06, 84.86, (F,), False)
novia(G, (125.65, 80.9), (127.5, 83.0), (141.3, 80.05), (146.05, 81.45), (146.05, 82.2), (149.9, 74.55)); notrack(G, B, 125.0, 80.9); notrack(G, B, 124.25, 80.8); notrack(G, F, 140.8, 80.05); [notrack(G, B, 146.5, y) for y in (81.45, 82.2)]
# ---------------------------------------------------------------- the net behind the shunt and before the limiter keeps the feedback lines that were +5V and +3V3
r0 = E.parse(NET).getroot()
for n in INM.values():
    q = pcbnew.NETINFO_ITEM(b, n); b.Add(q)
for dx in (0, DX):
    k = 0
    for t in b.GetTracks():
        if t.GetNetname() == OUT_[dx] and P(t.GetPosition())[1] < 77: t.SetNet(net(INM[dx])); k += 1
    print('feedback pieces renamed', INM[dx], k); assert not [z for z in b.Zones() if z.GetNetname() == OUT_[dx] and mm(z.GetBoundingBox().GetTop()) < 72]
# the new clamps give the net of the output capacitors another name in KiCad
for dx, n in ((0, 'Net-(D205-K)'), (DX, 'Net-(D206-K)')):
    q = pcbnew.NETINFO_ITEM(b, n); b.Add(q); k = 0
    for o in [*b.GetTracks(), *b.Zones()]:
        if o.GetNetname() == INP[dx]: o.SetNet(net(n)); k += 1
    print('renamed', INP[dx], n, k); INP[dx] = n
# ---------------------------------------------------------------- parts, values, nets: as in pcb_071.py
S1 = T1[T1.index('# ---------------------------------------------------------------- new and moved parts'):T1.index('# ---------------------------------------------------------------- U105, clamp')]
exec(S1)
def v5(n, *at): via(n, *at); [v.SetWidth(FM(.5)) for v in KEEP[-len(at):]]
L95 = zone(INP[0], F, 131, 75); LB = zone('+5V', B, 134.5, 82)
for dx, N in NAMES.items():
    ip, im, out = INP[dx], INM[dx], OUT_[dx]; A = lambda *p: [(x + dx, y) for x, y in p]; q = lambda k, pin: at(N[k] + '.' + str(pin))
    # current: capacitors, shunt, limiter, slot
    new(ip, F, A((130.35, 76.9), (131.7, 76.9), (131.7, 77.75), (133.45, 77.75), (133.45, 79.13), (131.65, 79.13), (131.65, 78.55), (130.35, 78.55)), L95, 97)
    new(im, F, A((131.9, 75.75), (134.0, 75.75), (134.0, 82.0), (131.4, 82.0), (131.4, 81.5), (130.15, 81.5), (130.15, 80.45), (130.6, 80.45), (130.6, 78.95), (131.2, 78.95), (131.2, 80.9), (133.7, 80.9), (133.7, 77.75), (131.9, 77.75)), L95, 96)
    path(im, F, .3, A((CX + 1, CY - .25), (131.2, CY - .25))); path(im, F, .3, [q('RT', 1), (q('RT', 1)[0], CY - .25)]); path(im, F, .5, [q('CI', 1), (q('CI', 1)[0], 81.5)])
    path(im, F, .3, A((132.6, 76.725), (133.85, 76.725), (133.85, 81.5), (132.57, 81.5)), .4)          # the last capacitor and the feedback
    path(out, F, .3, A((CX - 1, CY + .25), (127.3, CY + .25)))
    # dividers and the small parts round the chip
    path('Net-(%s-EN{slash}UVLO)' % N['U'], F, .2, [(q('RT', 2)[0], CY - .725), q('RT', 2)]); path('Net-(%s-EN{slash}UVLO)' % N['U'], F, .2, [q('RT', 2), q('RM', 1)])
    ov = 'Net-(%s-OVLO)' % N['U']; path(ov, F, .2, [q('U', 2), (q('U', 2)[0], 78.9), (q('RM', 2)[0], 78.9), q('RM', 2)], .2); path(ov, F, .2, [q('RM', 2), q('RB', 1)])
    path('Net-(%s-PGTH)' % N['U'], F, .2, [(CX - 1.1 + dx, CY - .725), q('RP', 2)])
    path('Net-(%s-ITIMER)' % N['U'], F, .2, [(CX + 1.1 + dx, CY + .725), (q('CT', 1)[0], CY + .725), q('CT', 1)], .15); path('Net-(%s-DVDT)' % N['U'], F, .2, [(CX - 1.1 + dx, CY + .725), (q('CV', 1)[0], CY + .725), q('CV', 1)], .15)
    path('Net-(%s-ILM)' % N['U'], F, .2, [q('U', 9), (q('U', 9)[0], 82.69), (q('RL', 1)[0], 82.69), q('RL', 1)], .14); path(G, F, .2, [q('U', 8), (q('U', 8)[0], 82.69), (q('RL', 2)[0], 82.69), q('RL', 2)], .14)
    hole = (129.75, 84.85) if not dx else (145.9, 84.85); path(G, F, .25, [q('CO', 2), (q('CO', 2)[0], 84.1), (q('CI', 2)[0], 84.1), q('CI', 2)], .25); [path(G, F, .25, [q(k, 2), (q(k, 2)[0], 84.1)]) for k in ('CV', 'RL', 'CT')]; path(G, F, .25, [(hole[0], 84.1), hole])
    v5(G, *A((127.15, 79.28))); path(G, F, .2, [q('RB', 2), (127.15 + dx, 79.28)])
    # power good: hole above the chip
    pg = PG3 if dx else PG5; v5(pg, *A((128.6, 79.47))); path(pg, F, .2, [q('U', 3), (q('U', 3)[0], 79.47), (128.6 + dx, 79.47)], .1)
    # the two sense lines of the monitor side by side on the back, the slot voltage straight from the pour
    if not dx: via(ip, (125.0, 77.95))
    v5(im, *A((125.6, 79.0), (132.05, 79.6))); v5(ip, *A((132.65, 80.46)))
    path(im, F, .2, A((124.375, 79.0), (125.6, 79.0))); path(im, F, .2, A((132.05, 81.5), (132.05, 79.6))); path(ip, F, .2, A((132.65, 78.6), (132.65, 80.46)))
    path(im, B, .2, A((125.6, 79.0), (125.6, 80.04), (132.05, 80.04), (132.05, 79.6)), .2); path(ip, B, .2, A((125.0, 77.95), (125.0, 80.46), (132.65, 80.46)) if not dx else A((124.375, 77.95), (125.0, 77.95), (125.0, 80.46), (132.65, 80.46)), .3)
    path(out, F, .2, A((124.375, 79.55), (126.3, 79.55)))
    via(out, *A((126.05, 77.85), (126.8, 77.85), (126.3, 78.6), (126.3, 79.4))); v5(out, *A((126.95, 78.55)))
if 1: path(INP[0], F, .2, [(124.375, 78.55), (124.375, 77.95), (125.0, 77.95)], .2) if not [t for t in b.GetTracks() if t.GetNetname() == INP[0] and t.Type() != VT and t.GetLayer() == F and 124 < P(t.GetStart())[0] < 124.7 and P(t.GetStart())[1] > 77.5] else None
for dx in (0, DX):                                              # the pins of the chip itself stand 0.2 apart
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); ls = pcbnew.LSET(); ls.AddLayer(F); z.SetLayerSet(ls); [getattr(z, 'SetDoNotAllow' + k)(False) for k in ('ZoneFills', 'Tracks', 'Vias', 'Pads', 'Footprints')]; z.SetZoneName('fine_pins'); z.Outline().NewOutline(); [z.Outline().Append(V(*c)) for c in box(CX - 1.5 + dx, CY - 1.5, CX + 1.5 + dx, CY + 1.5)]; b.Add(z); KEEP.append(z)
new('+5V', F, [(125.95, 77.5), (127.25, 77.5), (127.25, 80.0), (127.9, 81.0), (127.9, 81.66), (126.6, 81.66), (126.6, 82.3), (125.55, 82.3), (125.55, 79.45), (125.95, 79.45)], L95, 95)
new('+3V3', F, [(141.7, 77.5), (143.0, 77.5), (143.0, 80.0), (143.65, 81.0), (143.65, 81.66), (142.35, 81.66), (142.35, 82.3), (141.4, 82.3), (141.4, 82.75), (139.75, 82.75), (139.75, 82.0), (141.3, 81.5), (141.3, 79.45), (141.7, 79.45)], L95, 94)
via('+5V', (126.15, 81.3), (126.8, 81.3)); v5('+5V', (127.4, 81.25)); via('+3V3', (141.95, 81.3), (142.55, 81.3)); v5('+3V3', (143.15, 81.25)); path('+5V', F, .5, [(135.7, 82.5), (135.7, 84.85)])
grow(LB, box(125.75, 80.8, 133.5, 83.2), box(133.5, 82.0, 136.4, 84.0)); z = zone('+3V3', B, 143.4, 82); redraw(z, [(141.5, 80.8), (144.75, 80.8), (144.75, 83.5), (143.75, 84.0), (143.75, 85.05), (140.35, 85.05), (140.35, 82.0), (141.5, 82.0)]); path(G, B, .6, [at('D107.2'), (at('D107.2')[0], 84.85)])
# ---------------------------------------------------------------- the clamps in front of the limiters: in the copper of the output capacitors, the ground pad on three holes of its own
for ref, dx in (('D205', 0), ('D206', DX)):
    assert at(ref + '.1')[0] > at(ref + '.2')[0]; gx, gy = at(ref + '.2'); z = zone(INP[dx], B, 126 + dx, 74); new(G, B, box(gx - 1.35, gy - 1.3, gx + 1.35, 73.15), z, 99); via(G, *([(gx - .9, 72.75), (gx + .85, 72.75)] if dx else [(gx + .9, 72.75)]))
# ---------------------------------------------------------------- lines that ran through this place
v5(G, (125.35, 81.15)); path(G, B, .2, [(124.175, 80.03), (124.175, 81.15), (125.35, 81.15)], .25); v5(G, (141.2, 81.1)); path(G, F, .2, [(140.125, 80.05), (141.2, 80.05), (141.2, 81.1)], .25)
v5(SCL, (124.3, 82.45), (134.05, 83.52)); path(SCL, F, .2, [(120.175, 80.55), (120.175, 81.65), (124.3, 81.65), (124.3, 82.45)], .5); path(SCL, B, .2, [(124.3, 82.45), (124.3, 83.52), (134.05, 83.52)], .5); path(SCL, F, .2, [(134.05, 83.52), (134.8, 83.52), (134.8, 80.55), (135.925, 80.55)], .4)
v5(EF, (123.3, 82.25), (133.45, 84.1)); path(EF, F, .2, [(118.35, 80.85), (118.35, 82.25), (123.3, 82.25)], .4); path(EF, F, .2, [(117.95, 80.45), (118.35, 80.45), (118.35, 81.0)], .35) if not [t for t in b.GetTracks() if t.GetNetname() == EF and t.HitTest(V(118.233, 80.567)) and t.GetLayer() == F] else None
path(EF, B, .2, [(123.3, 82.25), (123.3, 84.1), (133.45, 84.1)], .5); path(EF, F, .2, [(133.45, 84.1), (133.45, 82.5), (134.35, 82.5), (134.35, 79.55), (135.925, 79.55)], .4)
v5('+3V3_AON', (138.89, 83.0)); path('+3V3_AON', F, .2, [(138.89, 83.0), (138.89, 82.05)]); path('+3V3_AON', I2, .2, [(139.5, 76.3), (139.5, 83.0), (138.89, 83.0)], .3)
via(G, (149.5, 74.5))
# ---------------------------------------------------------------- power good of +5V to TP201: between the feedback line and the +3V3 converter; two hops on the inner layer make room
novia(EF, (134.1, 73.1), (135.45, 73.1)); novia(EN3, (135.45, 72.0)); notrack(EF, I2, 134.8, 73.1); notrack(EN3, I2, 134.0, 72.0); notrack(EN3, I2, 132.3, 72.3); [notrack(EN3, I2, 132.344, 72.044)]; notrack(EN3, B, 135.45, 70.0)
v5(EF, (134.1, 73.7), (135.45, 71.9)); v5(EN3, (135.45, 71.1)); path(EN3, B, .2, [(135.45, 66.3), (135.45, 71.1)]); path(EN3, I2, .2, [(132.3, 72.6), (132.3, 72.0), (134.8, 72.0), (134.8, 71.1), (135.45, 71.1)], .3)
path(EF, B, .2, [(134.1, 73.1), (134.1, 73.7)]); path(EF, B, .2, [(135.45, 71.9), (135.45, 73.1)]); path(EF, I2, .2, [(134.1, 73.7), (135.45, 73.7), (135.45, 71.9)], .3)
n = INM[0]; gone(n, F, (133.95, 71.0), (134.375, 72.45), (134.8, 73.8)); path(n, F, .2, [(133.95, 58.8), (133.95, 73.05), (134.8, 73.05), (134.8, 74.75)], .35)
v5(PG5, (135.25, 77.5)); path(PG5, B, .2, [(128.6, 79.47), (128.6, 77.5), (135.25, 77.5)], .5); L = [t for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == G and math.dist(P(t.GetPosition()), (135.2, 57.45)) < .1]; print('hole beside U203.27', [P(t.GetPosition()) for t in L]); [b.Remove(t) or KEEP.append(t) for t in L]; notrack(G, F, 135.4, P(L[0].GetPosition())[1])
path(PG5, F, .2, [(135.25, 77.5), (135.25, 72.55), (134.5, 72.55), (134.5, 59.0), (135.3, 59.0), (135.3, 56.75), (134.12, 56.75), (134.12, 56.05)], .35)
path(PG3, B, .2, [(144.35, 79.47), (144.35, 77.6), (150.2, 77.6), (150.2, 55.1), (149.87, 55.1)], .5)
# ---------------------------------------------------------------- inner layer: -18 V gets the room below the new holes
z = next(z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == '-18V' and z.IsOnLayer(I2) and z.Outline().Contains(V(126, 81.6))); grow(z, box(123.85, 81.5, 131.0, 83.2)); z = next(z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == '+18V' and z.IsOnLayer(I2) and z.Outline().Contains(V(127, 83.8))); cut(z, box(123.6, 80.0, 131.0, 83.45))
# ---------------------------------------------------------------- for the factory: bridges at small parts in solid copper, two more chips whose mask openings stay as drawn
n = 0
for z in b.Zones():
    if not z.GetIsRuleArea() and z.GetNetname() in (*INP.values(), *INM.values(), *OUT_.values()) and (z.IsOnLayer(F) or z.IsOnLayer(B)): z.SetThermalReliefGap(FM(.25)); z.SetThermalReliefSpokeWidth(FM(.5))
for dx, N in NAMES.items():
    for k, pin in (('RT', '1'), ('RP', '1'), ('CI', '1'), ('CO', '1')):
        for p in b.FindFootprintByReference(N[k]).Pads():
            if p.GetNumber() == pin: p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_THERMAL); n += 1
x = [d for d in b.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT) and 'not at U201, U203, U301' in d.GetText()]; assert len(x) == 1; x[0].SetText(x[0].GetText().replace('not at U201, U203, U301', 'not at U201, U203, U207, U208, U301')); print('bridges', n)
tb = b.GetTitleBlock(); tb.SetRevision('${VERSION}'); tb.SetDate('2027-01-02'); b.SetTitleBlock(tb); moved = set(PLACE)
exec(T1[T1.index('# ---------------------------------------------------------------- every new piece and every new pad'):])
