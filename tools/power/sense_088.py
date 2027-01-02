"""Power 0.8.8: U102 меряет ток двумя дорожками прямо от площадок шунта R109 (путь руководителя проекта) вместо меди и обхода; питание R126 без лишнего изгиба; потом вся заливка.
Запуск: sense_088.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F = pcbnew.F_Cu; K, V, G = "Net-(D102-K)", "+24V", "GND"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
GONE = [(K, (36, 54.9, 48.8, 61.6)), (V, (36.5, 52.7, 42.1, 54.9)), (V, (36.5, 51.6, 37.6, 52.8)), (G, (40.5, 53.3, 42.1, 53.9))]
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and t.GetLayer() == F and any(t.GetNetname() == n and inside(t, r) for n, r in GONE):
        b.Delete(t)


def put(t, n, a, e, w):
    if math.dist(a, e) > 1e-4:
        t.SetStart(P(a)); t.SetEnd(P(e)); t.SetWidth(MM(w)); t.SetLayer(F); t.SetNet(b.FindNet(n)); b.Add(t)


def route(n, pts, radii, w=.2):
    """прямые от точки к точке, в углах дуги, касательные к обеим прямым"""
    at = pts[0]
    for a, c, e, R in zip(pts, pts[1:], pts[2:], radii):
        u, v = [((q[0] - c[0]) / math.dist(q, c), (q[1] - c[1]) / math.dist(q, c)) for q in (a, e)]; h = math.acos(u[0] * v[0] + u[1] * v[1]) / 2; d = R / math.tan(h)
        s, f = (c[0] + u[0] * d, c[1] + u[1] * d), (c[0] + v[0] * d, c[1] + v[1] * d); m = (u[0] + v[0], u[1] + v[1]); k = R * (1 / math.sin(h) - 1) / math.hypot(*m)
        put(pcbnew.PCB_TRACK(b), n, at, s, w); arc = pcbnew.PCB_ARC(b); arc.SetMid(P((c[0] + m[0] * k, c[1] + m[1] * k))); put(arc, n, s, f, w); at = f
    put(pcbnew.PCB_TRACK(b), n, at, pts[-1], w)


def tee(n, x, y, r, dx, dy, w=.2):
    """стык: от прямой в точке (x, y) уходит ветка в сторону (dx, dy); дуги с обеих сторон"""
    k = r * (1 - 2 ** .5 / 2)
    for s in (-1, 1):
        sx, sy = s * abs(dy), s * abs(dx); arc = pcbnew.PCB_ARC(b); arc.SetMid(P((x + sx * k + dx * k, y + sy * k + dy * k))); put(arc, n, (x + sx * r, y + sy * r), (x + dx * r, y + dy * r), w)


X = 36.3125
for t in b.GetTracks():                                                      # два переходных раздвинуты: между ними выходит измерительная дорожка
    if t.GetClass() == "PCB_VIA" and t.GetNetname() == V:
        for old, new in (((36.575, 52.75), (36.85, 52.75)), ((37.525, 52.7), (37.6, 52.75))):
            if math.dist((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), old) < .01:
                t.SetPosition(P(new))
for x in (36.85, 37.6):
    route(V, [(x, 51.6375), (x, 52.75)], [], .48)
route(V, [(X, 51.6375), (X, 54.3), (42.05, 54.3)], [.8]); route(V, [(40.61, 54.3), (40.61, 54.8), (42.05, 54.8)], [.25]); tee(V, 40.61, 54.3, .25, 0, 1)
route(K, [(X, 57.5625), (X, 55.3), (42.05, 55.3)], [.8]); route(G, [(42.05, 53.8), (40.61, 53.8), (40.61, 53.44)], [.36])
D = .39; R = D * 2 ** .5 / 2 / math.tan(math.pi / 8)                          # шаг вправо на 0,39 мм к середине площадки R126 двумя дугами
route(K, [(36.15, 57.5625), (39.1, 57.5625), (39.1, 61.53), (48.35, 61.53), (48.35, 57.195), (48.74, 57.195 - D), (48.74, 54.925)], [.8, 1.2, 1.2, R, R])      # стык у R105 остаётся как был
z = next(z for z in b.Zones() if z.GetNetname() == K and not z.GetIsRuleArea()); s = z.Outline(); s.RemoveAllContours(); s.NewOutline()
for p in [(31.05, 61.9), (27.85, 61.9), (27.85, 59.4), (32.7, 59.4), (32.7, 58.0375), (33.5375, 57.2), (33.5375, 56.6), (38.25, 56.6), (38.25, 58.525), (35.75, 58.525), (35.75, 64.65), (34.05, 64.65), (34.05, 61.5), (31.05, 61.5)]:
    s.Append(P(p))
z.HatchBorder(); pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
