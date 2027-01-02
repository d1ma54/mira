"""Power 0.8.19: раздел +3,3 В переложен так же, как +5 В (сдвиг 15,75 мм). Измерительная дорожка от C227 прямая по лицевой стороне, петля MON_SDA у U204 убрана, правка руководителя проекта у TP201 скруглена. Потом вся заливка.
Запуск: v33_0819.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F, I, B = pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
S5 = "/+5 V and +3.3 V rails/"; GND, RAW, OUT, V3, SW, PG, EN3, SHDN, SDA = "GND", "Net-(D206-K)", "Net-(U204-IN-)", "+3V3", "Net-(C220-Pad2)", S5 + "PG_3V3", S5 + "EN_3V3", S5 + "EFUSE_SHDN_N", "/+18 V and -18 V rails/MON_SDA"
U = lambda n, k: f"Net-(U{n}-{k})"; FB, BIAS, SS, MODE, SNS, DA = U(203, "FB"), U(203, "BIAS"), U(203, "SS{slash}TRK"), U(203, "SYNC{slash}MODE"), U(206, "SENSE"), "Net-(D204-A)"
EN, OVLO = U(208, "EN{slash}UVLO"), U(208, "OVLO")
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
ALL = (0, 0, 999, 999)
GONE = [(n, l, ALL) for n, l in ((FB, F), (FB, B), (BIAS, F), (SS, F), (MODE, F), (MODE, B), (SNS, B), (EN, F), (OVLO, F))] + [
    (PG, I, (142, 56, 146, 57)), (DA, B, (140.3, 54.3, 142.3, 55)),
    (RAW, F, (147.6, 61, 148.8, 67.7)), (RAW, B, (146, 69, 146.2, 70.6)), (OUT, F, (144.9, 53, 150.7, 76.73)), (OUT, B, (149.2, 58.7, 149.4, 72)), (OUT, F, (146.6, 79.2, 146.7, 81)), (OUT, F, (147.5, 81.4, 147.65, 82.9)),
    (PG, F, (146.4, 55.6, 146.5, 56.9)), (PG, F, (141.3, 56.2, 142.2, 56.6)), (PG, F, (144.3, 79.4, 144.6, 80.3)), (PG, B, (145.7, 55.85, 146.5, 56.9)), (PG, B, (144.3, 77.5, 149.75, 79.5)),
    (EN3, F, (144.3, 55, 145, 55.9)), (EN3, B, (144.3, 54.2, 145, 56.06)), (SDA, F, (135.9, 77.8, 139.1, 80.7)), (GND, F, (144.9, 58.6, 145.8, 59.3)), (GND, F, (144.9, 60, 145.8, 60.1)), (GND, F, (144.9, 61.4, 145.8, 61.5)), (GND, F, (142.5, 51.9, 143.7, 52))]
DROP = [(FB, 144, 57.95), (FB, 148.95, 57.95), (OUT, 149.3, 58.8), (OUT, 149.3, 71.95), (PG, 145.8, 56.55), (GND, 149.5, 74.5)]
MOVE = [(MODE, 139.825, 62.5, 139.9, 62.5), (MODE, 142.08, 55.65, 142.1, 55.4), (GND, 145.7, 59.25, 145.75, 58.75), (GND, 145.75, 60.07, 145.75, 60.15), (GND, 145.75, 61.47, 145.75, 61.55), (GND, 142.6, 51.975, 142.6, 52.35),
        (PG, 146.475, 56.8, 146.475, 56.5), (PG, 142.15, 56.5, 142.15, 56.4), (PG, 144.35, 79.47, 144.45, 79.4), (EN3, 144.35, 55.05, 144.1, 54.25), (SHDN, 138.4, 79.55, 138.4, 79.43),
        (V3, 141.8, 77.85, 142.05, 77.85), (V3, 142.55, 77.85, 142.7, 77.85), (V3, 142.05, 78.6, 142.05, 78.5), (V3, 142.7, 78.55, 142.7, 78.5), (V3, 141.95, 81.3, 141.95, 81.3), (V3, 143.15, 81.25, 143.15, 81.3)]


def at(n, x, y):
    v = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == n and math.dist((t.GetPosition().x / 1e6, t.GetPosition().y / 1e6), (x, y)) < .01]; assert len(v) == 1, (n, x, y); return v[0]


for v, x, y in [(at(*m[:3]), *m[3:]) for m in MOVE]:
    v.SetPosition(P((x, y)))
for d in DROP:
    b.Delete(at(*d))
for t in list(b.GetTracks()):
    if t.GetClass() != "PCB_VIA" and any(t.GetNetname() == n and t.GetLayer() == l and inside(t, r) for n, l, r in GONE):
        b.Delete(t)
for t in b.GetTracks():
    for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
        q = get()
        if t.GetClass() == "PCB_TRACK" and t.GetLayer() == F and abs(q.y / 1e6 - 55.87) < .01 and 142.8 < q.x / 1e6 < 148.8:
            put(P((q.x / 1e6, 55.72)))
for ref, x, y, a in (("R214", 144.1, 55.72, None), ("R210", 147.3, 55.72, None), ("R208", 144.1, 57.12, None), ("R209", 144.1, 58.75, None), ("C219", 144.1, 60.15, None), ("C230", 144.1, 61.55, None), ("R216", 147.15, 61.55, None), ("C221", 147.3, 57.95, 180), ("C218", 140.725, 61.6, None),
                     ("R224", 146.72, 79.65, 90), ("R225", 145.535, 78.26, None), ("TP105", 140.36, 82.41, None), ("FID3", 150.85, 69.05, None)):
    f = b.FindFootprintByReference(ref); q, v = f.Reference().GetPosition(), f.Value().GetPosition(); f.SetPosition(P((x, y)))
    if a is not None:
        f.SetOrientationDegrees(a)
    f.Reference().SetPosition(P((q.x / 1e6, q.y / 1e6 - .15)) if ref in ("R210", "R214") else q); f.Value().SetPosition(v)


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


def bend(n, x, y, r):
    """скругляет угол двух дорожек, направления не меняет"""
    T = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == n and any(math.dist((q.x / 1e6, q.y / 1e6), (x, y)) < .005 for q in (t.GetStart(), t.GetEnd()))]; assert len(T) == 2, (n, x, y, len(T))
    E = [max(((q.x / 1e6, q.y / 1e6) for q in (t.GetStart(), t.GetEnd())), key=lambda q: math.dist(q, (x, y))) for t in T]; l, w = T[0].GetLayer(), T[0].GetWidth() / 1e6
    for t in T:
        b.Delete(t)
    route(n, l, w, [E[0], (x, y), E[1]], [r])


def tee(n, l, w, x, y, r, dx, dy):
    """стык: от прямой в точке (x, y) уходит ветка в сторону (dx, dy); дуги с обеих сторон"""
    k = r * (1 - 2 ** .5 / 2)
    for s in (-1, 1):
        sx, sy = s * abs(dy), s * abs(dx); arc(n, l, w, (x + sx * r, y + sy * r), (x + sx * k + dx * k, y + sy * k + dy * k), (x + dx * r, y + dy * r))


def outline(n, pr, pts):
    z = [z for z in b.Zones() if z.GetNetname() == n and z.GetAssignedPriority() == pr and z.IsOnLayer(F)]; assert len(z) == 1, (n, pr); c = pcbnew.SHAPE_LINE_CHAIN()
    for p in pts:
        c.Append(P(p))
    c.SetClosed(True); z[0].Outline().RemoveAllContours(); z[0].Outline().AddOutline(c); z[0].HatchBorder()


X = 15.75; s = lambda pts: [(x + X, y) for x, y in pts]  # ниже координаты раздела +5 В, сдвинутые на раздел +3,3 В
[p.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL) for p in b.FindFootprintByReference("C217").Pads() if p.GetNetname() == "+24V"]  # ток U203 идёт через эту площадку
outline("+24V", 22, s([(121.15, 50.65), (127, 50.65), (127, 51.65), (125.5, 51.65), (125.5, 53.8), (123.75, 53.8), (123.75, 56.65), (122.5, 56.65), (122.5, 51.65), (121.15, 51.65)]))
outline(SW, 35, s([(119.6, 59.27), (122.75, 59.27), (122.75, 60.85), (121.95, 60.85), (121.95, 63), (124, 65.05), (124, 69.95), (119.6, 69.95)]))
outline(RAW, 47, s([(120.35, 74.9), (131.38, 74.9), (131.38, 77.25), (120.35, 77.25)]))
outline(RAW, 97, s([(130.2, 76.9), (131.38, 76.9), (131.38, 77.59), (133.44, 77.59), (133.44, 79.13), (131.69, 79.13), (131.69, 78.55), (130.2, 78.55)]))
outline(OUT, 96, s([(131.69, 75.75), (134.04, 75.75), (134.04, 82.03), (131.69, 82.03), (131.69, 81.45), (130.56, 81.45), (130.56, 81.06), (130.15, 81.06), (130.15, 80.86), (130.3, 80.86), (130.45, 80.77), (130.72, 80.77), (130.72, 80.2), (131.22, 80.2), (131.22, 80.77), (133.74, 80.77), (133.74, 77.29), (131.69, 77.29)]))
outline(V3, 94, s([(125.9, 77.58), (127.25, 77.58), (127.25, 78.8), (126.6, 78.8), (126.6, 81.04), (127.9, 81.04), (127.9, 81.52), (126.45, 81.52), (126.45, 82.25), (125.85, 82.25), (125.85, 80), (125.9, 79.9)]))
# U203: обратная связь, своё питание, плавный пуск, режим
line(FB, F, .2, *s([(126.05, 58.8), (127.525, 58.8)])); line(FB, F, .2, *s([(127.525, 57.12), (127.525, 58.8)])); line(FB, F, .2, *s([(127.525, 57.95), (130.725, 57.95)]))
line(GND, F, .2, *s([(129.175, 58.75), (129.175, 61.55)])); [line(GND, F, .2, (144.925, y), (145.75, y)) for y in (58.75, 60.15, 61.55)]
route(OUT, F, .2, [(149.65, 76.3), (149.65, 58.8), (148.125, 58.8), (148.125, 57.95)], [.5, .3]); route(OUT, F, .2, [(148.125, 57.95), (147.25, 57.95), (147.25, 53.15), (148.125, 53.15)], [.3, .3]); line(OUT, F, .2, (147.25, 57.12), (144.925, 57.12)); tee(OUT, F, .2, 147.25, 57.12, .25, -1, 0)
route(RAW, F, .3, s([(132.9, 66.5), (132.9, 61.55), (131.91, 61.55)]), [.5]); route(BIAS, F, .3, s([(130.89, 61.55), (130.89, 62.4), (127.525, 62.4), (127.525, 61.55)]), [.4, .4]); route(BIAS, F, .2, s([(127.525, 61.55), (126.6, 61.55), (126.6, 60.75), (124.65, 60.75), (124.65, 59.875)]), [.4, .4, .3])
route(SS, F, .2, s([(125.65, 59.875), (125.65, 60.15), (127.525, 60.15)]), [.2]); line(MODE, F, .2, *s([(124.15, 59.875), (124.15, 61.6), (124.15, 62.5)])); route(MODE, B, .2, s([(124.15, 62.5), (124.15, 59.375), (125.7, 59.375), (125.7, 55.4), (126.35, 55.4)]), [.7, .7, .3]); route(MODE, F, .2, s([(125.15, 56.225), (125.15, 55.4), (126.35, 55.4)]), [.3])
route(EN3, F, .2, [(144.1, 54.25), (144.925, 54.25), (144.925, 55.72)], [.4]); line(EN3, B, .2, (144.1, 54.25), (144.925, 54.25)); line(EN3, B, .2, (144.925, 54.25), (144.925, 56.05))
line(PG, F, .2, (141.4, 56.4), (142.15, 56.4)); line(PG, I, .2, (142.15, 56.4), (142.25, 56.5), (146.475, 56.5)); line(PG, F, .2, (146.475, 56.5), (146.475, 55.72)); line(PG, B, .2, (146.475, 56.5), (146.475, 55.9))
line(GND, F, .48, (143.625, 52.35), (142.6, 52.35)); line(SNS, B, .3, *s([(130.35, 66.7875), (130.35, 68.14)])); line(RAW, B, .3, *s([(130.35, 69.16), (130.35, 70.5)]))
# U208: каждая ножка прямо к своей детали
route(EN, F, .2, s([(129.775, 80.26), (129.775, 79.14), (130.97, 79.14)]), [.3]); line(EN, F, .2, *s([(130.295, 78.26), (130.295, 79.14)])); tee(EN, F, .2, 130.295 + X, 79.14, .2, 0, -1)
line(OVLO, F, .2, *s([(129.275, 80.26), (129.275, 78.26)])); line(OVLO, F, .2, *s([(129.275, 78.26), (127.75, 78.26)])); line(PG, F, .2, *s([(128.825, 80.26), (128.825, 79.525), (128.7, 79.4)])); route(PG, B, .2, [(144.45, 79.4), (144.45, 77.6), (149.7, 77.6)], [.5])
line(OUT, F, .3, *s([(131.85, 82.85), (131.85, 81.5)])); line(V3, F, .4, (140.36, 82.41), (140.78, 81.99), (141.9, 81.99)); bend(V3, 140.78, 81.99, .6)
route(DA, B, .2, [(140.4, 54.95), (140.4, 54.35), (142.2, 54.35)], [.3])
# U204: адресная ножка и MON_SDA без петли
route(SDA, F, .2, [(135.925, 79.05), (137, 79.05), (137, 77.85)], [.3]); route(SDA, F, .2, [(137, 78.25), (139.05, 78.25), (139.05, 80.05), (135.925, 80.05)], [.4, .4]); tee(SDA, F, .2, 137, 78.25, .3, 1, 0)
# правка руководителя проекта у TP201: диагональ его, изгиб скруглён
bend(S5 + "PG_5V", 135.3, 57.23, .8)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
