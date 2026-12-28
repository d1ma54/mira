# +5 V input, U101 / U102 (1.1 V, 1.8 V), U103 / U104 (2.5 V, 2.8 V), U105 (3.3 V analogue) and the +3.3 V bulk parts, in the pattern of the +18 V filter (28.12.2026).
# Parts stand on common bars, ground vias 0.5/0.3 level with the pads, switch nodes without layer changes, no 0.1 mm supply or ground.
# Run on the board made with supply_right_2812.py: unstep.py IN OUT LOG --hand supply_left_2812.py. Millimetres.
G_ = 'GND'; P5 = '+5V'; V11 = '+1V1'; V18 = '+1V8'; V25 = '+2V5'; V28 = '+2V8'; P3 = '+3V3'; VA = '+3.3VA'; TH = (pcbnew.F_Cu, pcbnew.B_Cu)
def gone(n, x, y): o = at('v', x, y, n); area.append((o.GetNetname(), x, y)); take(o); b.Remove(o); KEEP.append(o)
def new(n, x, y, top='F', bot='B', d=.5, h=.3):      # a new via: through 0.5/0.3 or a microvia 0.25/0.1
    k = next(o for o in ITEM.values() if o.Type() == VIA and (o.TopLayer(), o.BottomLayer()) == (LAY[top], LAY[bot])); o = k.Duplicate().Cast(); o.SetNet(next(q for q in ITEM.values() if q.GetNetname().split('/')[-1] == n).GetNet())
    o.SetPosition(pcbnew.VECTOR2I(*NM((x, y)))); o.SetWidth(round(d * 1e6)); o.SetDrill(round(h * 1e6)); b.Add(o); put(o); area.append((o.GetNetname(), x, y))
    bad = [(round(g / 1e6, 3), ITEM[q[0]].GetNetname().split('/')[-1], ITEM[q[0]].GetClass()) for q, g in gaps(o).items() if ITEM[q[0]].GetNetCode() != o.GetNetCode() and g < rule(o, ITEM[q[0]], q[1]) - 2000]; say('new %s %g %g' % (n, x, y), min(bad) if bad else None)
