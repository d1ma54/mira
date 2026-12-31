"""Power card: the supply comes to the capacitor first and only from there to the chip (user, 31.12.2026). Before, the via of the supply stood at the pin and the capacitor hung on a branch.
Where the capacitor sits on the other side of the board, the via between it and the pin no longer touches the supply layer In2: a small rule area keeps the copper away from it.

/usr/bin/python3 tools/power/capfirst_3112.py board.kicad_pcb        then offpad_3112.py"""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM; P = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y)); F, B, IN2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu
A, IN, GND, V24, DR = "+3V3_AON", "Net-(D101-A1)", "GND", "+24V", "Net-(Q101-D)"; Q = math.sqrt(.5)


def net(n):
    r = b.FindNet(n); assert r, n; return r


def same(p, q): return abs(p.x - mm(q[0])) < 2000 and abs(p.y - mm(q[1])) < 2000


def rm(n, layer, *pairs):
    """tracks and arcs of the net between these ends"""
    for p, q in pairs:
        L = [t for t in b.GetTracks() if t.GetClass() != "PCB_VIA" and t.GetNetname() == n and t.GetLayer() == layer and (same(t.GetStart(), p) and same(t.GetEnd(), q) or same(t.GetStart(), q) and same(t.GetEnd(), p))]
        assert L, (n, p, q)
        for t in L:
            b.Delete(t)


def novia(n, *at):
    for p in at:
        L = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and t.GetNetname() == n and same(t.GetPosition(), p)]; assert len(L) == 1, (n, p, len(L)); b.Delete(L[0])


def via(n, *at):
    for p in at:
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(*p)); v.SetWidth(mm(.6)); v.SetDrill(mm(.3)); v.SetNet(net(n)); b.Add(v)


