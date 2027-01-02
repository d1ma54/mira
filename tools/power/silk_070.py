#!/usr/bin/env python3
"""silk_070.py IN.kicad_pcb OUT.kicad_pcb : white print of Power 0.7.0 (01.01.2027). Everything is tried on a 0.05 mm raster; pads, frames, fiducials and names that are printed already are taken places.
Order: lamps and measuring places (they carry what they show), the contacts of J401, name and warnings of the card, then the number of every part, 1.0 mm high where there is room and 0.8 mm where there is not.
A name belongs to the nearest part of its kind (U303 beside a capacitor is clear, C320 beside C321 is not): every cell of the card knows the nearest part of every kind, and a name pays for every cell that belongs to another one. No lamp and no measuring place has its name under a body."""
import sys, math, numpy as np, pcbnew
from scipy.ndimage import distance_transform_edt
b = pcbnew.LoadBoard(sys.argv[1]); mm, FM = pcbnew.ToMM, pcbnew.FromMM; X0, Y0 = 20.0, 50.05; V = lambda x, y: pcbnew.VECTOR2I(FM(float(x) + X0), FM(float(y) + Y0)); G = .05; NX, NY = int(134 / G), int(40.5 / G); ROW = 33.6
LAMP = {'D109': '24V', 'D105': 'AON', 'D301': '+18V', 'D305': '-18V', 'D401': 'OK', 'D402': 'ERR', 'D201': '+5V', 'D202': '+3V3'}; SHORT = {'TP407': 'TX', 'TP408': 'RX'}; APART = {'lamp D401': -.35, 'D401': -.35, 'lamp D402': .4, 'D402': .4}; WITH = {'D109': 'R126', 'D105': 'R120', 'D301': 'R309', 'D305': 'R329', 'D201': 'R206', 'D202': 'R212'}; PINS = {'1': '3V3', '2': 'IO', '3': 'GND', '4': 'CLK', '5': 'RST', '6': 'WD'}
TITLE = ((('MIRA Power ${VERSION}',), 1.5, (67, 31)), (('POWER SLOT ONLY, NOT DDR4', 'POWER SLOT ONLY\nNOT DDR4', 'POWER SLOT\nONLY\nNOT DDR4'), 1.2, (67, 33)), (('18-30 V IN, HOT PARTS, UNPLUG FIRST', '18-30 V IN, HOT PARTS\nUNPLUG FIRST', '18-30 V IN\nHOT PARTS\nUNPLUG FIRST', 'HOT, UNPLUG FIRST', 'HOT\nUNPLUG FIRST', 'HOT\nUNPLUG\nFIRST'), 1.0, (40, 33)))
def area(it): q = it.GetBoundingBox(); return [mm(q.GetLeft()) - X0, mm(q.GetTop()) - Y0, mm(q.GetRight()) - X0, mm(q.GetBottom()) - Y0]
def ink(t):                                                     # where the letters really are; the frame KiCad gives is a third higher
    s = pcbnew.SHAPE_POLY_SET(); t.TransformTextToPolySet(s, 0, FM(.01), pcbnew.ERROR_OUTSIDE); q = s.BBox(); return [mm(q.GetLeft()) - X0, mm(q.GetTop()) - Y0, mm(q.GetRight()) - X0, mm(q.GetBottom()) - Y0]
def put(M, q, m, w=1): x0, y0, x1, y1 = max(0, int((q[0] - m) / G)), max(0, int((q[1] - m) / G)), min(NX, int((q[2] + m) / G) + 1), min(NY, int((q[3] + m) / G) + 1); M[y0:y1, x0:x1] = np.maximum(M[y0:y1, x0:x1], w)
def name(M, t, ends=.3): q = ink(t); up = abs(t.GetTextAngle().AsDegrees()) % 180 > 45; put(M, (q[0], q[1] - ends, q[2], q[3] + ends) if up else (q[0] - ends, q[1], q[2] + ends, q[3]), .12, 9)      # two names in one line do not grow together
integ = lambda A: np.pad(np.cumsum(np.cumsum(A, 0), 1), ((1, 0), (1, 0))); win = lambda A, i0, j0, k, l: A[np.ix_(j0 + l, i0 + k)] - A[np.ix_(j0, i0 + k)] - A[np.ix_(j0 + l, i0)] + A[np.ix_(j0, i0)]
def box(t, size, ang):                                          # the text as a rectangle round its place
    t.SetTextSize(pcbnew.VECTOR2I(FM(size), FM(size))); t.SetTextThickness(FM(.15 if size > .9 else .12)); t.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); t.SetPosition(V(50, 20)); q = ink(t); return [q[0] - 50, q[1] - 20, q[2] - 50, q[3] - 20]
