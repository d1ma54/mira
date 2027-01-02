"""Power 0.8.12: C108 вровень с выводом SW U103, дорожки SW и CB 0,6 мм — по правке руководителя проекта. Оси совмещены, изломы — дуги; потом вся заливка.
Запуск: boost_0812.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); B = pcbnew.B_Cu; SW, CB = "Net-(U103-SW)", "Net-(U103-CB)"
for t in list(b.GetTracks()):
    if t.GetNetname() in (SW, CB):
        b.Delete(t)
b.FindFootprintByReference("C108").SetPosition(P((49.4, 70.4375)))      # площадка SW на оси вывода 6 и на оси площадки L101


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


k = 2 ** .5 / 2; Y = 69.6125
line(SW, B, .6, (47.75, Y), (49.4, Y), (49.4, 64.65)); arc(SW, B, .6, (48.9, Y), (49.4 - .5 * (1 - k), Y - .5 * (1 - k)), (49.4, Y - .5))
route(CB, B, .6, [(47.75, 71.8875), (48.775, 71.8875), (49.4, 71.2625)], [.8])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