def path(n, layer, pts, r=.25, w=.2):
    """right-angled path with an arc of radius r (less where the legs are short) at every corner"""
    pts = [tuple(p) for p in pts]; cur = pts[0]
    def seg(a, c):
        if math.dist(a, c) > 1e-4:
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net(n)); b.Add(t)
    for i in range(1, len(pts) - 1):
        p, q, s = pts[i - 1], pts[i], pts[i + 1]; u = [(p[k] - q[k]) / math.dist(p, q) for k in (0, 1)]; v = [(s[k] - q[k]) / math.dist(s, q) for k in (0, 1)]
        R = min(r, math.dist(p, q) / (2 if i > 1 else 1), math.dist(s, q) / (2 if i < len(pts) - 2 else 1)); a = tuple(q[k] + R * u[k] for k in (0, 1)); c = tuple(q[k] + R * v[k] for k in (0, 1)); o = [q[k] + R * (u[k] + v[k]) for k in (0, 1)]
        m = tuple(o[k] - R * Q * (u[k] + v[k]) for k in (0, 1)); seg(cur, a); t = pcbnew.PCB_ARC(b); t.SetStart(P(*a)); t.SetMid(P(*m)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(net(n)); b.Add(t); cur = c
    seg(cur, pts[-1])


def move(ref, dx, dy, text=True):
    f = b.FindFootprintByReference(ref); at = f.Reference().GetPosition(); f.Move(P(dx, dy))
    if not text:
        f.Reference().SetPosition(at)
    for i in b.GetDrawings():
        if i.GetParentGroup() and i.GetParentGroup().GetName() == "atlas " + ref:
            i.Move(P(dx, dy))


def outline(n, prio, pts):
    z = [z for z in b.Zones() if z.GetNetname() == n and z.GetAssignedPriority() == prio and not z.GetIsRuleArea()]; assert len(z) == 1, (n, prio)
    o = z[0].Outline(); o.RemoveAllContours(); o.NewOutline()
    for p in pts:
        o.Append(P(*p))


def off_plane(name, x0, y0, x1, y1):
    z = pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowZoneFills(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetLayer(IN2); z.SetZoneName(name)
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(P(*p))
    b.Add(z)


def pts(n, prio):
    o = [z for z in b.Zones() if z.GetNetname() == n and z.GetAssignedPriority() == prio and not z.GetIsRuleArea()][0].Outline().Outline(0); return [(round(o.CPoint(i).x / 1e6, 2), round(o.CPoint(i).y / 1e6, 2)) for i in range(o.PointCount())]


# U101 IN_SYS: the area on top no longer reaches the pin, the 24 V come along the bottom through C111
p = pts(IN, 37); i = p.index((37.07, 68.67)); assert p[i - 1] == (40.77, 72.38) and p[i + 2] == (41.98, 71.17); outline(IN, 37, p[:i - 1] + [(40.77, 71.17)] + p[i + 3:])
move("C111", 0, .1, False); rm(GND, B, ((39.0, 69.6), (39.0, 70.25))); path(GND, B, [(39.0, 69.7), (39.0, 70.25)])
# U101 IN: C102 stood 6 mm from the pins at the end of a branch, now it stands at them
rm(GND, F, ((25.1, 68.11), (25.975, 68.11)), ((25.1, 66.79), (25.975, 66.79))); novia(GND, (25.1, 66.79), (25.1, 68.11), (26.9, 67.425), (32.5, 66.5)); move("C102", 3.65, .35)
via(GND, (28.6, 67.14), (28.6, 68.46), (30.7, 67.8), (32.5, 66.1)); path(GND, F, [(28.6, 67.14), (29.625, 67.14)], w=.48); path(GND, F, [(28.6, 68.46), (29.625, 68.46)], w=.48)
p = pts(DR, 40); i = p.index((34.05, 67.45)); j = p.index((32.9, 69.15)); outline(DR, 40, [(31.8, 69.15), (31.8, 66.75), (33.4, 66.75), (33.4, 67.45)] + p[i:j + 1])
# U201, U203: the vias stood between the capacitors and the pins, now they stand outside the big capacitors
for d, prio, old, stubs, x, y in ((0, 23, [(122.4, 50.925), (121.55, 51.24), (122.525, 53.925), (124.9, 54.05), (123.025, 55.55), (125.85, 51.24)], [((121.55, 51.24), (123.225, 51.24)), ((125.85, 51.24), (124.925, 51.24))], (121.4, 122.1, 126.05, 126.75), 51.3),
                                (15.75, 22, [(137.9, 52.4), (140.65, 54.05), (138.15, 54.05), (139.4, 54.175), (138.775, 55.55)], [((137.9, 52.4), (138.975, 52.4))], (137.15, 137.85, 141.8, 142.5), 51.1)):
    rm(V24, F, *stubs); novia(V24, *old)
    via(V24, *[(q, y) for q in x]); path(V24, F, [(x[0], y), (123.225 + d, y)], w=.48); path(V24, F, [(x[3], y), (124.925 + d, y)], w=.48)
    p = pts(V24, prio)
    if d:
        i = p.index((137.97, 53.88)); k = p.index((141.5, 54.05)); outline(V24, prio, p[:i] + [(137.97, 53.88), (137.97, 51.65), (136.65, 51.65), (136.65, 50.65), (143.0, 50.65), (143.0, 51.65), (141.5, 51.65)] + p[k:])
    else:
        i = p.index((122.3, 54.05)); k = p.index((125.74, 54.05)); outline(V24, prio, p[:i] + [(122.3, 54.05), (122.3, 51.85), (120.9, 51.85), (120.9, 50.65), (127.25, 50.65), (127.25, 51.85), (125.74, 51.85)] + p[k:])
# Q301: the vias at the transistor are gone, the 24 V enter above C304 and below C305 and pass C304, C305 and C306
rm(V24, F, ((57.85, 66.3), (56.925, 66.3)), ((57.85, 61.2), (56.925, 61.2))); novia(V24, (59.445, 63.45), (60.275, 64.05), (57.9, 63.925), (57.85, 62.0), (57.85, 61.2), (56.9, 62.55), (57.85, 66.3), (56.9, 66.925), (56.9, 58.3))
via(V24, *[(x, y) for y in (58.43, 67.2) for x in (56.25, 56.925, 57.6)])
p = pts(V24, 25); i = p.index((57.85, 50.65)); outline(V24, 25, [(55.9, 67.79), (55.9, 50.65), (57.9, 50.65), (57.9, 61.45)] + [q for q in p if q[0] > 58] + [(57.9, 64.95), (57.9, 67.79)])
# U102: the hop to pin 6 no longer touches In2, its 3.3 V come from C106
off_plane("U102: 3.3 V through C106", 41.45, 52.1, 44.65, 53.3)
# U202: In2 -> C214 -> via -> pin 6
rm(A, B, ((122.125, 80.45), (122.125, 81.35)), ((122.125, 79.75), (122.125, 80.45))); novia(A, (122.125, 79.75), (122.125, 80.45), (121.9, 79.05)); rm(A, F, ((120.175, 79.05), (121.9, 79.05)), ((122.125, 80.9), (122.125, 80.45)), ((122.325, 81.1), (122.125, 80.9)), ((122.325, 81.1), (124.125, 81.1)))
for t in [t for t in b.GetTracks() if t.GetNetname() == GND and 122.6 < t.GetStart().x / 1e6 < 124.6 and 79.7 < t.GetStart().y / 1e6 < 81.5 and 122.6 < t.GetEnd().x / 1e6 < 124.6 and 79.7 < t.GetEnd().y / 1e6 < 81.5]:
    b.Delete(t)
move("C214", 0, -1.325); via(A, (122.125, 79.05), (122.125, 81.0)); path(A, F, [(120.175, 79.05), (122.125, 79.05)]); path(A, B, [(122.125, 79.05), (122.125, 80.025), (122.125, 81.0)][::2]); path(A, F, [(122.125, 81.0), (124.125, 81.0)]); path(A, F, [(124.125, 81.0), (124.375, 81.0), (124.375, 80.55)])
via(GND, (123.05, 79.1)); path(GND, F, [(124.375, 80.05), (123.05, 80.05), (123.05, 79.1)]); path(GND, B, [(123.775, 80.025), (123.775, 79.1), (123.05, 79.1)]); off_plane("U202: 3.3 V through C214", 121.55, 80.4, 122.7, 81.55)
# U204: C228 stood past the via of pin 6, now it stands before it
rm(A, B, ((137.75, 81.375), (144.7, 81.375))); rm(A, F, ((140.125, 80.55), (140.125, 81.4))); novia(A, (140.125, 81.4)); rm(GND, B, ((137.75, 78.9), (137.75, 79.725)))
move("C228", 3.75, 0); via(A, (140.125, 81.375)); path(A, F, [(140.125, 80.55), (140.125, 81.375)]); path(A, B, [(140.125, 81.375), (141.5, 81.375)]); path(A, B, [(141.5, 81.375), (144.7, 81.375)]); path(GND, B, [(141.5, 79.725), (138.95, 79.725), (138.95, 80.05)])
# U305: via -> C332 -> pin 8
rm(A, F, ((100.11, 68.85), (100.21, 68.85)), ((100.21, 68.85), (100.21, 68.55)), ((99.6, 68.85), (99.91, 68.85)), ((99.91, 68.85), (100.11, 68.85)), ((100.21, 68.85), (100.21, 68.95)), ((100.21, 68.95), (100.21, 69.245)), ((100.21, 68.55), (100.21, 67.95)), ((99.91, 68.85), (100.21, 68.55)), ((100.11, 68.85), (100.21, 68.95)), ((100.21, 69.245), (101.025, 69.245)))
rm(GND, F, ((99.19, 67.2), (99.19, 67.95))); move("C332", -.21, 0); novia(GND, (99.19, 67.2)); via(GND, (98.98, 67.17)); path(GND, F, [(98.98, 67.17), (98.98, 67.95)]); path(A, F, [(99.6, 68.85), (99.6, 67.95), (100.0, 67.95)]); path(A, F, [(100.15, 67.95), (100.15, 69.245), (101.025, 69.245)])
# U401: via -> C401 -> C402 -> pins 6, 7, 8
novia(A, (105.525, 60.95)); rm(A, B, ((105.85, 61.4), (105.85, 62.375)), ((105.525, 60.05), (105.525, 60.95)), ((105.525, 60.05), (105.75, 60.05)), ((105.85, 62.375), (105.9, 62.375)), ((105.75, 60.05), (105.75, 61.4)), ((105.75, 61.4), (105.85, 61.4)))
path(A, B, [(104.075, 60.05), (105.525, 60.05)]); path(A, B, [(105.525, 60.05), (105.525, 61.3), (105.9, 61.3), (105.9, 62.375)])
# U402: the trunk goes to C410, from there through the via to pin 1; the branch of the connector leaves the trunk lower
rm(A, F, ((116.1, 52.8), (115.6, 52.3)), ((116.1, 52.8), (115.6, 53.3)), ((115.6, 52.8), (116.1, 52.8)), ((116.1, 52.8), (117.1, 52.8)), ((117.1, 52.8), (117.35, 53.05)), ((117.35, 53.05), (117.35, 53.65)))
path(A, F, [(115.6, 53.25), (117.35, 53.25), (117.35, 53.65)]); off_plane("U402: 3.3 V through C410", 115.55, 51.85, 116.65, 52.95)
# U403: the track to pin 1 leaves the pad of C411
rm(A, B, ((101.45, 56.6), (101.55, 56.6)), ((101.85, 55.47), (101.85, 55.87)), ((101.15, 56.9), (101.15, 57.175)), ((101.85, 55.87), (101.85, 56.3)), ((101.55, 56.6), (101.85, 56.3)), ((101.45, 55.47), (101.85, 55.87)), ((101.45, 56.6), (101.15, 56.9)), ((102.25, 55.47), (101.85, 55.87)))
move("C411", .075, 0); path(A, B, [(101.15, 55.47), (101.15, 57.175)])
# U406: the track ran under C406 to pin 14, now it runs into C406
rm(A, B, ((69.97, 66.65), (70.07, 66.65)), ((70.07, 66.65), (70.07, 66.55)), ((69.77, 66.65), (69.97, 66.65)), ((69.97, 66.65), (70.07, 66.55)), ((69.77, 66.65), (70.07, 66.95)), ((67.8, 66.65), (69.77, 66.65)))
path(A, B, [(67.8, 66.65), (69.1, 66.65), (69.1, 66.28), (70.07, 66.28)]); path(A, B, [(70.07, 66.55), (70.07, 66.95)])
# capacitors with no room for a via beside the pad: a little apart
move("C326", -.35, 0); move("C327", .03, 0); move("C328", .03, 0); move("C330", -.15, .1); novia(GND, (104.15, 64.675)); via(GND, (104.05, 64.675))
rm(GND, F, ((93.86, 55.4), (93.86, 54.525))); novia(GND, (91.15, 54.55), (92.775, 53.675), (93.86, 55.4))
via(GND, (94.45, 55.4), (95.15, 55.4)); path(GND, F, [(92.75, 54.525), (94.45, 54.525), (94.45, 55.4)], w=.48); path(GND, F, [(94.45, 55.4), (95.15, 55.4)], w=.48)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[1]); print("done")
