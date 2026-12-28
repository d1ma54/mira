#!/usr/bin/python3
"""edge_comb.py IN OUT : the copper between the J101 fingers and the channels, drawn anew (28.12.2026, asked by the project manager).

Every track starts at the centre of its finger and leaves it straight up; bends and joins come only above the finger.
  ground   risers 0.3 mm from the finger centres into one line at y = 85.2, through vias 0.8/0.4 stand on that line
  +-18 V   two risers, one bridge at y = 85.2 with the via in its middle, on both sides
  pairs    centre -> up -> 45 degrees -> via; the start of the bend is the lowest one that keeps the clearances
  LINE     only the start moves to the finger centre
Before: the ends lay on the upper edge of the fingers or in their corners. Teardrops of the band are taken off; run
finish/drops_silk.py --in afterwards."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm, FM = pcbnew.ToMM, pcbnew.FromMM; F, B = pcbnew.F_Cu, pcbnew.B_Cu; KEEP = []
J = b.FindFootprintByReference('J101'); PAD = {int(p.GetNumber()): p for p in J.Pads()}
X = {n: round(mm(p.GetPosition().x), 4) for n, p in PAD.items()}; YC = {n: round(mm(p.GetPosition().y), 4) for n, p in PAD.items()}
NET = {n: p.GetNetname() for n, p in PAD.items()}; short = lambda s: s.split('/')[-1]
TOP, Y, W, R = 85.75, 85.2, .3, .3; side = lambda n: F if n <= 144 else B
V = lambda p: pcbnew.VECTOR2I(FM(p[0]), FM(p[1])); pt = lambda v: (mm(v.x), mm(v.y))
def rm(t): b.Remove(t); KEEP.append(t)
def seg(net, l, w, *pts):
    for a, c in zip(pts, pts[1:]):
        if math.dist(a, c) < 1e-4: continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(c)); t.SetWidth(FM(w)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
def arc(net, l, w, a, k, c):
    """round corner a-k-c, a and c at equal distance from the corner k"""
    ux, uy = a[0] - k[0], a[1] - k[1]; vx, vy = c[0] - k[0], c[1] - k[1]; d = math.hypot(ux, uy)
    h = math.acos(max(-1, min(1, (ux * vx + uy * vy) / d / d))) / 2; r = d * math.tan(h)
    bx, by = ux + vx, uy + vy; q = math.hypot(bx, by); s = d / math.cos(h) - r
    t = pcbnew.PCB_ARC(b); t.SetStart(V(a)); t.SetMid(V((k[0] + bx / q * s, k[1] + by / q * s))); t.SetEnd(V(c)); t.SetWidth(FM(w)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
def path(net, l, w, pts, r=R):
    """polyline with every bend rounded; the tangent length is at most r and at most 0.45 of the neighbours"""
    cur = pts[0]
    for i in range(1, len(pts) - 1):
        a, k, c = pts[i - 1], pts[i], pts[i + 1]; la, lc = math.dist(a, k), math.dist(k, c); d = min(r, .45 * la, .45 * lc)
        p = (k[0] + (a[0] - k[0]) / la * d, k[1] + (a[1] - k[1]) / la * d); q = (k[0] + (c[0] - k[0]) / lc * d, k[1] + (c[1] - k[1]) / lc * d)
        seg(net, l, w, cur, p); arc(net, l, w, p, k, q); cur = q
    seg(net, l, w, cur, pts[-1])
def via(net, x, y, d, h, top=F, bot=B):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V((x, y))); v.SetNet(b.FindNet(net))
    v.SetViaType(pcbnew.VIATYPE_THROUGH if (top, bot) == (F, B) else pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(top, bot); v.SetWidth(FM(d)); v.SetDrill(FM(h)); b.Add(v)

# ---- 1. what goes: outer ground of the band with its vias, the +-18 V bridges, signal stubs, teardrops
SIG = {short(NET[n]) for n in list(range(82, 97)) + list(range(227, 259)) + [214, 216] if NET[n] != 'GND' and 'unconn' not in NET[n] and 'LINE' not in NET[n]}
STUB = {}                                                                          # finger -> via of its signal
for t in list(b.GetTracks()):
    s = short(t.GetNetname()); a, c = pt(t.GetStart()), pt(t.GetEnd()); lo = max(a[1], c[1]); isvia = t.GetClass() == 'PCB_VIA'
    if s == 'GND':
        if isvia:
            if a[1] > 84 and (mm(t.GetWidth(F)) > .7 or (t.GetViaType() == pcbnew.VIATYPE_MICROVIA and 119 < a[0] < 125)): rm(t)
            elif a[1] > 84 and t.GetViaType() == pcbnew.VIATYPE_MICROVIA:                                   # 232, 238: onto the finger axis
                n = min((abs(X[k] - a[0]), k) for k in range(145, 289))[1]; t.SetPosition(V((X[n], a[1]))); STUB[n] = (X[n], a[1])
        elif t.GetLayer() in (F, B) and lo > 82: rm(t)
        elif t.GetLayer() == pcbnew.In1_Cu and lo > 85: rm(t)
        elif t.GetLayer() == pcbnew.In6_Cu and lo > 85 and abs(a[0] - 119.575) < .01: rm(t)
        elif t.GetLayer() == pcbnew.In6_Cu and abs(lo - 86.1) < .01:                                         # tail of 232 / 238 follows its microvia
            e = max((a, c), key=lambda p: p[1]); n = min((abs(X[k] - e[0]), k) for k in range(145, 289))[1]
            (t.SetStart if e == a else t.SetEnd)(V((X[n], e[1])))
    elif s in ('Net-(FB101-Pad1)', 'Net-(FB102-Pad1)'):
        if isvia and a[1] > 84.5: rm(t)
        elif not isvia and t.GetLayer() in (F, B) and lo > 84: rm(t)
        elif s == 'Net-(FB101-Pad1)' and not isvia and t.GetLayer() == F and abs(a[0] - 134.75) < .01 and abs(c[0] - 134.75) < .01: rm(t)
        elif s == 'Net-(FB102-Pad1)' and t.GetLayer() == pcbnew.In4_Cu and lo > 84.9:
            e = min((a, c), key=lambda p: p[1]); rm(t); path(NET[125], pcbnew.In4_Cu, W, [e, (e[0], Y - (e[0] - 134.425)), (134.425, Y)])
    elif s in SIG and not isvia and t.GetLayer() in (F, B) and lo > 84.5 and s != 'FAULT_N': rm(t)
for z in list(b.Zones()):
    if z.IsTeardropArea() and z.IsOnLayer(F) + z.IsOnLayer(B) and mm(z.GetBoundingBox().GetBottom()) > (82.05 if z.GetNetname() == 'GND' else 84.6): rm(z)
for v in b.GetTracks():
    if v.GetClass() == 'PCB_VIA' and mm(v.GetPosition().y) > 84.5 and short(v.GetNetname()) in SIG:
        for n in PAD:
            if NET[n] == v.GetNetname(): STUB[n] = pt(v.GetPosition())
GV = {n: next(pt(v.GetPosition()) for v in b.GetTracks() if v.GetClass() == 'PCB_VIA' and v.GetNetname() == 'GND' and mm(v.GetWidth(F)) < .45 and v.GetViaType() == pcbnew.VIATYPE_THROUGH
      and mm(v.GetPosition().y) > 84.5 and abs(mm(v.GetPosition().x) - X[n]) < .7) for n in (84, 87, 90, 93, 96, 104, 229, 235, 249)}

# ---- 2. ground
VIAS = [(22.725, Y), (93.775, Y), (96.175, Y), (110.625, Y), (88.725, Y), (150.775, Y), (X[73], 84.95)] + \
       [(X[n], Y) for n in (2, 5, 9, 14, 16, 20, 25, 29, 33, 36, 38, 40, 42, 44, 48, 54, 58, 60, 63, 68, 76, 101, 108, 116, 120, 124, 127, 131, 136, 140, 143)]
for x, y in VIAS: via('GND', x, y, .8, .4)
via('GND', X[71], 85.05, .5, .3)                                                   # 215: between FB of channels 3 and 11 and ARM_OK on the inner layers
def comb(l, first, last, xa=None, xb=None):
    """fingers first..last on one side: risers and the line; xa, xb: the line goes on to a via there"""
    P = [n for n in range(first, last + 1) if NET[n] == 'GND']; a, c = xa or X[P[0]], xb or X[P[-1]]; on = {round(x, 3) for x, y in VIAS if y == Y}
    x0, x1 = a, c
    for n in P:
        x = X[n]; v = round(x, 3) in on; left, right = x > a + .01, x < c - .01; k = (x, Y); e = (x, Y + R)
        if v or not (left or right): seg('GND', l, W, (x, YC[n]), k); continue
        for go, q in ((left, (x - R, Y)), (right, (x + R, Y))):
            if go: arc('GND', l, W, e, k, q)
        if left and right: seg('GND', l, W, (x, YC[n]), k)
        else:
            seg('GND', l, W, (x, YC[n]), e)
            if left: x1 = x - R
            else: x0 = x + R
    if x1 > x0: seg('GND', l, W, (x0, Y), (x1, Y))
for l, o in ((F, 0), (B, 144)):
    comb(l, 1 + o, 2 + o, xa=22.725); comb(l, 78 + o, 78 + o, xa=93.775); comb(l, 100 + o, 102 + o); comb(l, 119 + o, 121 + o)
    for p, q in ((4, 6), (8, 26), (28, 45), (47, 65), (135, 137)): comb(l, p + o, q + o)
    for n in (124, 127, 131): comb(l, n + o, n + o)
    comb(l, 139 + o, 144 + o, xb=150.775)
comb(F, 67, 77, xb=88.725); comb(B, 211, 213); comb(B, 217, 221, xb=88.725)
seg('GND', F, W, (X[71], Y), (X[71], 85.05)); seg('GND', F, W, (X[73], Y), (X[73], 84.95)); seg('GND', B, W, (X[217], Y), (X[217], 84.95)); seg('GND', B, W, (X[215], YC[215]), (X[215], 85.05))
comb(F, 80, 81); comb(B, 224, 225); comb(F, 97, 98); comb(B, 241, 242, xa=None); comb(F, 115, 117, xa=X[115] - R); comb(B, 259, 261)
comb(F, 108, 108); comb(B, 252, 252)
i1 = pcbnew.In1_Cu; ym = 86.0                                                      # 109, 110, 112: the I2C vias stand above them
for n in (109, 110, 112): via('GND', X[n], ym, .25, .1, F, i1); seg('GND', F, .15, (X[n], YC[n]), (X[n], ym))
path('GND', i1, W, [(X[108], Y), (X[108], ym), (X[116], ym), (X[116], Y)])

# ---- 3. +-18 V
for l, o in ((F, 0), (B, 144)):
    for p, q in ((122, 123), (125, 126)):
        net = NET[p]; xa, xb = X[p], X[q]
        if (l, p) == (F, 122):
            path(net, l, W, [(xa, YC[p]), (xa, Y), (xb, Y)]); path(net, l, W, [(xb, YC[q]), (xb, 84.75), (134.75, 84.75 - (134.75 - xb)), (134.75, 66.4)], .25)
            arc(net, l, W, (xb, Y + R), (xb, Y), (xb - R, Y)); arc(net, l, W, (xb, Y - .2), (xb, Y), (xb - .2, Y))
        else: path(net, l, W, [(xa, YC[p + o]), (xa, Y), (xb, Y), (xb, YC[q + o])])
        via(net, (xa + xb) / 2, Y, .5, .3) if l == F else None

# ---- 4. pairs, slow signals, single grounds: centre, up, 45 degrees, via
def dseg(p, a, c):
    dx, dy = c[0] - a[0], c[1] - a[1]; L = dx * dx + dy * dy; u = max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L)) if L else 0
    return math.dist(p, (a[0] + u * dx, a[1] + u * dy))
def free(n, w, y0, v):
    l, dx = side(n), v[0] - X[n]; pts = [(X[n], YC[n]), (X[n], y0), (v[0], y0 - abs(dx)), v]; g = 9
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA' and t.IsOnLayer(l) and t.GetNetname() != NET[n] and abs(mm(t.GetPosition().x) - X[n]) < 2 and mm(t.GetPosition().y) > 84:
            g = min(g, min(dseg(pt(t.GetPosition()), p, q) for p, q in zip(pts, pts[1:])) - mm(t.GetWidth(l)) / 2 - w / 2)
    for m in (n - 1, n + 1):
        for i in range(21): g = min(g, min(dseg((X[m] + (i - 10) * .03, TOP), p, q) for p, q in zip(pts, pts[1:])) - w / 2)
    return g
def stub(n, w, v):
    dx = abs(v[0] - X[n])
    if dx < .001: seg(NET[n], side(n), w, (X[n], YC[n]), v); return
    best = None; y0 = min(85.6, v[1] + dx + .5)
    y0 = max(min(85.6, YC[n]), v[1] + dx)
    while y0 < 86.6:
        g = free(n, w, y0, v)
        if g >= .2: best = y0; break
        y0 += .005
    if best is None: print('NO ROOM', n, NET[n], v); return
    path(NET[n], side(n), w, [(X[n], YC[n]), (X[n], best), (v[0], best - dx), v] if best - dx > v[1] + .001 else [(X[n], YC[n]), (X[n], best), v], .15)
    if best > 85.75: print('bend starts inside the finger', n, short(NET[n]), round(best, 3), 'gap', round(g, 3))
for n in sorted(STUB):
    s = short(NET[n]); w = .1 if s.startswith(('I2C', 'SLOT')) else .16 if s == 'RESET_N' else .15 if s == 'GND' else .09
    if n in (256, 257): seg(NET[n], side(n), w, (X[n], YC[n]), STUB[n])
    else: stub(n, w, STUB[n])
for n, v in GV.items(): stub(n, .1 if n in (87, 93) else .15, v)
seg(NET[216], B, .09, (X[216], YC[216]), (X[216], 85.8))
path('GND', F, .15, [(X[106], YC[106]), (X[106], 85.8), (X[106] + .55, 85.25), (X[108], 85.25)], .15)              # 106: past the clock vias to the via of 108
path('GND', F, W, [(X[114], YC[114]), (X[114], 85.8), (X[114] + .6, Y), (X[115] - .1, Y)], .15)                         # 114: past the via of RESET_N
path('GND', B, .15, [(X[226], YC[226]), (X[226], 86.02), (X[226] - .82, Y), (X[225], Y)], .15); seg('GND', B, W, (X[225] - R, Y), (X[225], Y), (X[225], Y + R))                       # 226: past the via of TX0_P
seg('GND', B, W, (X[241], Y), (X[241], Y)); path('GND', B, .15, [(109.715, 85.35), (109.865, Y), (X[241], Y)], .1); path('GND', F, .15, [(109.715, 85.35), (109.865, Y), (X[97], Y)], .1)
for n in PAD:
    if 'LINE' in NET[n]: seg(NET[n], side(n), W, (X[n], YC[n]), (X[n], 86.05))
Z = pcbnew.ZONES()                                                                # only the pours that reach the band
for z in b.Zones():
    if not z.IsTeardropArea() and not z.GetIsRuleArea() and mm(z.GetBoundingBox().GetBottom()) > 82: Z.append(z)
pcbnew.ZONE_FILLER(b).Fill(Z); b.Save(sys.argv[2]); print('saved', sys.argv[2])
