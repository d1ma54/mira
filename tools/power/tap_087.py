"""Power 0.8.7: питание R105 и R126 тонкой дорожкой вместо медного хвоста, R105 развёрнут (правки руководителя проекта). Углы — дуги, стык у R105 скруглён, хвосты PGTH убраны; потом вся заливка.
Запуск: tap_087.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F = pcbnew.F_Cu
K, I, G = "Net-(D102-K)", "Net-(U101-ILIM)", "Net-(U101-PGTH)"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
GONE = [(K, (39.7, 57.4, 48.4, 63.9)), (I, (38, 63.8, 41.7, 65.6)), (G, (44.5, 63.8, 45.1, 67))]
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and t.GetLayer() == F and any(t.GetNetname() == n and inside(t, r) for n, r in GONE):
        b.Delete(t)
for z in [z for z in b.Zones() if z.IsTeardropArea() and z.GetNetname() == I]:
    b.Delete(z)


def route(n, pts, radii, w=.2):
    """прямые от точки к точке, в углах дуги, касательные к обеим прямым"""
    net = b.FindNet(n); at = pts[0]
    def put(t, a, e):
        if math.dist(a, e) < 1e-4:
            return
        t.SetStart(P(a)); t.SetEnd(P(e)); t.SetWidth(MM(w)); t.SetLayer(F); t.SetNet(net); b.Add(t)
    for a, c, e, R in zip(pts, pts[1:], pts[2:], radii):
        u, v = [((q[0] - c[0]) / math.dist(q, c), (q[1] - c[1]) / math.dist(q, c)) for q in (a, e)]; h = math.acos(u[0] * v[0] + u[1] * v[1]) / 2; d = R / math.tan(h)
        s, f = (c[0] + u[0] * d, c[1] + u[1] * d), (c[0] + v[0] * d, c[1] + v[1] * d); m = (u[0] + v[0], u[1] + v[1]); k = R * (1 / math.sin(h) - 1) / math.hypot(*m)
        put(pcbnew.PCB_TRACK(b), at, s); arc = pcbnew.PCB_ARC(b); arc.SetMid(P((c[0] + m[0] * k, c[1] + m[1] * k))); put(arc, s, f); at = f
    put(pcbnew.PCB_TRACK(b), at, pts[-1])


route(K, [(39.1, 57.9), (39.1, 61.53), (48.35, 61.53), (48.35, 57.5)], [1.2, 1.2])
route(K, [(46.675, 61.53), (46.675, 63.85)], [])
for s in (-1, 1):                                                            # стык у R105: дуги с обеих сторон
    k = .4 * (1 - 2 ** .5 / 2); t = pcbnew.PCB_ARC(b); t.SetStart(P((46.675 + s * .4, 61.53))); t.SetMid(P((46.675 + s * k, 61.53 + k))); t.SetEnd(P((46.675, 61.93))); t.SetWidth(MM(.2)); t.SetLayer(F); t.SetNet(b.FindNet(K)); b.Add(t)
route(I, [(38.1125, 65.55), (39.925, 65.55), (41.625, 63.85)], [1])
route(G, [(45.025, 63.85), (45.025, 66.05)], [])
route(G, [(44.625, 66.9), (45.025, 66.9), (45.025, 66.05)], [.4])
z = next(z for z in b.Zones() if z.GetNetname() == K and not z.GetIsRuleArea()); s = z.Outline(); s.RemoveAllContours(); s.NewOutline()
for p in [(31.05, 61.9), (27.85, 61.9), (27.85, 59.4), (32.7, 59.4), (32.7, 58.0375), (33.5375, 57.2), (33.5375, 56.6), (38.965, 56.6), (40.79, 54.775), (43.15, 54.775), (43.15, 55.825), (41.952, 55.825),
          (39.252, 58.525), (35.75, 58.525), (35.75, 64.65), (34.05, 64.65), (34.05, 61.5), (31.05, 61.5)]:
    s.Append(P(p))
z.HatchBorder(); r = b.FindFootprintByReference("R105").Reference(); r.SetPosition(P((48.379719, 63.199525)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
