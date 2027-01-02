"""Power 0.8.16: перемычка +3V3_AON на внутреннем слое к U407, U305 и U409 шириной 0,4 мм по правке руководителя проекта, с зазором до чужих переходных. Потом вся заливка.
Запуск: link_0816.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); I, A = pcbnew.In2_Cu, "+3V3_AON"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and t.GetNetname() == A and t.GetLayer() == I and inside(t, (69.5, 75.8, 84.35, 79.5)):
        b.Delete(t)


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


# слева полоса начинается в сплошном слое 3,3 В
route(A, I, .4, [(71.05, 79.55), (74.2, 79.55), (74.2, 78.5), (79.45, 78.5), (79.45, 76.2), (84.1, 76.2), (84.3, 76.4)], [.5, .5, .8, .8, .2])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
