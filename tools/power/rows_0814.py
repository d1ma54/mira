"""Power 0.8.14: резисторы и конденсаторы над U401 стоят общими рядами (y 57,25; 58,7; 60,15), C412 — под R401, на той же линии сброса; +3V3_AON идёт цепочкой R411, R412, C403, C402, C401 и в U401 — по правке руководителя проекта. Потом вся заливка.
Запуск: rows_0814.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F, I, B = pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
A, G, OSC, SH, CWD, RES, RST, LED = "+3V3_AON", "GND", "Net-(U401-PC14)", "/+5 V and +3.3 V rails/EFUSE_SHDN_N", "Net-(U403-CWD)", "Net-(U403-~{RESET})", "Net-(J401-NRST)", "Net-(U401-PC3)"; PB, U4, PC2, PF1 = "Net-(U401-PB8)", "Net-(U404B-B)", "Net-(U401-PC2)", "Net-(U401-PF1)"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
GONE = [(A, B, (103.5, 56.2, 105.95, 62.4)), (A, B, (110.2, 57.6, 110.4, 58.6)), (A, I, (104.8, 58.84, 104.9, 59.35)), (G, B, (107.1, 58.5, 107.9, 60.1)), (G, B, (101.6, 60.0, 102.5, 60.4)), (G, B, (113.5, 55.75, 114.1, 60.3)), (OSC, B, (105.7, 57.3, 106.45, 61)), (SH, B, (105.7, 52.4, 107.05, 56.6)),
        (CWD, B, (101.1, 57.1, 102.5, 57.9)), (RES, B, (102.4, 58.5, 103.3, 61.1)), (RES, F, (103.1, 61.0, 104.81, 61.75)), (RST, B, (108.6, 58.0, 109.55, 59.1)), (RST, B, (111.8, 60.1, 111.95, 61.15)), (LED, B, (110.8, 58.6, 113, 62.4)), (PB, B, (98.8, 65.2, 101.5, 65.4)), (U4, B, (94.7, 65.2, 97.2, 65.4)), (PC2, B, (110.3, 57.2, 113, 62.4)), (PF1, B, (108, 61, 108.5, 62.4))]
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and any(t.GetNetname() == n and t.GetLayer() == l and inside(t, r) for n, l, r in GONE):
        b.Delete(t)
MOVE = {(A, 110.275, 57.655): (110.3, 57.655), (RES, 103.2, 61.05): (103.3, 61.05), (G, 107.875, 59.41): (107.875, 59.425), (PF1, 108.1, 61.05): (108.1, 61.075)}
for (n, x, y), new in MOVE.items():
    v = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == n and math.dist((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), (x, y)) < .01]; assert len(v) == 1, (n, x, y); v[0].SetPosition(P(new))
for ref, x, y in (("R411", 103.3, 57.25), ("R412", 103.3, 58.7), ("C401", 103.3, 60.15), ("C403", 106.4, 58.7), ("C402", 106.4, 60.15), ("R429", 105.75, 57.0), ("R401", 109.5, 58.7), ("C412", 109.5, 60.15), ("R424", 97.5, 65.3)):
    b.FindFootprintByReference(ref).SetPosition(P((x, y)))


def line(n, l, w, *pts):
    for a, e in zip(pts, pts[1:]):
        if math.dist(a, e) < 1e-3:
            continue
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(a)); t.SetEnd(P(e)); t.SetWidth(MM(w)); t.SetLayer(l); t.SetNet(b.FindNet(n)); b.Add(t)


def arc(n, l, w, a, m, e):
    t = pcbnew.PCB_ARC(b); t.SetStart(P(a)); t.SetMid(P(m)); t.SetEnd(P(e)); t.SetWidth(MM(w)); t.SetLayer(l); t.SetNet(b.FindNet(n)); b.Add(t)


def route(n, l, w, pts, radii):
    """прямые от точки к точке, направление не меняется, в изломах дуги, касательные к обеим прямым"""
    at = pts[0]
    for a, c, e, R in zip(pts, pts[1:], pts[2:], radii):
        u, v = [((q[0] - c[0]) / math.dist(q, c), (q[1] - c[1]) / math.dist(q, c)) for q in (a, e)]; h = math.acos(u[0] * v[0] + u[1] * v[1]) / 2; d = R / math.tan(h)
        s, f = (c[0] + u[0] * d, c[1] + u[1] * d), (c[0] + v[0] * d, c[1] + v[1] * d); m = (u[0] + v[0], u[1] + v[1]); q = R * (1 / math.sin(h) - 1) / math.hypot(*m)
        line(n, l, w, at, s); arc(n, l, w, s, (c[0] + m[0] * q, c[1] + m[1] * q), f); at = f
    line(n, l, w, at, pts[-1])


def via(n, x, y):
    t = pcbnew.PCB_VIA(b); t.SetPosition(P((x, y))); t.SetWidth(MM(.6)); t.SetDrill(MM(.3)); t.SetNet(b.FindNet(n)); b.Add(t)


def tee(n, l, w, x, y, r, dx, dy):
    """стык: от прямой в точке (x, y) уходит ветка в сторону (dx, dy); дуги с обеих сторон"""
    k = r * (1 - 2 ** .5 / 2)
    for s in (-1, 1):
        sx, sy = s * abs(dy), s * abs(dx); arc(n, l, w, (x + sx * r, y + sy * r), (x + sx * k + dx * k, y + sy * k + dy * k), (x + dx * r, y + dy * r))


def via(n, x, y):
    t = pcbnew.PCB_VIA(b); t.SetPosition(P((x, y))); t.SetWidth(MM(.6)); t.SetDrill(MM(.3)); t.SetNet(b.FindNet(n)); b.Add(t)


XL, XR, Y0, Y1, Y2 = 104.125, 105.575, 56.25, 58.7, 60.15
line(A, B, .6, (XL, Y0), (XL, Y1), (XR, Y1), (XR, Y2), (XL, Y2)); tee(A, B, .3, XL, Y0, .6, 0, 1)
route(A, B, .2, [(XL, Y2), (XL, 61.24), (105.9, 61.24), (105.9, 62.375)], [.3, .3])
via(A, 104.85, 59.425); line(A, B, .3, (104.85, 59.425), (104.85, Y1)); tee(A, B, .3, 104.85, Y1, .42, 0, 1); line(A, I, .2, (104.85, 58.85), (104.85, 59.425))      # отсюда питается вывод 5 U403
line(A, B, .3, (110.3, 57.655), (110.3, Y1))
line(G, B, .3, (107.225, Y1), (107.225, Y2)); line(G, B, .3, (107.875, 59.425), (107.225, 59.425)); line(G, B, .2, (101.605, 60.35), (102.475, 60.35))
route(OSC, B, .2, [(105.75, 57.51), (106.4, 57.51), (106.4, 60.9)], [.2]); route(SH, B, .2, [(105.75, 56.49), (107, 56.49), (107, 52.5)], [.8])
route(CWD, B, .2, [(101.15, 57.825), (101.75, 57.825), (101.75, 57.25), (102.475, 57.25)], [.2, .2])
route(RES, B, .2, [(102.475, Y1), (103.3, Y1), (103.3, 61.05)], [.3]); route(RES, F, .2, [(103.3, 61.05), (103.3, 61.7), (104.8, 61.7)], [.2])
line(RST, B, .2, (108.675, Y1), (109.5, Y1)); line(RST, B, .2, (109.5, 58.05), (109.5, 59.05)); tee(RST, B, .2, 109.5, Y1, .5, -1, 0); line(RST, B, .2, (108.675, Y2), (109.5, Y2)); tee(RST, B, .2, 109.5, Y2, .4, -1, 0)
route(G, B, .3, [(110.325, Y2), (110.325, 59.6), (111.3, 59.6), (111.3, 58.3)], [.3, .6])      # земля C412
route(PC2, B, .2, [(112.925, 57.25), (111.95, 57.25), (111.95, 60.25), (111.1, 60.25), (111.1, 61), (110.4, 61), (110.4, 62.375)], [.4, .4, .35, .35, .3])
line(PF1, F, .2, (108.1, 61), (108.1, 61.075)); route(PF1, B, .2, [(108.1, 61.075), (108.4, 61.075), (108.4, 62.375)], [.2])
route(LED, B, .2, [(112.925, Y1), (112.925, 61.75), (111.4, 61.75), (111.4, 62.375), (110.9, 62.375)], [.6, .3, .2])
line(PB, B, .2, (98.325, 65.3), (101.475, 65.3)); line(U4, B, .2, (94.8, 65.3), (96.675, 65.3))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
