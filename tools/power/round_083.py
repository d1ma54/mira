"""Power 0.8.3: скругляет углы дорожек, которые провёл руководитель проекта (R101–D101, затвор Q101, выводы 3–5 U101), и пересчитывает заливку. Места и ширины дорожек — его.
Запуск: round_083.py было.kicad_pcb стало.kicad_pcb (писать в пустую папку и копировать только плату)"""
import sys

import pcbnew

MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(sys.argv[1]); H = 2 ** .5 / 2
# линия, ширина, точки с углами, радиус в каждом углу, что было: отрезки этой линии на F.Cu внутри рамки
JOBS = [("Net-(D101-A1)", .6, [(41.625, 72.65), (41.625, 77.19), (46.3, 77.19), (46.3, 79.85)], .8, (41, 72, 47, 80)),
        ("Net-(D101-A1)", .2, [(36.9, 67.7625), (36.9, 68.8), (37.35, 68.8)], .45, (36.5, 67, 37.5, 69)),
        ("Net-(Q101-G)", .2, [(35.9, 67.7625), (35.9, 68.7), (35.65, 68.7)], .25, (35.5, 67, 36.1, 69)),
        ("Net-(Q102-G)", .2, [(36.4, 67.7625), (36.4, 69.45), (39.45, 69.45)], .5, (36.2, 67, 39.5, 69.6)),
        ("Net-(Q101-G)", .5, [(31.5375, 79.45), (33.87, 79.45), (33.87, 80.04)], .59, (31.5, 79.4, 34, 80.1)),
        ("Net-(Q101-G)", .4, [(31.6, 79.45), (31.6, 73.3)], 0, (31.5, 73.2, 31.7, 79.5))]
inside = lambda p, r: r[0] <= p.x / 1e6 <= r[2] and r[1] <= p.y / 1e6 <= r[3]
for n, w, pts, R, box in JOBS:
    for t in list(b.GetTracks()):
        if t.GetNetname() == n and t.GetClass() != "PCB_VIA" and t.GetLayer() == pcbnew.F_Cu and inside(t.GetStart(), box) and inside(t.GetEnd(), box):
            b.Delete(t)
for n, w, pts, R, box in JOBS:
    net = b.FindNet(n); at = pts[0]
    def put(t, a, e):
        t.SetStart(P(a)); t.SetEnd(P(e)); t.SetWidth(MM(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(net); b.Add(t)
    def line(a, e):
        if abs(a[0] - e[0]) + abs(a[1] - e[1]) > 1e-4:
            put(pcbnew.PCB_TRACK(b), a, e)
    for a, c, e in zip(pts, pts[1:], pts[2:]):
        u, v = [((q[0] > c[0]) - (q[0] < c[0]) if abs(q[0] - c[0]) > 1e-6 else 0, (q[1] > c[1]) - (q[1] < c[1]) if abs(q[1] - c[1]) > 1e-6 else 0) for q in (a, e)]
        s, f = (c[0] + u[0] * R, c[1] + u[1] * R), (c[0] + v[0] * R, c[1] + v[1] * R); k = R * (1 - H)
        line(at, s); arc = pcbnew.PCB_ARC(b); arc.SetMid(P((c[0] + (u[0] + v[0]) * k, c[1] + (u[1] + v[1]) * k))); put(arc, s, f); at = f
    line(at, pts[-1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
