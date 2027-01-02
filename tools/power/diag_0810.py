"""Power 0.8.10: выходы дорожек из переходных по диагонали — с направлением, как их провёл руководитель проекта; изломы после них — дуги; потом вся заливка.
Запуск: diag_0810.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F, B = pcbnew.F_Cu, pcbnew.B_Cu
S = "/Slot, input, standby supply, fans/"; A, G, FLT, PG, UV = "+3V3_AON", "GND", S + "EFUSE_FLT_N", S + "PG_IN", "Net-(U101-UVLO)"; IN, GATE, LIM, SH = "Net-(D101-A1)", "Net-(Q101-G)", "Net-(U101-ILIM)", "/+5 V and +3.3 V rails/EFUSE_SHDN_N"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
GONE = [(A, F, (45, 68.2, 46, 72.8)), (FLT, F, (40.7, 66.7, 46.8, 68.3)), (PG, F, (35.7, 62.7, 36, 63.9)), (PG, F, (46.6, 68.1, 51.7, 72.3)), (PG, B, (39.6, 67.8, 47.9, 68.3)), (UV, B, (37.9, 67.7, 42.6, 69.2)), (G, F, (40.5, 53.3, 42.1, 53.9)),
        (IN, F, (36.8, 67.7, 37.4, 68.9)), (GATE, F, (35.6, 67.7, 36, 68.8)), (SH, F, (38, 64.5, 39.4, 64.9)), (LIM, F, (38, 63.8, 41.7, 65.6))]
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and any(t.GetNetname() == n and t.GetLayer() == l and inside(t, r) for n, l, r in GONE):
        b.Delete(t)
X = 47.782077                                     # переходное PG_IN там, где его поставил руководитель проекта
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA" and t.GetNetname() == PG and math.dist((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), (47.8, 68.25)) < .01:
        t.SetPosition(P((X, 68.25)))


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


k = 2 ** .5 / 2
route(FLT, F, .3, [(40.8, 66.8), (41.25, 67.25), (46.675, 67.25), (46.675, 68.25)], [.8, .5])
route(A, F, .3, [(45.025, 68.25), (45.025, 71.815), (45.915, 72.705)], [1.5])
route(PG, F, .2, [(35.9, 63.8375), (35.9, 63.34), (35.75, 63.19), (35.75, 62.76)], [.24, .24])
route(PG, B, .2, [(39.65, 67.85), (X - .4, 67.85), (X, 68.25)], [.6])
route(PG, F, .3, [(X, 68.25), (X, 71.467923), (47, 72.25)], [1.2]); line(PG, F, .3, (X, 70.45), (46.675, 70.45)); line(PG, F, .2, (X, 68.25), (51.65, 68.25))
for s in (-1, 1):
    arc(PG, F, .3, (X, 70.45 + s * .35), (X - .35 * (1 - k), 70.45 + s * .35 * (1 - k)), (X - .35, 70.45))
line(UV, B, .3, (37.95, 67.8), (38.11039, 67.96039)); line(UV, B, .3, (39.48555, 68.53), (41.111049, 68.53))
for a in [((38.870151, 68.429556), (39.173817, 68.504371), (39.48555, 68.53)), ((41.869944, 68.685995), (42.191875, 68.861758), (42.475, 69.095)), ((41.111049, 68.53), (41.498466, 68.569319), (41.869944, 68.685995)), ((38.11039, 67.96039), (38.46287, 68.239399), (38.870151, 68.429556))]:
    arc(UV, B, .3, *a)
route(G, F, .2, [(40.61, 53.44), (40.97, 53.8), (42.05, 53.8)], [.6])
route(IN, F, .2, [(37.35, 68.8), (36.9, 68.35), (36.9, 67.7625)], [.8]); route(GATE, F, .2, [(35.65, 68.7), (35.9, 68.45), (35.9, 67.7625)], [.5]); route(SH, F, .2, [(39.3, 64.85), (39, 64.55), (38.1125, 64.55)], [.7])
route(LIM, F, .2, [(38.1125, 65.55), (39.97, 65.55), (41.625, 63.895)], [1]); line(LIM, F, .2, (41.625, 63.895), (41.625, 63.85))
for d in b.GetDrawings():                         # «0.8.10» на знак длиннее, конец надписи ложился на площадки R102 и R418
    if d.GetClass() == "PCB_TEXT" and d.GetText() == "MIRA Power ${VERSION}":
        d.Move(P((-.65 if d.GetLayer() == pcbnew.F_SilkS else -.9, 0)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
