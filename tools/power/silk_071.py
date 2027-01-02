#!/usr/bin/env python3
"""silk_071.py IN.kicad_pcb OUT.kicad_pcb : as silk_070.py; more: TP101 and TP102 carry their names on the back too (the raw 24 V stands there as well), contacts 1 and 6 of J401 are marked on the front, where the plug goes in; the warning keeps its distance from 24V IN."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(HERE, 'silk_070.py')).read()
def one(a, c):
    global T
    assert T.count(a) == 1, (a, T.count(a)); T = T.replace(a, c)
one("TITLE = (((", "BACK = {'TP101': '24V IN', 'TP102': 'GND'}; TITLE = (((")
one("if (f.IsFlipped() != bool(side) and not J) or", "if (f.IsFlipped() != bool(side) and not J and not (side and n in BACK)) or")
one("        r = f.Reference(); v = f.Value(); v.SetVisible(False); t = r\n", "        if side and n in BACK: jobs.append((n, text(BACK[n], silk, side))); continue\n        r = f.Reference(); v = f.Value(); v.SetVisible(False); t = r\n")
one("    chip = [j for j in jobs if j not in first", """    if side == 0:                                               # the two ends of the programming plug
        H = integ(M + 9 * B)
        for p in J.Pads():
            if p.GetNumber() not in ('1', '6'): continue
            t = text(p.GetNumber(), silk, 0); z = box(t, .8, 0); w, h = z[2] - z[0], z[3] - z[1]; a = area(p); cx, cy = (a[0] + a[2]) / 2, (a[1] + a[3]) / 2; d9 = -1 if p.GetNumber() == '1' else 1; ok = None
            for off in np.arange(.2, 1.6, .05):
                for x, y in ((a[0] - off - w / 2, cy), (a[2] + off + w / 2, cy), (cx, cy + d9 * ((a[3] - a[1]) / 2 + off + h / 2))):
                    if ok is None and win(H, np.array([int((x - w / 2) / G)]), np.array([int((y - h / 2) / G)]), int(w / G) + 1, int(h / G) + 1)[0, 0] == 0: ok = x, y
            if ok: t.SetPosition(V(ok[0] - (z[0] + z[2]) / 2, ok[1] - (z[1] + z[3]) / 2)); put(M, ink(t), .1, 9)
            else: drop(t)
            print('mark at J401.' + p.GetNumber(), ok and [round(float(v), 2) for v in ok])
    chip = [j for j in jobs if j not in first""")
one("    for forms, size, want in TITLE:\n", "    if side == 0: [name(M, FP[n].Value(), 1.8) for n in ('TP101', 'TP102')]      # the warning must not read as one line with 24V IN\n    for forms, size, want in TITLE:\n")
one("for s in (size, 1.2, 1.0) if size > 1 else (size,):", "for s in (size, 1.2, 1.0) if size > 1 else (size if side else .9,):")
exec(T)
