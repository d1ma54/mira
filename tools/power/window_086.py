"""Power 0.8.6: линии OVP и UVLO от U101 к делителю R101–R103 по дорожкам руководителя проекта: прямые и дуги 90° вместо волн, ширины его; потом вся заливка.
Запуск: window_086.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F, B = pcbnew.F_Cu, pcbnew.B_Cu; K = 1 - 2 ** .5 / 2
OVP, UVLO = "Net-(U101-OVP)", "Net-(U101-UVLO)"
# линия, слой, ширина, точки с углами, радиус
JOBS = [(OVP, F, .2, [(38.1125, 67.05), (39.04, 67.05), (39.04, 68.25), (41.625, 68.25)], .5), (OVP, F, .2, [(41.625, 68.25), (41.625, 70.45)], 0),
        (UVLO, F, .2, [(37.4, 67.8), (37.95, 67.8)], 0), (UVLO, B, .3, [(37.95, 67.8), (37.95, 68.53), (42.475, 68.53), (42.475, 69.095)], .5),
        (UVLO, F, .3, [(42.475, 69.095), (42.475, 70.45), (43.275, 70.45)], .4), (UVLO, F, .3, [(43.275, 70.45), (43.275, 72.65)], 0)]
for t in list(b.GetTracks()):
    if t.GetNetname() in (OVP, UVLO) and t.GetClass() != "PCB_VIA":
        b.Delete(t)
for n, l, w, pts, R in JOBS:
    net = b.FindNet(n); at = pts[0]; sg = lambda v: (v > 1e-6) - (v < -1e-6)
    def put(t, a, e):
        t.SetStart(P(a)); t.SetEnd(P(e)); t.SetWidth(MM(w)); t.SetLayer(l); t.SetNet(net); b.Add(t)
    for a, c, e in zip(pts, pts[1:], pts[2:]):
        u, v = [(sg(q[0] - c[0]), sg(q[1] - c[1])) for q in (a, e)]; s, f = [(c[0] + d[0] * R, c[1] + d[1] * R) for d in (u, v)]
        put(pcbnew.PCB_TRACK(b), at, s); arc = pcbnew.PCB_ARC(b); arc.SetMid(P((c[0] + (u[0] + v[0]) * R * K, c[1] + (u[1] + v[1]) * R * K))); put(arc, s, f); at = f
    put(pcbnew.PCB_TRACK(b), at, pts[-1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
