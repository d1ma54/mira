"""Power 0.8.9: R107 и R108 поменяны местами, PGTH, FLT, PG_IN и питание делителя проведены руководителем проекта. Углы — дуги, стыки скруглены, обрезки убраны; потом вся заливка. ILIM и выводы 3, 5 U101 — как у него.
Запуск: swap_089.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F, B = pcbnew.F_Cu, pcbnew.B_Cu
S = "/Slot, input, standby supply, fans/"; K, A, G, FLT, PG, TH = "Net-(D102-K)", "+3V3_AON", "GND", S + "EFUSE_FLT_N", S + "PG_IN", "Net-(U101-PGTH)"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
GONE = [(K, F, (36.1, 57.5, 48.8, 61.6)), (K, F, (48.3, 54.9, 48.8, 60.4)), (A, F, (45, 68.2, 46, 72.8)), (FLT, F, (40.7, 66.7, 46.8, 68.3)), (PG, F, (35.7, 62.7, 36, 63.9)), (PG, F, (46.6, 68.1, 51.7, 72.3)),
        (PG, B, (35.7, 62.7, 37.8, 66.1)), (PG, B, (39.6, 67.8, 47.9, 68.3)), (TH, F, (36.3, 62.6, 45.1, 66.1)), (G, B, (41.4, 62.9, 43.3, 65.5)), (G, B, (47.8, 59.1, 49.1, 60.2))]
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and any(t.GetNetname() == n and t.GetLayer() == l and inside(t, r) for n, l, r in GONE):
        b.Delete(t)
MOVE = {(PG, 47.782, 68.25): (47.8, 68.25), (G, 49.0, 59.2): (49.05, 59.2), (G, 49.0, 60.1): (49.05, 60.1)}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA":
        for (n, x, y), new in MOVE.items():
            if t.GetNetname() == n and math.dist((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), (x, y)) < .01:
                t.SetPosition(P(new))


def put(t, n, l, a, e, w):
    if math.dist(a, e) > 1e-4:
        t.SetStart(P(a)); t.SetEnd(P(e)); t.SetWidth(MM(w)); t.SetLayer(l); t.SetNet(b.FindNet(n)); b.Add(t)


def route(n, l, w, pts, radii=()):
    """прямые от точки к точке, в углах дуги, касательные к обеим прямым; радиус 0 — угол без дуги"""
    at = pts[0]
    for a, c, e, R in zip(pts, pts[1:], pts[2:], radii):
        if not R:
            put(pcbnew.PCB_TRACK(b), n, l, at, c, w); at = c; continue
        u, v = [((q[0] - c[0]) / math.dist(q, c), (q[1] - c[1]) / math.dist(q, c)) for q in (a, e)]; h = math.acos(u[0] * v[0] + u[1] * v[1]) / 2; d = R / math.tan(h)
        s, f = (c[0] + u[0] * d, c[1] + u[1] * d), (c[0] + v[0] * d, c[1] + v[1] * d); m = (u[0] + v[0], u[1] + v[1]); k = R * (1 / math.sin(h) - 1) / math.hypot(*m)
        put(pcbnew.PCB_TRACK(b), n, l, at, s, w); arc = pcbnew.PCB_ARC(b); arc.SetMid(P((c[0] + m[0] * k, c[1] + m[1] * k))); put(arc, n, l, s, f, w); at = f
    put(pcbnew.PCB_TRACK(b), n, l, at, pts[-1], w)


def tee(n, l, w, x, y, r, dx, dy):
    """стык: от прямой в точке (x, y) уходит ветка в сторону (dx, dy); дуги с обеих сторон"""
    k = r * (1 - 2 ** .5 / 2)
    for s in (-1, 1):
        sx, sy = s * abs(dy), s * abs(dx); arc = pcbnew.PCB_ARC(b); arc.SetMid(P((x + sx * k + dx * k, y + sy * k + dy * k))); put(arc, n, l, (x + sx * r, y + sy * r), (x + dx * r, y + dy * r), w)


X = 48.375; D = 48.74 - X; R = D * 2 ** .5 / 2 / math.tan(math.pi / 8)       # между площадкой TP108 и переходными земли ровно по 0,225 мм
route(K, F, .3, [(36.15, 57.5625), (39.1, 57.5625), (39.1, 61.53), (X, 61.53), (X, 57 + D / 2), (48.74, 57 - D / 2), (48.74, 54.925)], [.8, 1.2, 1.2, R, R])
route(G, B, .92, [(47.85, 59.65), (49.05, 59.65)]); route(G, B, .48, [(49.05, 59.2), (49.05, 60.1)])
route(A, F, .3, [(45.025, 68.25), (45.025, 72.705), (45.915, 72.705)], [.8])
route(FLT, F, .3, [(40.8, 66.8), (40.8, 67.25), (46.675, 67.25), (46.675, 68.25)], [.45, .5])
route(PG, F, .2, [(35.9, 63.8375), (35.9, 62.91), (35.75, 62.76)], [0]); route(PG, B, .2, [(35.75, 62.76), (37.7, 62.76), (37.7, 66.05)], [.8])
route(PG, B, .2, [(39.65, 67.85), (47.8, 67.85), (47.8, 68.25)], [.4])
route(PG, F, .3, [(47.8, 68.25), (47.8, 72.25), (47, 72.25)], [.6]); route(PG, F, .3, [(47.8, 70.45), (46.675, 70.45)]); tee(PG, F, .3, 47.8, 70.45, .35, -1, 0); route(PG, F, .2, [(47.8, 68.25), (51.65, 68.25)])
route(TH, F, .2, [(36.4, 63.8375), (36.4, 62.65), (45.025, 62.65), (45.025, 63.85)], [.5, .7]); route(TH, F, .3, [(45.025, 63.85), (45.025, 66.05)])
route(G, B, .2, [(41.41, 65.45), (43.275, 65.45), (43.275, 65.05)], [.4])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