def mic(n, x, y, side): new(n, x, y, *(('F', '1') if side == 'F' else ('6', 'B')), .25, .1)
def place(ref, pad, x, y, way, flip=False):      # pad stands at x, y and the other pad lies that way: L R U D
    f = b.FindFootprintByReference(ref); [(take(p), area.append((p.GetNetname(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6))) for p in f.Pads()]
    if flip: f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    want = dict(L=(-1, 0), R=(1, 0), U=(0, -1), D=(0, 1))[way]
    for a in (0, 90, 180, 270):
        f.SetOrientationDegrees(a); p = f.FindPadByNumber(str(pad)).GetPosition(); q = f.FindPadByNumber(str(3 - pad)).GetPosition(); d = (q.x - p.x, q.y - p.y); L = math.hypot(*d)
        if abs(d[0] / L - want[0]) + abs(d[1] / L - want[1]) < .01: break
    X_, Y_ = NM((x, y)); f.Move(pcbnew.VECTOR2I(X_ - p.x, Y_ - p.y)); [(put(p), area.append((p.GetNetname(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6))) for p in f.Pads()]
def turn(ref):
    f = b.FindFootprintByReference(ref); q = f.GetBoundingBox(False).GetCenter(); P_ = [p.GetPosition() for p in f.Pads()]; c = pcbnew.VECTOR2I((min(p.x for p in P_) + max(p.x for p in P_)) // 2, (min(p.y for p in P_) + max(p.y for p in P_)) // 2)
    T_ = [(t, COPY(t.GetPosition()), t.GetTextAngle()) for t in (f.Reference(), f.Value())]; [take(p) for p in f.Pads()]; f.Rotate(c, pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T)); [put(p) for p in f.Pads()]; [(t.SetPosition(q_), t.SetTextAngle(a_)) for t, q_, a_ in T_]
g = lambda name, l, w, pts, rads=(400000,): draw(name, l, w, G_, pts, rads)
# ---- clear the old copper
for l in 'FB1': erase(l, 21.4, 30.0, 32.0, 45.0, P5)
erase('6', 28.9, 28.4, 34.0, 31.7, P5); erase('F', 21.4, 30.0, 32.8, 44.9, G_); erase('B', 21.4, 30.0, 38.0, 44.9, G_); erase('6', 31.2, 42.7, 33.6, 46.61, G_)
erase('B', 23.2, 33, 35, 43, V11); erase('6', 21, 37, 34, 42, V11); erase('B', 28, 38.8, 34.4, 44.7, V18); erase('F', 27.7, 36.4, 36.1, 43.9, VA); erase('1', 21, 36.5, 29.2, 46.3, VA)
erase('F', 26.6, 37.2, 35.8, 46.69, P3); erase('F', 33.8, 46.1, 34.45, 46.71, P3); erase('F', 35.7, 44.9, 35.8, 46.71, P3); erase('F', 35.5, 46.4, 36.05, 46.71, P3); erase('F', 38.7, 29.3, 39.6, 29.5, P3); erase('1', 27.0, 44.5, 28.7, 46.2, P3); erase('B', 34.9, 28.7, 40.2, 43.0, P3)
erase('B', 35.3, 31.8, 38.7, 38.0, V25); erase('6', 35.7, 32.9, 37.6, 36.9, V25); erase('B', 35.8, 40.2, 37.9, 44.3, V28); erase('3', 36.0, 40.2, 37.4, 44.91, V28); erase('3', 30.38, 44.89, 36.06, 44.91, V28); erase('6', 37.2, 36.1, 41.4, 40.3, V28); erase('6', 34.9, 44.2, 36.1, 44.7, V28)
for u in ('U101', 'U102'):
    for z in ('EN', 'FB', 'SW'):
        for l in 'B6': erase(l, 21.4, 34.6, 31.2, 43.0, 'Net-(%s-%s)' % (u, z))
for n, *q in ((G_, (25.275, 30.45), (32.025, 31.6), (30.025, 33), (26.875, 34.95), (27.525, 35.6), (22.825, 37.2), (22.525, 38.9), (25.525, 42.4), (31.325, 40.2), (32.625, 35.15), (37.225, 31.05), (36.775, 33.9), (37.775, 37.95), (33.525, 42.75)),
              (P5, (23.9, 31.15), (28.95, 31.6), (23.9, 37.65), (23.9, 39.85), (27, 39.85), (28.65, 39.85)), (V11, (31.1, 37.3), (31.9, 37.4), (32.2, 38.125), (31.3125, 39.0125), (30.4, 40.1), (29.6, 40.2), (23.325, 38.9), (26.925, 40.45), (33.625, 37.15)),
              (V18, (32.1, 39.9), (33.6, 39.9), (34.25, 40.3), (32.7, 40.4), (28.15, 38.85)), (VA, (29.075, 36.55), (29.125, 37.1), (27.725, 43.85), (21.625, 44), (22.225, 44), (21.875, 46.25)), (P3, (27.025, 44.55), (28.625, 46.15), (39.525, 28.8), (39.525, 29.4), (40.075, 33.75), (39.525, 40.2)),
              (V25, (37.575, 32.95), (35.725, 36.8)), (V28, (37.305, 40.27), (36.05, 44.25)), ('Net-(U101-EN)', (25.2, 34.85), (23.95, 38.15)), ('Net-(U102-EN)', (30.05, 34.85), (28.5, 38)), ('Net-(U102-SW)', (28.8, 36.25), (27.25, 37.8)),
              ('Net-(U101-FB)', (26.25, 38.15), (24.05, 38.9), (23, 39.95)), ('Net-(U102-FB)', (31.05, 38.15), (28.9, 38.9), (27.9, 39.8))):
    for x, y in q: gone(n, x, y)
# ---- parts
B5 = 27.7; T = 30.957; V1 = 33.355
part_only('U105', .14, 0); place('D103', 1, B5, 34.592, 'L'); place('C105', 1, B5, 37.19, 'L'); place('C106', 1, B5, 39.2, 'L'); place('C140', 1, 29.192, T, 'R')
for i, (ci, cs, ren, rlo) in enumerate((('C120', 'C121', 'R110', 'R112'), ('C124', 'C125', 'R113', 'R115'))): x = 23.812 + 4.84 * i; place(ci, 1, x, T, 'R'); place(cs, 1, x, V1, 'R'); place(ren, 1, x, 34.537, 'R'); part_only(rlo, 0, .07); part_only('L10%d' % (i + 1), 0, .055)
place('C126', 1, 33.775, 40.4, 'U'); place('C127', 1, 32.125, 41.37, 'R', True); place('C141', 1, 36.115, 31.413, 'L'); place('C142', 1, 36.115, 29.2, 'L')
turn('U103'); turn('U104'); part_only('C130', .26, 0); place('C131', 1, 35.815, 36.805, 'R'); place('C132', 1, 35.815, 37.945, 'R'); part_only('C133', .36, 0)
place('D104', 1, 135.0, 28.05, 'U'); place('C107', 1, 132.9, 28.05, 'U'); place('C108', 1, 130.85, 28.05, 'U')
# ---- +5 V: in at FB103, one row at the top, one bar down to U105
new(P5, 22.8, T); new(P5, B5, T); [draw('+5V top', 'F', .5, P5, [(p, T), (q, T)]) for p, q in ((22.8, 23.775), (23.775, B5), (B5, 29.192))]; [draw('+5V bar', 'F', .5, P5, [(B5, p), (B5, q)]) for p, q in ((T, 34.592), (34.592, 37.19), (37.19, 38.835), (38.835, 39.2))]; draw('+5V U105', 'F', .5, P5, [(B5, 38.835), (29.815, 38.835)])
draw('+5V, In6', '6', .21, P5, [(B5, T), (31.443, T), (33.9536, 28.4464)], (500000,))
for i, u in enumerate(('U101', 'U102')):
    d = 4.84 * i; X = 23.812 + d; EN, FB, SW = ('Net-(%s-%s)' % (u, z) for z in ('EN', 'FB', 'SW'))
    draw(u + ' +5V via', 'B', .5, P5, [((22.8, B5)[i], T), (X, T)]); draw(u + ' +5V', 'B', .4, P5, [(X, T), (X, 34.537), (25.515 + d, 36.24), (26.233 + d, 36.24)], (300000, 400000))
    new(G_, 25.637 + d, V1); g(u + ' input ground', 'B', .5, [(25.637 + d, T), (25.637 + d, V1)]); g(u + ' small cap', 'B', .4, [(24.832 + d, V1), (25.637 + d, V1)])
    mic(EN, 25.462 + d, 34.537, 'B'); mic(EN, 23.957 + d, 38.14, 'B'); draw(EN, '6', .24, EN, [(25.462 + d, 34.537), (25.462 + d, 35.4), (23.957 + d, 36.905), (23.957 + d, 38.14)], (400000, 400000))
    mic(FB, 26.233 + d, 38.14, 'B'); mic(FB, 24.065 + d, 39.35, 'B'); draw(FB, '6', .16, FB, [(26.233 + d, 38.14), (25.275 + d, 38.14), (24.065 + d, 39.35)], (400000,)); draw(FB, 'B', .16, FB, [(24.065 + d, 39.35), (24.065 + d, 39.48), (23.425 + d, 40.12), (23.425 + d, 40.23)], (100000,))
draw('U101 SW', 'B', .4, 'Net-(U101-SW)', [(23.957, 36.24), (22.75, 36.24), (22.75, 40.9), (23.845, 41.995), (23.845, 42.925)], (500000, 500000, 500000)); draw('U102 SW', 'B', .4, 'Net-(U102-SW)', [(28.797, 36.24), (27.5, 36.24), (27.5, 40.545), (28.785, 41.83), (28.785, 42.925)], (500000, 500000, 500000))
# ---- ground of the +5 V side
g('D103', 'F', .4, [(24.4, 34.592), (25.637, V1)]); smooth('C140', 'F', .5, G_, (31.017, T), (30.477, V1)); g('U105', 'F', .5, [(30.477, V1), (30.477, 34.235), (29.815, 34.235)])
for y in (37.19, 39.2): new(G_, 25.09, y); g('C105 C106 %g' % y, 'F', .5, [(25.875, y), (25.09, y)])
g('U101', 'B', .4, [(23.957, 37.19), (25.09, 37.19)]); g('U101 divider', 'B', .3, [(24.065, 40.23), (24.46, 40.23), (25.09, 39.66), (25.09, 37.19)], (300000, 300000))
new(G_, 31.28, 37.19); g('U102', 'B', .4, [(28.797, 37.19), (31.28, 37.19)]); g('U102 divider', 'B', .3, [(28.905, 40.23), (29.3, 40.23), (29.94, 39.65), (29.94, 37.19)], (300000, 300000))
# ---- +1.1 V and +1.8 V: vias in a column at the coil and in a grid at the capacitors, sense lines from the vias
for y in (41.5, 42.15, 42.8): new(V11, 25.95, y); draw('L101 %g' % y, 'B', .4, V11, [(25.95, y), (26.845, y)])
for x in (31.65, 32.35):
    for y in (32.6, 33.25, 33.9): new(V11, x, y)
mic(V11, 23.425, 39.35, 'B'); draw('+1V1 sense', '6', .2, V11, [(23.425, 39.35), (25.575, 41.5), (25.95, 41.5)], (400000,))
for x in (31.475, 32.125, 32.775): new(V18, x, 40.4)
mic(V18, 28.265, 39.35, 'B'); draw('+1V8 sense', '6', .2, V18, [(28.265, 39.35), (29.315, 40.4), (31.475, 40.4)], (400000,)); draw('C127', 'F', .5, V18, [(32.125, 41.37), (32.125, 40.4)]); [draw('+1V8 row', 'F', .5, V18, [(32.125, 40.4), (x, 40.4)]) for x in (31.475, 32.775)]
for name, l, x, y in (('C122', 'B', 32.4, 31.413), ('C123', 'B', 32.4, 35.163), ('C126', 'B', 32.4, 38.576)): new(G_, x, y); g(name, l, .5, [(33.775, y), (x, y)])
D412 = 'Net-(D412-K1{slash}A2)'; erase('1', 29.4, 38.7, 37.3, 43.3, D412); draw('D412 beside it', '1', .1, D412, [(37.65, 38.8), (37.2, 38.8), (34.4, 41.6), (31.1, 41.6), (29.45, 43.25)], (500000, 500000)); new(G_, 33.95, 42.4); g('C127', 'F', .5, [(33.95, 41.37), (33.95, 42.4)]); g('C141', 'F', .5, [(34.29, 31.413), (32.4, 31.413)]); new(G_, 32.25, 29.2); g('C142', 'F', .5, [(33.411, 29.2), (32.25, 29.2)])
# ---- +3.3 V analogue: capacitors on the tab of U105, one straight track to the plane
draw('U105 tab', 'F', .4, VA, [(29.815, 36.535), (36.115, 36.535)]); draw('C141 C142', 'F', .4, VA, [(36.115, 36.535), (36.115, 29.2)])
for e in (-.3, 0, .3): mic(VA, 29.815 + e, 36.535 - e, 'F')
for x in (22.1, 21.45, 20.8): new(VA, x, 44.25)
draw('+3.3VA, In1', '1', .5, VA, [(30.115, 36.235), (22.1, 44.25)]); draw('+3.3VA row', '1', .5, VA, [(22.1, 44.25), (20.8, 44.25)])
# ---- U103, 2.5 V
new(P3, 39.8, 29.4); draw('+3V3 U103', 'B', .3, P3, [(39.8, 29.4), (37.41, 29.4), (35.745, 31.065)], (500000,)); smooth('C130 U103', 'B', .3, P3, (35.745, 31.065), (35.815, 32.788)); draw('U103 EN', 'B', .3, P3, [(37.715, 29.4), (37.715, 32.788)])
new(G_, 36.765, 33.9); g('U103', 'B', .3, [(36.765, 31.065), (36.765, 33.9)])
draw('+2V5 bar', 'B', .3, V25, [(35.815, 35.062), (35.815, 37.945)]); mic(V25, 35.815, 35.062, 'B'); draw('+2V5, In6', '6', .2, V25, [(35.815, 35.062), (37.513, 35.062), (38.675, 33.9), (38.675, 31.85)], (400000, 400000))
new(G_, 37.6, 37.945); smooth('C131', 'B', .4, G_, (37.465, 36.805), (37.6, 37.945)); g('C132', 'B', .3, [(36.455, 37.945), (37.6, 37.945)])
# ---- U104, 2.8 V
via('D412', D412, 37.2, 38.8, 37.65, 38.8); knot('B', D412, 37.2, 38.8, 37.65, 38.8)
g('C133 U104', 'B', .3, [(36.865, 37.945), (36.865, 40.268)])
new(P3, 39.69, 40.268); draw('+3V3 U104', 'B', .3, P3, [(39.69, 40.268), (37.815, 40.268), (37.815, 41.4), (35.915, 41.4), (35.915, 40.268)], (300000,)); smooth('C133', 'B', .3, P3, (35.845, 38.825), (35.915, 40.268))
new(V28, 35.845, 44.245); smooth('+2V8', 'B', .3, V28, (35.915, 42.543), (35.845, 44.245)); new(V28, 38.6, 39.45); draw('+2V8, In3', '3', .3, V28, [(38.6, 39.45), (35.845, 42.205), (35.845, 44.9), (30.3875, 44.9)], (500000, 400000))
draw('+2V8, In6', '6', .1, V28, [(41.3786, 36.1964), (38.6, 38.975), (38.6, 39.45)], (300000,)); draw('+2V8 C135, In6', '6', .1, V28, [(35.845, 44.245), (35.38, 44.245), (34.975, 44.65)], (200000,))
new(G_, 37.0, 42.6); g('C134', 'B', .3, [(37.0, 42.6), (37.0, 43.2), (37.495, 43.695), (37.495, 44.245)], (200000, 200000)); erase('6', 37.4, 44.2, 37.5, 48.1, G_); gone(G_, 37.475, 44.3); gone(G_, 37.475, 48)
# ---- +3.3 V bulk parts at the bead FB104
[draw('+3V3 bar', 'F', .5, P3, [(p, 28.05), (q, 28.05)]) for p, q in ((138.062, 135.0), (135.0, 132.9), (132.9, 130.85))]
for x, y in ((135.0, 24.75), (132.9, 26.225), (130.85, 26.225)): new(G_, x, 25.45); g('row %g' % x, 'F', .5, [(x, y), (x, 25.45)])
# ---- the ground of U402 beside it, the same way
gone(G_, 38.875, 36.65); erase('B', 38.8, 35.8, 39.7, 36.8, G_); new(G_, 38.875, 35.938); g('U402', 'B', .3, [(39.565, 35.938), (38.875, 35.938)])
# ---- teardrops left without their via
for z in list(b.Zones()):
    if z.IsTeardropArea() and z.GetNetname().split('/')[-1] in (G_, P5, V11, V18, VA, P3) and 21 < z.GetBoundingBox().GetCenter().x / 1e6 < 40 and 28 < z.GetBoundingBox().GetCenter().y / 1e6 < 45: b.Remove(z); KEEP.append(z)
