"""Power 0.8.13: C403 стоит над C402 у выводов питания U401 — по черновику руководителя проекта; +3V3_AON обходит площадки C401, C402, C403 и уходит в U401 от C402. FB у U103 0,3 мм. Потом вся заливка.
Запуск: mcu_0813.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); B = pcbnew.B_Cu
A, G, OSC, SH = "+3V3_AON", "GND", "Net-(U401-PC14)", "/+5 V and +3.3 V rails/EFUSE_SHDN_N"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
GONE = [(A, (104.0, 57.1, 105.95, 61.5)), (A, (110.2, 58.5, 110.3, 60.1)), (G, (107.1, 59.1, 107.2, 60.1)), (G, (107.8, 59.4, 108.7, 60.1)), (OSC, (105.7, 57.5, 106.45, 61)), (SH, (105.7, 52.4, 107.05, 56.6))]
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and t.GetLayer() == B and any(t.GetNetname() == n and inside(t, r) for n, r in GONE):
        b.Delete(t)
for ref, x, y in (("C403", 106.35, 58.6), ("R429", 105.75, 56.9)):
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


line(A, B, .3, (104.125, 56.25), (104.125, 58.6), (105.525, 58.6)); line(A, B, .3, (105.525, 58.6), (105.525, 60.05), (104.1, 60.05)); line(A, B, .3, (104.1, 58.6), (104.1, 60.05))
line(A, B, .3, (104.85, 59.3), (104.85, 58.6)); tee(A, B, .3, 104.85, 58.6, .3, 0, 1); tee(A, B, .3, 104.125, 56.25, .3, 0, 1)
route(A, B, .2, [(105.525, 60.05), (105.525, 61.24), (105.9, 61.24), (105.9, 62.375)], [.1875, .1875])
line(G, B, .3, (107.175, 58.6), (107.175, 60.05)); line(G, B, .3, (107.875, 59.41), (107.175, 59.41))
route(OSC, B, .2, [(105.75, 57.41), (106.4, 57.41), (106.4, 60.9)], [.2]); route(SH, B, .2, [(105.75, 56.39), (107, 56.39), (107, 52.5)], [.8])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
