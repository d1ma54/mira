"""Power 0.8.11: дежурный преобразователь U103 развёрнут по черновику руководителя проекта. SW, CB и FB короткие и на одной стороне; 24 В идут D104 → C107 → C112 → вывод VIN; делитель R118/R119 под выводом FB. Потом вся заливка.
Запуск: standby_0811.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F, B = pcbnew.F_Cu, pcbnew.B_Cu
S = "/Slot, input, standby supply, fans/"; A, G, FLT, SH = "+3V3_AON", "GND", S + "EFUSE_FLT_N", "/+5 V and +3.3 V rails/EFUSE_SHDN_N"; IN, SW, CB, FB = "Net-(D104-K)", "Net-(U103-SW)", "Net-(U103-CB)", "Net-(U103-FB)"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
ALL = (40, 60, 54, 79)
GONE = [(IN, B, ALL), (SW, B, ALL), (CB, B, ALL), (FB, B, ALL), (FB, F, ALL), (A, B, (42.8, 69.2, 43.5, 70.3)), (A, F, (44.3, 68.2, 45.1, 73.1)), (G, B, (40.3, 72.2, 41.3, 72.4)), (G, B, (44.6, 74.8, 46.8, 76.3)), (G, B, (41.4, 65, 43.3, 65.5)), (G, F, (44, 68.3, 44.1, 68.8)),
        (FLT, F, (36.8, 63, 38.4, 63.9)), (FLT, B, (38.3, 62.7, 41.06, 66.9)), (SH, B, (39.2, 64.8, 40.4, 65.5))]
VIAS = {(A, 43.35, 69.32): None, (FB, 42.875, 74.145): None, (G, 40.4, 72.35): None, (G, 45.68, 76.21): None, (G, 47.5, 77.0): None, (G, 46.725, 74.85): (46.675, 74.975), (G, 44.055, 68.75): (44.055, 68.65), (G, 49.72, 77.08): (49.95, 77.08), (G, 50.45, 77.08): (50.7, 77.08)}
for t in list(b.GetTracks()):
    if t.GetClass() == "PCB_VIA":
        for (n, x, y), new in VIAS.items():
            if t.GetNetname() == n and math.dist((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), (x, y)) < .01:
                t.SetPosition(P(new)) if new else b.Delete(t); VIAS[(n, x, y)] = "ok"; break
    elif any(t.GetNetname() == n and t.GetLayer() == l and inside(t, r) for n, l, r in GONE):
        b.Delete(t)
assert all(v == "ok" for v in VIAS.values()), VIAS
for ref, x, y, a in (("U103", 46.8, 70.75, 90), ("C108", 49.4, 71.0625, 90), ("C112", 44.33, 70.4375, -90), ("C107", 41.625, 73.3, 180), ("R118", 46.675, 74.2, 180), ("R119", 46.675, 75.75, 0)):
    f = b.FindFootprintByReference(ref); f.SetPosition(P((x, y))); f.SetOrientationDegrees(a)
for ref, x, y in (('C107', 41.67, 71.15), ('R118', 50.45, 74.2), ('R119', 50.45, 75.7), ('U103', 44.45, 73.6)):
    q = b.FindFootprintByReference(ref).Reference(); q.SetPosition(P((x, y))); q.SetTextAngleDegrees(90 if ref == 'U103' else 0)
for ref, want in (("U103", {"1": CB, "2": G, "3": FB, "4": IN, "5": IN, "6": SW}), ("R118", {"1": A, "2": FB}), ("R119", {"1": FB, "2": G})):
    for p in b.FindFootprintByReference(ref).Pads():
        assert p.GetNetname() == want[p.GetNumber()]


def line(n, l, w, *pts):
    for a, e in zip(pts, pts[1:]):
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


Y = 69.6125                                       # верхний ряд выводов U103: EN, VIN, SW
route(IN, B, .48, [(49.15, 78.65), (49.15, 76.9), (43.1, 76.9), (43.1, 73.3)], [.8, .8]); route(IN, B, .48, [(43.1, 73.3), (43.1, Y), (46.8, Y)], [.8])
line(SW, B, .48, (49.4, 64.65), (49.4, 70.2375)); line(SW, B, .48, (47.75, Y), (49.4, Y)); tee(SW, B, .48, 49.4, Y, .5, -1, 0)
line(CB, B, .3, (47.75, 71.8875), (49.4, 71.8875)); line(FB, B, .2, (45.85, 71.8875), (45.85, 75.75))
line(A, B, .3, (47.5, 74.2), (48.6, 74.2)); via(A, 48.6, 74.2); line(G, B, .3, (47.5, 75.75), (48.6, 75.75)); via(G, 48.6, 75.75)
line(G, B, .3, (46.8, 71.8875), (46.8, 73.3)); via(G, 46.8, 73.3)
for x in (39.75, 40.55):
    via(G, x, 74.7)
line(G, B, .48, (40.15, 73.3), (40.15, 74.7)); line(G, B, .48, (39.75, 74.7), (40.55, 74.7)); line(G, F, .2, (44.055, 68.4), (44.055, 68.65))
route(A, F, .3, [(45.025, 68.25), (45.025, 71.193679), (44.37, 71.848679), (44.37, 73)], [1, 1])
route(FLT, F, .2, [(36.9, 63.8375), (36.9, 63.06), (38.01, 63.06), (38.35, 63.4)], [.3, .5]); route(FLT, B, .2, [(38.35, 63.4), (39, 62.75), (41.05, 62.75)], [1])
route(FLT, B, .2, [(38.35, 63.4), (38.35, 66.19), (40.19, 66.19), (40.8, 66.8)], [.8, .8]); route(SH, B, .2, [(39.3, 64.85), (39.9, 65.45), (40.39, 65.45)], [.8])
route(G, B, .2, [(41.41, 65.45), (42.11, 65.45), (42.51, 65.05), (43.275, 65.05)], [.6, .6])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
