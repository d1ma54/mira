"""Power 0.8.17: раздел +5 В. Обратная связь U201 без переходных (C207 повёрнут), детали на одной линии с ножками, заливки +24 В и SW без ступенек, переходные +5 В у U207 ровно. Потом вся заливка.
Запуск: v5_0817.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import math
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; P = lambda p: pcbnew.VECTOR2I(MM(p[0]), MM(p[1])); b = pcbnew.LoadBoard(src); F, I, B = pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu
GND = "GND"; RAW, OUT, V5, SW, PG = "Net-(D205-K)", "Net-(U202-IN-)", "+5V", "Net-(C206-Pad2)", "/+5 V and +3.3 V rails/PG_5V"
FB, BIAS, BOOT, SS, MODE, DA = "Net-(U201-FB)", "Net-(U201-BIAS)", "Net-(U201-BOOT)", "Net-(U201-SS{slash}TRK)", "Net-(U201-SYNC{slash}MODE)", "Net-(D203-A)"
inside = lambda t, r: all(r[0] <= q.x / 1e6 <= r[2] and r[1] <= q.y / 1e6 <= r[3] for q in (t.GetStart(), t.GetEnd()))
ALL = (0, 0, 999, 999)
GONE = [(FB, F, ALL), (FB, B, ALL), (BIAS, F, ALL), (BOOT, F, ALL), (SS, F, ALL), (MODE, B, ALL), (MODE, F, (123.9, 59.8, 124.3, 62.6)), (RAW, F, (131.8, 61, 133.1, 67.7)), (RAW, B, (130.2, 69, 130.5, 70.6)), (OUT, F, (129, 57, 134.9, 76.73)), (GND, F, (128.4, 58.6, 129.2, 59.3)), (GND, F, (129.1, 60, 131.2, 60.1)), (GND, F, (129.1, 61.4, 130.1, 61.5)),
        (V5, F, (124.3, 79.5, 126.4, 79.6)), (PG, F, (128.5, 79.4, 128.9, 80.3)), (PG, F, (129.7, 53.1, 134.2, 55.9)), (DA, F, (127.5, 55.1, 128.3, 55.9)), (DA, F, (124.5, 54.9, 124.7, 56.3)), (MODE, F, (125.1, 55.3, 126.4, 56.3)), ("Net-(U205-SENSE)", B, ALL)]
DROP = [(FB, 128.255, 57.9), (FB, 131.53, 57.195)]
MOVE = [(MODE, 124.075, 62.5, 124.15, 62.5), (GND, 131.65, 54.25, 131.65, 54.2), (GND, 131.14, 60.07, 131.14, 60.15), (GND, 130.06, 61.47, 130.06, 61.55), (V5, 126.05, 77.85, 126.3, 77.85), (V5, 126.8, 77.85, 126.95, 77.85), (V5, 126.3, 78.6, 126.3, 78.5), (V5, 126.95, 78.55, 126.95, 78.5), (MODE, 126.33, 55.65, 126.35, 55.4), (V5, 126.15, 81.3, 126.15, 81.25), (V5, 126.8, 81.3, 126.8, 81.25)]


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
        if t.GetClass() == "PCB_TRACK" and t.GetLayer() == F and abs(q.y / 1e6 - 55.87) < .01 and 127 < q.x / 1e6 < 133:
            put(P((q.x / 1e6, 55.72)))
for ref, x, y, a in (("R213", 128.35, 55.72, None), ("R204", 131.55, 55.72, None), ("R202", 128.35, 57.12, None), ("R203", 128.35, 58.75, None), ("C205", 128.35, 60.15, None), ("C229", 128.35, 61.55, None), ("R215", 131.4, 61.55, None), ("C207", 131.55, 57.95, 180), ("C204", 124.975, 61.6, None)):
    f = b.FindFootprintByReference(ref); q = f.Reference().GetPosition(); f.SetPosition(P((x, y)))
    if a is not None:
        f.SetOrientationDegrees(a)
    f.Reference().SetPosition(q)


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


def via(n, x, y):
    t = pcbnew.PCB_VIA(b); t.SetPosition(P((x, y))); t.SetWidth(MM(.6)); t.SetDrill(MM(.3)); t.SetNet(b.FindNet(n)); b.Add(t)


def outline(n, pr, pts):
    z = [z for z in b.Zones() if z.GetNetname() == n and z.GetAssignedPriority() == pr and z.IsOnLayer(F)]; assert len(z) == 1, (n, pr); c = pcbnew.SHAPE_LINE_CHAIN()
    for p in pts:
        c.Append(P(p))
    c.SetClosed(True); z[0].Outline().RemoveAllContours(); z[0].Outline().AddOutline(c); z[0].HatchBorder()


b.FindFootprintByReference("C203").FindPadByNumber("1" if b.FindFootprintByReference("C203").FindPadByNumber("1").GetNetname() == "+24V" else "2").SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)  # ток U201 идёт через эту площадку
outline("+24V", 23, [(121.15, 50.65), (127, 50.65), (127, 51.65), (125.5, 51.65), (125.5, 53.8), (123.75, 53.8), (123.75, 56.65), (122.5, 56.65), (122.5, 51.65), (121.15, 51.65)])
outline(SW, 34, [(119.6, 59.27), (122.75, 59.27), (122.75, 60.85), (121.95, 60.85), (121.95, 63), (124, 65.05), (124, 69.95), (119.6, 69.95)])
outline(RAW, 44, [(120.35, 74.9), (131.38, 74.9), (131.38, 77.25), (120.35, 77.25)])
outline(RAW, 97, [(130.2, 76.9), (131.38, 76.9), (131.38, 77.75), (133.44, 77.75), (133.44, 79.13), (131.69, 79.13), (131.69, 78.55), (130.2, 78.55)])
outline(OUT, 96, [(131.69, 75.75), (134.04, 75.75), (134.04, 82.03), (131.69, 82.03), (131.69, 81.45), (130.15, 81.45), (130.15, 80.77), (130.62, 80.77), (130.62, 78.95), (131.17, 78.95), (131.17, 80.77), (133.74, 80.77), (133.74, 77.42), (131.69, 77.42)])
outline(V5, 95, [(125.9, 77.58), (127.25, 77.58), (127.25, 78.8), (126.5, 78.8), (126.5, 81.04), (127.9, 81.04), (127.9, 81.52), (126.35, 81.52), (126.35, 82.3), (125.85, 82.3), (125.85, 80), (125.9, 79.9)])
# обратная связь: делитель R202, R203 и C207 на лицевой стороне; напряжение берётся с C213, после шунта
line(FB, F, .2, (126.05, 58.8), (127.525, 58.8)); line(FB, F, .2, (127.525, 57.12), (127.525, 58.8)); line(FB, F, .2, (127.525, 57.95), (130.725, 57.95))
line(GND, F, .2, (129.175, 58.75), (129.175, 61.55)); line(GND, F, .2, (128.455, 59.285), (129.175, 59.285)); line(GND, F, .2, (129.175, 60.15), (131.14, 60.15)); line(GND, F, .2, (129.175, 61.55), (130.06, 61.55))
route(OUT, F, .2, [(132.6, 76.725), (132.6, 75.25), (134.8, 75.25), (134.8, 73.05), (134, 73.05), (134, 58.8)], [.5, .5, .35, .35]); route(OUT, F, .2, [(134, 58.8), (132.375, 58.8), (132.375, 57.95)], [.3]); route(OUT, F, .2, [(132.375, 57.95), (131.55, 57.95), (131.55, 57.12), (129.175, 57.12)], [.3, .3])
# питание самой U201 от своих 5 В: L201, R215, C229, ножка 9
route(RAW, F, .3, [(132.9, 66.5), (132.9, 61.55), (131.91, 61.55)], [.5]); route(BIAS, F, .3, [(130.89, 61.55), (130.89, 62.4), (127.525, 62.4), (127.525, 61.55)], [.4, .4]); route(BIAS, F, .2, [(127.525, 61.55), (126.6, 61.55), (126.6, 60.75), (124.65, 60.75), (124.65, 59.875)], [.4, .4, .3])
route(SS, F, .2, [(125.65, 59.875), (125.65, 60.15), (127.525, 60.15)], [.2]); route(BOOT, F, .2, [(123.15, 59.875), (123.15, 61.6), (122.625, 61.6)], [.3])
line(MODE, F, .2, (124.15, 59.875), (124.15, 61.6), (124.15, 62.5)); route(MODE, B, .2, [(124.15, 62.5), (124.15, 59.375), (125.7, 59.375), (125.7, 55.4), (126.35, 55.4)], [.7, .7, .3])
line(DA, F, .2, (124.65, 56.225), (124.65, 55.05), (124.55, 54.95)); route(DA, F, .2, [(128.25, 55.2), (127.525, 55.2), (127.525, 55.72)], [.3]); route(MODE, F, .2, [(125.15, 56.225), (125.15, 55.4), (126.35, 55.4)], [.3])
route(PG, F, .2, [(129.75, 53.15), (129.75, 54.85), (134.12, 54.85), (134.12, 56.05)], [.4, .4]); line(PG, F, .2, (130.725, 54.85), (130.725, 55.72)); tee(PG, F, .2, 130.725, 54.85, .25, 0, 1)
# U202, U207, U205
line(V5, F, .2, (124.375, 79.55), (126.3, 79.55))
line(PG, F, .2, (128.825, 80.26), (128.825, 79.695), (128.6, 79.47)); line("Net-(U205-SENSE)", B, .3, (130.35, 66.7875), (130.35, 68.14)); line(RAW, B, .3, (130.35, 69.16), (130.35, 70.5))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