def text(s, silk, side): t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(silk); t.SetMirrored(bool(side)); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER); b.Add(t); return t
drop = lambda t: (b.Remove(t), GONE.append(t)); miss = []; count = {}; named = False; FP = {f.GetReference(): f for f in b.GetFootprints()}; FP['J101'].Reference().SetVisible(False)
GONE = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]; [b.Remove(d) for d in GONE]      # kept in a list: a freed object takes the board down
for side, silk, cu in ((0, pcbnew.F_SilkS, pcbnew.F_Cu), (1, pcbnew.B_SilkS, pcbnew.B_Cu)):
    M = np.zeros((NY, NX), np.int32); M[:, :int(.6 / G)] = M[:, int(132.75 / G):] = M[:int(.55 / G)] = M[int(ROW / G):] = 9
    for x0, x1, y0, y1 in ((0, 2.9, 21.5, 26.2), (0, 2.9, 28.2, 32.8), (130.6, 134, 21.5, 26.2), (130.6, 134, 28.2, 32.8)): put(M, (x0, y0, x1, y1), 0, 9)      # notches of the edge
    for p in b.GetPads():
        if p.IsOnLayer(cu): put(M, area(p), .12, 9)
    for f in b.GetFootprints():
        if f.GetReference().startswith('FID') and f.IsFlipped() == bool(side): x, y = mm(f.GetPosition().x) - X0, mm(f.GetPosition().y) - Y0; put(M, (x - 1.5, y - 1.5, x + 1.5, y + 1.5), 0, 9)      # the camera wants it empty round the mark
        for g in f.GraphicalItems():
            if g.GetLayer() == silk and g.GetClass() == 'PCB_SHAPE':
                q = area(g)
                if g.GetShape() == pcbnew.SHAPE_T_RECT: [put(M, z, .05, 9) for z in ((q[0], q[1], q[2], q[1] + .12), (q[0], q[3] - .12, q[2], q[3]), (q[0], q[1], q[0] + .12, q[3]), (q[2] - .12, q[1], q[2], q[3]))]
                elif g.GetShape() == pcbnew.SHAPE_T_SEGMENT and abs(q[2] - q[0]) > .3 and abs(q[3] - q[1]) > .3: [put(M, (mm(s.x) - X0, mm(s.y) - Y0) * 2, .08, 9) for s in (pcbnew.VECTOR2I(int(g.GetStart().x + (g.GetEnd().x - g.GetStart().x) * t / 40), int(g.GetStart().y + (g.GetEnd().y - g.GetStart().y) * t / 40)) for t in range(41))]
                else: put(M, q, .05, 9)
    soft = np.zeros((NY, NX), np.int32)                         # holes of vias eat the print, bodies hide it: allowed for numbers, but dear
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T: x, y = mm(t.GetPosition().x) - X0, mm(t.GetPosition().y) - Y0; put(soft, (x - .15, y - .15, x + .15, y + .15), .05)
    body = {}; B = np.zeros((NY, NX), np.int32); W = {}; num = {}; kind = lambda n: 'name' if n.startswith(('TP', 'lamp')) or n in LAMP else 'R' if n[0] == 'R' else n.rstrip('0123456789')
    for f in b.GetFootprints():
        n = f.GetReference(); J = n == 'J401' and side == 1
        if (f.IsFlipped() != bool(side) and not J) or n.startswith(('J101', 'FID')): continue
        L = [area(g) for g in f.GraphicalItems() if g.GetLayer() == (pcbnew.B_Fab if side else pcbnew.F_Fab) and g.GetClass() == 'PCB_SHAPE']; L = ([(min(q[0] for q in L), min(q[1] for q in L), max(q[2] for q in L), max(q[3] for q in L))] if L else []) + [area(p) for p in f.Pads()]; q = (min(q[0] for q in L), min(q[1] for q in L), max(q[2] for q in L), max(q[3] for q in L))
        if J: continue                                          # its body is on the other side
        body[n] = q; num[n] = len(num) + 1
        for z in L: put(B, z, -.05); x0, y0, x1, y1 = (int(round(v / G)) for v in z); [W.setdefault(g, np.zeros((NY, NX), np.int32)).__setitem__(np.s_[max(0, y0):y1 + 1, max(0, x0):x1 + 1], num[n]) for g in (kind(n), 'all')]
    for d, r in WITH.items():                                   # a lamp and its resistor are one thing: the name may stand at either
        if d in body and r in body: p, q = body[d], body[r]; W['name'][W['R'] == num[r]] = num[d]; W['all'][W['all'] == num[r]] = num[d]; body['lamp ' + d] = (min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])); num['lamp ' + d] = num[d]
    soft += B
    for g, A in W.items(): k = distance_transform_edt(A == 0, return_distances=False, return_indices=True); W[g] = A[k[0], k[1]]      # W: the nearest part of every kind for every cell
    jobs = []
    for f in b.GetFootprints():
        n = f.GetReference()
        if n not in body: continue
        r = f.Reference(); v = f.Value(); v.SetVisible(False); t = r
        if n.startswith('TP') or n in LAMP: r.SetVisible(False); t = v
        if n in LAMP or n in SHORT: v.SetVisible(False); t = text(LAMP.get(n) or SHORT[n], silk, side)
        t.SetVisible(True); t.SetLayer(silk); t.SetMirrored(bool(side)); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER); jobs.append((n, t))
    def best(n, t, sizes=((1.0, 0), (1.0, 90), (.8, 0), (.8, 90)), reach=1.1, clean=False, least=0, near=0):
        """the cheapest free place round the part; clean: not under any body, otherwise only under its own; least: this share of the name must be nearer to its own part than to the others of its kind; near: than to any other part"""
        n = 'lamp ' + n if 'lamp ' + n in body else n; q = body[n]; cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2 + APART.get(n, 0); out = None; i9, j9 = max(0, int((q[0] - reach - 7.5) / G)), max(0, int((q[1] - reach - 7.5) / G)); i8, j8 = min(NX, int((q[2] + reach + 7.5) / G)), min(NY, int((q[3] + reach + 7.5) / G)); cut = np.s_[j9:j8, i9:i8]
        F_ = B.copy()
        if not clean: F_[max(0, int(q[1] / G)):int(q[3] / G) + 1, max(0, int(q[0] / G)):int(q[2] / G) + 1] = 0
        S = [integ(A) for A in (M[cut] + 9 * F_[cut], soft[cut], (W[kind(n)][cut] == num[n]).astype(np.int32), (W['all'][cut] == num[n]).astype(np.int32))]
        for size, ang in sizes:
            z = box(t, size, ang); w, h = z[2] - z[0], z[3] - z[1]; xs = np.arange(q[0] - w - reach, q[2] + reach, G); ys = np.arange(q[1] - h - reach, q[3] + reach, G); xs, ys = xs[(xs > i9 * G + G) & (xs + w < i8 * G - 2 * G)], ys[(ys > j9 * G + G) & (ys + h < j8 * G - 2 * G)]
            if not len(xs) or not len(ys): continue
            i0, j0 = np.round(xs / G).astype(int) - i9, np.round(ys / G).astype(int) - j9; k, l = int(math.ceil(w / G)), int(math.ceil(h / G)); H, So, O, N = (win(A, i0, j0, k, l) for A in S); O = O / (k * l); N = N / (k * l)
            X, Y = np.meshgrid(xs + w / 2, ys + h / 2); dx, dy = np.maximum(np.abs(X - cx) - (q[2] - q[0]) / 2 - w / 2, 0), np.maximum(np.abs(Y - cy) - (q[3] - q[1]) / 2 - h / 2, 0)
            c = np.hypot(dx, dy) * 2 + .15 * np.hypot(X - cx, Y - cy) + So * .02 + 6 * (1 - O) + 5 * (1 - N) + (.35 if ang else 0) + (0 if size > .9 else 3) + np.minimum(np.abs(X - cx), np.abs(Y - cy)) * .2; c[(H > 0) | (O < least) | (N < near)] = 1e6
            m = np.unravel_index(np.argmin(c), c.shape); free = int((c < 1e5).sum())
            if c[m] < 1e5 and (out is None or c[m] < out[0]): out = (c[m], X[m], Y[m], size, ang, free)
        return out
    def show(todo, ways, turns=1):
        """names one after another, those with little room first; a name that finds none goes to the front and everything is tried again"""
        room = {n: max([(best(n, t, **w) or (0,) * 6)[5] for w in ways[:1]]) for n, t in todo}; order = sorted(todo, key=lambda j: room[j[0]]); M0 = M.copy(); win_ = None
        for turn in range(turns):
            M[:] = M0; got, lost = [], []
            for n, t in order:
                r = next((r for r in (best(n, t, **w) for w in ways) if r), None)
                if r is None: lost.append((n, t)); continue
                z = box(t, r[3], r[4]); t.SetPosition(V(r[1] - (z[0] + z[2]) / 2, r[2] - (z[1] + z[3]) / 2)); got.append((t, r, z)); name(M, t)
            if win_ is None or len(lost) < len(win_[1]): win_ = got, lost, M.copy()
            if not lost: break
            order = lost + [j for j in order if j[0] not in {n for n, _ in lost}]
        got, lost, last = win_; M[:] = last
        for t, r, z in got: box(t, r[3], r[4]); t.SetPosition(V(r[1] - (z[0] + z[2]) / 2, r[2] - (z[1] + z[3]) / 2)); count[r[3]] = count.get(r[3], 0) + 1
        for n, t in lost: miss.append(n); t.SetVisible(False) if t.GetClass() != 'PCB_TEXT' else drop(t)
    first = [j for j in jobs if j[0].startswith('TP') or j[0] in LAMP]; show(first, [dict(clean=True, least=.6, near=.5), dict(clean=True, least=.6, near=.3, reach=.8), dict(clean=True, least=.5, near=.12, reach=.45), dict(clean=True, least=.6, near=.3, reach=1.8), dict(clean=True, least=.7)], 6)      # right beside it, or farther away where nothing else is near
    J = FP.get('J401')
    if J and not named:                                         # the contacts of the programming plug: one column of names beside it, on the solder side when there is no room at the plug
        T = {p.GetNumber(): (p, text(PINS[p.GetNumber()], silk, side)) for p in J.Pads() if p.GetNumber() in PINS}; way = None; H = integ(M + 9 * B)
        for sg in (-1, 1):
            for off in np.arange(.3, 2.6, .05):
                R = {}
                for k, (p, t) in T.items(): z = box(t, .8, 0); w, h = z[2] - z[0], z[3] - z[1]; a = area(p); x = a[0] - off - w / 2 if sg < 0 else a[2] + off + w / 2; y = (a[1] + a[3]) / 2; i, j = int((x - w / 2) / G), int((y - h / 2) / G); R[k] = (x, y, win(H, np.array([max(0, i)]), np.array([max(0, j)]), int(w / G) + 1, int(h / G) + 1)[0, 0])
                if all(z[2] == 0 for z in R.values()) and (way is None or off < way[0]): way = off, R
        for k, (p, t) in T.items():
            if way: z = box(t, .8, 0); t.SetPosition(V(way[1][k][0] - (z[0] + z[2]) / 2, way[1][k][1] - (z[1] + z[3]) / 2)); put(M, ink(t), .1, 9); named = True
            else: drop(t)
        print('names at J401', way and round(float(way[0]), 2))
    chip = [j for j in jobs if j not in first and (j[0][0] in 'UQLJFD' or j[0][:2] == 'TH')]; show(chip, [dict(clean=True, least=.7, near=.5), dict(clean=True, least=.7, near=.34, reach=1.8), dict(least=.5, near=.5), dict(clean=True, least=.6, near=.12, reach=.9), dict(clean=True, least=.8, reach=.95)], 3)      # chips, transistors and coils before all others
    for forms, size, want in TITLE:
        t = text('', silk, side); ok = None; A = integ(M + 9 * B)
        for s in (size, 1.2, 1.0) if size > 1 else (size,):
            for k9, form in enumerate(forms):                   # one line is best, two or three lines or standing print when there is no room for one
                for ang in (0, 90):
                    t.SetText(form); t.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); t.SetTextSize(pcbnew.VECTOR2I(FM(s), FM(s))); t.SetTextThickness(FM(s * .15)); t.SetPosition(V(60, 20)); q = ink(t); w, h = q[2] - q[0], q[3] - q[1]; i0, j0 = np.arange(0, max(0, NX - int(w / G) - 2), 2), np.arange(0, max(0, NY - int(h / G) - 2), 2)
                    if not len(i0) or not len(j0): continue
                    H = win(A, i0, j0, int(math.ceil(w / G)), int(math.ceil(h / G))); X, Y = np.meshgrid(i0 * G + w / 2, j0 * G + h / 2); c = np.hypot(X - want[0], (Y - want[1]) * 2) + 25 * k9 + 40 * bool(ang); c[H > 0] = 1e6; m = np.unravel_index(np.argmin(c), c.shape)
                    if c[m] < 1e5 and (ok is None or c[m] < ok[0]): ok = (c[m], X[m], Y[m], form, ang, s)
            if ok: break
        if ok: t.SetText(ok[3]); t.SetTextAngle(pcbnew.EDA_ANGLE(ok[4], pcbnew.DEGREES_T)); t.SetTextSize(pcbnew.VECTOR2I(FM(ok[5]), FM(ok[5]))); t.SetTextThickness(FM(ok[5] * .15)); t.SetPosition(V(ok[1], ok[2])); d = ink(t); t.Move(pcbnew.VECTOR2I(FM(float(ok[1] - (d[0] + d[2]) / 2)), FM(float(ok[2] - (d[1] + d[3]) / 2)))); name(M, t, .9)
        else: drop(t)
        print('FB'[side], forms[0], 'at', ok and [round(float(z), 1) for z in ok[1:3]], ok and (ok[3].count('\n') + 1, 'lines', ok[4]))
    show([j for j in jobs if j not in first + chip], [dict(clean=True, least=.6, near=.5), dict(clean=True, least=.6, near=.45, reach=1.8), dict(least=.5, near=.5), dict(clean=True, least=.8, near=.25, reach=.6)], 3)      # better no number than one that reads as the number of the neighbour
print('names by size', count, 'no room for', miss); b.Save(sys.argv[2])
