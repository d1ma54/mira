#!/usr/bin/env python3
"""silk_060.py IN.kicad_pcb OUT.kicad_pcb : white print of Power 0.6.0 (01.01.2027): every part has its number beside it, 1.0 mm high where there is room and 0.8 mm where there is not;
measuring places and lamps carry what they show instead of a number; name of the card, its supply and the warning that the slot is not DDR4. Everything is tried on a 0.05 mm raster: pads, frames and other names are taken places."""
import sys, math, numpy as np, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm, FM = pcbnew.ToMM, pcbnew.FromMM; X0, Y0 = 20.0, 50.05; V = lambda x, y: pcbnew.VECTOR2I(FM(float(x) + X0), FM(float(y) + Y0)); G = .05; NX, NY = int(134 / G), int(40.5 / G); ROW = 33.6
LAMP = {'D109': '24V', 'D105': 'AON', 'D301': '+18V', 'D305': '-18V', 'D401': 'RUN', 'D402': 'FAULT', 'D201': '+5V', 'D202': '+3V3'}
def area(it): q = it.GetBoundingBox(); return [mm(q.GetLeft()) - X0, mm(q.GetTop()) - Y0, mm(q.GetRight()) - X0, mm(q.GetBottom()) - Y0]
def put(M, q, m, w=1): x0, y0, x1, y1 = max(0, int((q[0] - m) / G)), max(0, int((q[1] - m) / G)), min(NX, int((q[2] + m) / G) + 1), min(NY, int((q[3] + m) / G) + 1); M[y0:y1, x0:x1] = np.maximum(M[y0:y1, x0:x1], w)
ed = pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(ed, True); E = ed.Outline(0); miss = []; count = {}
for d in [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)]: b.Remove(d)
for side, silk, cu in ((0, pcbnew.F_SilkS, pcbnew.F_Cu), (1, pcbnew.B_SilkS, pcbnew.B_Cu)):
    M = np.zeros((NY, NX), np.int32); M[:, :int(.6 / G)] = M[:, int(132.75 / G):] = M[:int(.55 / G)] = M[int(ROW / G):] = 9
    for x0, x1, y0, y1 in ((0, 2.9, 21.5, 26.2), (0, 2.9, 28.2, 32.8), (130.6, 134, 21.5, 26.2), (130.6, 134, 28.2, 32.8)): put(M, (x0, y0, x1, y1), 0, 9)      # notches of the edge
    for p in b.GetPads():
        if p.IsOnLayer(cu): put(M, area(p), .12, 9)
    for f in b.GetFootprints():
        for g in f.GraphicalItems():
            if g.GetLayer() == silk and g.GetClass() == 'PCB_SHAPE':
                q = area(g)
                if g.GetShape() == pcbnew.SHAPE_T_RECT: [put(M, z, .05, 9) for z in ((q[0], q[1], q[2], q[1] + .12), (q[0], q[3] - .12, q[2], q[3]), (q[0], q[1], q[0] + .12, q[3]), (q[2] - .12, q[1], q[2], q[3]))]
                elif g.GetShape() == pcbnew.SHAPE_T_SEGMENT and abs(q[2] - q[0]) > .3 and abs(q[3] - q[1]) > .3: [put(M, (mm(s.x) - X0, mm(s.y) - Y0) * 2, .08, 9) for s in (pcbnew.VECTOR2I(int(g.GetStart().x + (g.GetEnd().x - g.GetStart().x) * t / 40), int(g.GetStart().y + (g.GetEnd().y - g.GetStart().y) * t / 40)) for t in range(41))]
                else: put(M, q, .05, 9)
    soft = np.zeros((NY, NX), np.int32)                         # holes of vias eat the print, bodies hide it: allowed, but dear
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T: x, y = mm(t.GetPosition().x) - X0, mm(t.GetPosition().y) - Y0; put(soft, (x - .15, y - .15, x + .15, y + .15), .05)
    body = {}
    for f in b.GetFootprints():
        if f.IsFlipped() != bool(side) or f.GetReference().startswith(('J101', 'FID')): continue
        L = [area(g) for g in f.GraphicalItems() if g.GetLayer() == (pcbnew.B_Fab if side else pcbnew.F_Fab) and g.GetClass() == 'PCB_SHAPE']; L += [area(p) for p in f.Pads()]; body[f.GetReference()] = (min(q[0] for q in L), min(q[1] for q in L), max(q[2] for q in L), max(q[3] for q in L))
    for q in body.values(): put(soft, q, -.05, 1)
    J = []
    for f in b.GetFootprints():
        n = f.GetReference()
        if n not in body: continue
        r = f.Reference(); v = f.Value(); v.SetVisible(False); show = r
        if n.startswith('TP') or n in LAMP: r.SetVisible(False); show = v
        if n in LAMP: f.Value().SetVisible(False); t = pcbnew.PCB_TEXT(b); t.SetText(LAMP[n]); t.SetLayer(silk); b.Add(t); show = t
        show.SetVisible(True); show.SetLayer(silk); show.SetMirrored(bool(side)); show.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); show.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER); show.SetKeepUpright(True) if hasattr(show, 'SetKeepUpright') else None; J.append((n, f, show))
    def box(t, size, ang):
        t.SetTextSize(pcbnew.VECTOR2I(FM(size), FM(size))); t.SetTextThickness(FM(.15 if size > .9 else .12)); t.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); t.SetPosition(V(50, 20)); q = area(t); return [q[0] - 50 + .1, q[1] - 20 + .1, q[2] - 50 - .1, q[3] - 20 - .1]
    def best(n, t, sizes=((1.0, 0), (1.0, 90), (.8, 0), (.8, 90)), reach=1.1):
        q = body[n]; cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; out = None; i9, j9 = max(0, int((q[0] - reach - 7.5) / G)), max(0, int((q[1] - reach - 7.5) / G)); i8, j8 = min(NX, int((q[2] + reach + 7.5) / G)), min(NY, int((q[3] + reach + 7.5) / G)); S = integ(M[j9:j8, i9:i8]), integ(soft[j9:j8, i9:i8])
        for size, ang in sizes:
            z = box(t, size, ang); w, h = z[2] - z[0], z[3] - z[1]; xs = np.arange(q[0] - w - reach, q[2] + reach, G); ys = np.arange(q[1] - h - reach, q[3] + reach, G); xs, ys = xs[(xs > i9 * G + G) & (xs + w < i8 * G - 2 * G)], ys[(ys > j9 * G + G) & (ys + h < j8 * G - 2 * G)]
            i0, j0 = np.round(xs / G).astype(int) - i9, np.round(ys / G).astype(int) - j9; k, l = int(math.ceil(w / G)), int(math.ceil(h / G)); hard = lambda A: A[np.ix_(j0 + l, i0 + k)] - A[np.ix_(j0, i0 + k)] - A[np.ix_(j0 + l, i0)] + A[np.ix_(j0, i0)]
            H, So = hard(S[0]), hard(S[1]); X, Y = np.meshgrid(xs + w / 2, ys + h / 2); dx, dy = np.maximum(np.abs(X - cx) - (q[2] - q[0]) / 2 - w / 2, 0), np.maximum(np.abs(Y - cy) - (q[3] - q[1]) / 2 - h / 2, 0); c = np.hypot(dx, dy) * 2 + .15 * np.hypot(X - cx, Y - cy) + So * .02 + (.35 if ang else 0) + (0 if size > .9 else 3) + np.minimum(np.abs(X - cx), np.abs(Y - cy)) * .2; c[H > 0] = 1e6
            m = np.unravel_index(np.argmin(c), c.shape); free = int((c < 1e5).sum())
            if c[m] < 1e5 and (out is None or c[m] < out[0]): out = (c[m], X[m], Y[m], size, ang, free)
        return out
    integ = lambda A: np.pad(np.cumsum(np.cumsum(A, 0), 1), ((1, 0), (1, 0)))
    for forms, size, want in ((('MIRA Power ${VERSION}',), 1.5, (67, 31)), (('CUSTOM PINOUT, NOT DDR4', 'CUSTOM PINOUT\nNOT DDR4', 'CUSTOM\nPINOUT\nNOT DDR4'), 1.0, (67, 33)), (('18-30 V IN, HOT PARTS, UNPLUG FIRST', '18-30 V IN, HOT PARTS\nUNPLUG FIRST', '18-30 V IN\nHOT PARTS\nUNPLUG FIRST'), 1.0, (40, 33))):
        t = pcbnew.PCB_TEXT(b); t.SetLayer(silk); t.SetMirrored(bool(side)); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); b.Add(t); ok = None; A = integ(M)
        for s in (size, 1.2, 1.0) if size > 1 else (size,):
            for k9, text in enumerate(forms):                    # one line is best, two or three lines or standing print when there is no room for one
                for ang in (0, 90):
                    t.SetText(text); t.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T)); t.SetTextSize(pcbnew.VECTOR2I(FM(s), FM(s))); t.SetTextThickness(FM(s * .15)); t.SetPosition(V(60, 20)); q = area(t); w, h = q[2] - q[0], q[3] - q[1]; i0, j0 = np.arange(0, max(0, NX - int(w / G) - 2), 2), np.arange(0, max(0, NY - int(h / G) - 2), 2)
                    if not len(i0) or not len(j0): continue
                    k, l = int(math.ceil(w / G)), int(math.ceil(h / G)); H = A[np.ix_(j0 + l, i0 + k)] - A[np.ix_(j0, i0 + k)] - A[np.ix_(j0 + l, i0)] + A[np.ix_(j0, i0)]; X, Y = np.meshgrid(i0 * G + w / 2, j0 * G + h / 2); c = np.hypot(X - want[0], (Y - want[1]) * 2) + 25 * k9 + 40 * bool(ang); c[H > 0] = 1e6; m = np.unravel_index(np.argmin(c), c.shape)
                    if c[m] < 1e5 and (ok is None or c[m] < ok[0]): ok = (c[m], X[m], Y[m], text, ang, s)
            if ok: break
        if ok:
            t.SetText(ok[3]); t.SetTextAngle(pcbnew.EDA_ANGLE(ok[4], pcbnew.DEGREES_T)); t.SetTextSize(pcbnew.VECTOR2I(FM(ok[5]), FM(ok[5]))); t.SetTextThickness(FM(ok[5] * .15)); t.SetPosition(V(ok[1], ok[2])); d = area(t); t.Move(pcbnew.VECTOR2I(FM(float(ok[1] - (d[0] + d[2]) / 2)), FM(float(ok[2] - (d[1] + d[3]) / 2)))); put(M, area(t), .1, 9)
        else: b.Remove(t)
        print('FB'[side], forms[0], 'at', ok and [round(float(z), 1) for z in ok[1:3]], ok and (ok[3].count('\n') + 1, 'lines', ok[4]))
    room = {n: (best(n, t) or (9e9,) * 6)[5] for n, f, t in J}
    for n, f, t in sorted(J, key=lambda j: room[j[0]] if room[j[0]] < 9e9 else 0):
        r = best(n, t) or best(n, t, reach=2.4)
        if r is None: miss.append(n); t.SetVisible(False) if t.GetClass() != 'PCB_TEXT' else b.Remove(t); continue
        box(t, r[3], r[4]); t.SetPosition(V(r[1], r[2])); put(M, area(t), -.02, 9); count[r[3]] = count.get(r[3], 0) + 1
print('names by size', count, 'no room for', miss); b.Save(sys.argv[2])
