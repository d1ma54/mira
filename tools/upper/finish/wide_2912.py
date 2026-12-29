#!/usr/bin/env python3
"""wide_2912.py IN OUT : the supplies of the first four steps of the power walk as wide as the neighbours allow, narrowing to 80 % of a pin
right before it (29.12.2026, asked by the user). +18 V and -18 V from the slot to the ferrites and on to U106 / U107, +15 V from U106 to every
channel part. The narrowing is a smooth taper (a teardrop area on top of the narrow track). -15 V, U107 adjust and everything behind stay.
Needs shapely (sandbox venv). Afterwards drops_silk.py --in for the plain teardrops."""
import sys, math, collections, pcbnew
sys.path.append('/home/dima54/Projects/mira-sandbox/third_party/venv/lib/python3.12/site-packages')
from shapely.geometry import LineString, Polygon, Point; from shapely.strtree import STRtree; from shapely.ops import unary_union
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; VIA = pcbnew.PCB_VIA_T; L = b.GetLayerName; I = b.GetLayerID; CU = list(b.GetEnabledLayers().CuStack())
V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); P = lambda v: (v.x / 1e6, v.y / 1e6)
P15, S1, S2, M1, M2, G = '+15V', 'Net-(FB101-Pad1)', 'Net-(D101-K)', 'Net-(FB102-Pad1)', 'Net-(D102-A)', 'GND'
FP = {f.GetReference(): f for f in b.GetFootprints()}
def pads(r, n): return sorted((p for p in FP[r].Pads() if p.GetNumber() == str(n)), key=lambda p: p.GetPosition().y)
def pad(r, n, i=0): return pads(r, n)[i]
at = lambda r, n, i=0: P(pad(r, n, i).GetPosition())
# ---- what goes away
gone = collections.Counter(); KEEP = []
def erase(net, layers, x0, y0, x1, y1, vias=False):
    ls = {I(l) for l in layers}; ok = lambda v: x0 < mm(v.x) < x1 and y0 < mm(v.y) < y1
    for t in list(b.GetTracks()):
        if t.GetNetname() == net and t.Type() != VIA and t.GetLayer() in ls and ok(t.GetStart()) and ok(t.GetEnd()): b.Remove(t); KEEP.append(t); gone[net] += 1
    for z in list(b.Zones()):
        if z.IsTeardropArea() and z.GetNetname() == net and z.GetFirstLayer() in ls and ok(z.GetBoundingBox().GetCenter()): b.Remove(z); KEEP.append(z); gone[net + ' teardrop'] += 1
model = next(z for z in b.Zones() if z.IsTeardropArea()).Duplicate(False).Cast(); prio = max(z.GetAssignedPriority() for z in b.Zones())
ALL = ('F.Cu', 'B.Cu', 'In1.Cu', 'In6.Cu')
erase(P15, ALL, 20, 66, 153.6, 84); erase(P15, ('F.Cu',), 145.9, 31.4, 146.3, 37.7); erase(P15, ('F.Cu',), 146.05, 37, 153.6, 46.1); erase(P15, ('F.Cu',), 145.5, 37.7, 145.6, 40)
for n in (S2,): erase(n, ('F.Cu',), 130, 24, 153, 46)
erase(M2, ('B.Cu',), 130, 24, 153, 46); erase(S1, ('F.Cu', 'B.Cu'), 130, 60, 138, 89); erase(S1, ('In1.Cu',), 130, 44.5, 138, 89); erase(M1, ('F.Cu', 'B.Cu', 'In4.Cu'), 130, 43, 141, 89)
for t in list(b.GetTracks()):                       # the top of the +18 V entry stays: pinned by the register output beside it
    if t.GetNetname() == P15 and t.Type() != VIA and L(t.GetLayer()) == 'F.Cu' and mm(t.GetStart().y) < 46.1 and mm(t.GetStart().x) > 146.3 and mm(t.GetEnd().y) > 37.5: b.Remove(t); KEEP.append(t); gone[P15] += 1
erase(G, ('F.Cu',), 151.1, 30.3, 151.8, 31.4)
# ---- neighbours: copper of other nets per layer, with the clearance that holds for a +/- supply track there
LOW = lambda n: any(s in n for s in ('/LINE', '/SENSE')) or n.endswith('/F') or 'C-S3)' in n
OB = collections.defaultdict(list)
def put(it, l, net, kind):
    s = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(s, l, 0, 2000, pcbnew.ERROR_OUTSIDE)
    for i in range(s.OutlineCount()):
        o = s.Outline(i); OB[l].append((Polygon([(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]), net, .5 if kind != 'pad' and LOW(net) and l in (pcbnew.F_Cu, pcbnew.B_Cu) else .2))
for t in b.GetTracks():
    for l in CU:
        if t.IsOnLayer(l): put(t, l, t.GetNetname(), 'track')
for f in FP.values():
    for p in f.Pads():
        for l in CU:
            if p.IsOnLayer(l): put(p, l, p.GetNetname(), 'pad')
IX = {l: STRtree([o[0] for o in v]) for l, v in OB.items()}
def room(net, l, ls): return min([2 * (OB[l][i][0].distance(ls) - OB[l][i][2]) for i in IX[l].query(ls.buffer(1.6)) if OB[l][i][1] != net] or [9])
# ---- a path with rounded corners, cut anywhere
class Path:
    def __init__(s, pts, r):
        s.seg = []; cur = pts[0]; n = len(pts); T = []
        for i in range(1, n - 1):
            a, c, e = pts[i - 1], pts[i], pts[i + 1]; u = [(a[k] - c[k]) / math.dist(a, c) for k in (0, 1)]; w = [(e[k] - c[k]) / math.dist(e, c) for k in (0, 1)]
            ang = math.acos(max(-1, min(1, u[0] * w[0] + u[1] * w[1]))); R = r[i - 1] if isinstance(r, (list, tuple)) else r
            if math.pi - ang < 1e-3: T.append(None); continue
            t = R / math.tan(ang / 2); m = math.hypot(u[0] + w[0], u[1] + w[1]); d = R / math.sin(ang / 2); o = (c[0] + (u[0] + w[0]) / m * d, c[1] + (u[1] + w[1]) / m * d)
            T.append(((c[0] + u[0] * t, c[1] + u[1] * t), (c[0] + w[0] * t, c[1] + w[1] * t), o, R))
        for q in T:
            if q is None: continue
            assert math.dist(cur, q[0]) > -1e-6; s.line(cur, q[0]); a0 = math.atan2(q[0][1] - q[2][1], q[0][0] - q[2][0]); a1 = math.atan2(q[1][1] - q[2][1], q[1][0] - q[2][0]); da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
            s.seg.append(('a', q[2], q[3], a0, da, abs(da) * q[3], q[0], q[1])); cur = q[1]
        s.line(cur, pts[-1]); s.len = sum(q[5] for q in s.seg)
    def line(s, a, c):
        if math.dist(a, c) > 1e-6: s.seg.append(('l', a, c, 0, 0, math.dist(a, c), a, c))
    def on(s, q, k):
        if k <= 0: return q[6]
        if k >= 1: return q[7]
        return (q[1][0] + (q[2][0] - q[1][0]) * k, q[1][1] + (q[2][1] - q[1][1]) * k) if q[0] == 'l' else (q[1][0] + q[2] * math.cos(q[3] + q[4] * k), q[1][1] + q[2] * math.sin(q[3] + q[4] * k))
    def pt(s, d):
        for q in s.seg:
            if d <= q[5] or q is s.seg[-1]: return s.on(q, d / q[5])
            d -= q[5]
    def ls(s, a, c): n = max(2, int((c - a) / .04) + 2); return LineString([s.pt(a + (c - a) * i / (n - 1)) for i in range(n)])
    def tracks(s, net, l, a, c, w):
        d = 0
        for q in s.seg:
            u, v = max(a - d, 0), min(c - d, q[5]); d += q[5]
            if v - u < 1e-4: continue
            t = pcbnew.PCB_ARC(b) if q[0] == 'a' else pcbnew.PCB_TRACK(b); t.SetStart(V(s.on(q, u / q[5])))
            if q[0] == 'a': t.SetMid(V(s.on(q, (u + v) / 2 / q[5])))
            t.SetEnd(V(s.on(q, v / q[5]))); t.SetWidth(round(w * 1e6)); t.SetLayer(l); t.SetNet(b.FindNet(net)); b.Add(t)
def taper(path, net, l, a, wa, c, wc):              # smooth change of width between the places a and c of the path
    global prio
    n = 14; C = [Point(path.pt(a + (c - a) * i / n)).buffer((wa + (wc - wa) * i / n) / 2, 24) for i in range(n + 1)]
    o = unary_union([unary_union([p, q]).convex_hull for p, q in zip(C, C[1:])]).simplify(.0015)
    z = model.Duplicate(False).Cast(); z.SetLayer(l); z.SetNet(b.FindNet(net)); u = z.Outline(); u.RemoveAllContours(); u.NewOutline()
    for q in list(o.exterior.coords)[:-1]: u.Append(V(q))
    prio += 1; z.SetAssignedPriority(prio); b.Add(z)
REP = collections.defaultdict(set)
def leave(path, p, back):                           # length of the path inside the pad p at its start / end
    d = 0
    while d < path.len and p.HitTest(V(path.pt(path.len - d if back else d))): d += .01
    return d
def wide(name, net, layer, pts, r, W, a=None, c=None, na=None, nc=None, fixed=False):
    """W the wished width; a, c = pads at the ends with the widths na, nc allowed there (None: no narrowing)"""
    l = I(layer); p = Path(pts, r); D = lambda n, w: 0 if n is None or n >= w - .011 else max(.62 * w, w - n)
    ea = leave(p, a, False) if a is not None else 0; ec = leave(p, c, True) if c is not None else 0
    w = W
    while True:
        s0, s1 = ea + D(na, w), p.len - ec - D(nc, w)
        if s1 - s0 > .05 or w <= max(na or 0, nc or 0):
            free = room(net, l, p.ls(max(0, min(s0, p.len)), max(0, min(max(s1, s0 + .01), p.len))))
            if fixed or free >= w - 1e-3: break
        w = round(w - .01, 3); assert w > .09, name
    if na is not None and na >= w - .011: na = None
    if nc is not None and nc >= w - .011: nc = None
    s0 = ea + D(na, w) if na else 0; s1 = p.len - ec - D(nc, w) if nc else p.len
    if na: p.tracks(net, l, 0, s0, na); taper(p, net, l, ea, na, s0, w)
    p.tracks(net, l, s0, s1, w)
    if nc: p.tracks(net, l, s1, p.len, nc); taper(p, net, l, s1, w, p.len - ec, nc)
    REP[name].add((w, na, nc)); return p
def steps(name, net, layer, pts, r, W):             # one path, widths by place: [(from, to, width)], tapers in the gaps
    l = I(layer); p = Path(pts, r)
    for (a, c, w) in W:
        a, c = max(a, 0), min(c, p.len); f = room(net, l, p.ls(a, c)); print('   %s %.1f-%.1f of %.1f mm: width %.2f, room %.3f' % (name, a, c, p.len, w, f)); assert f >= w - 1e-3; p.tracks(net, l, a, c, w)
    for (a, c, w), (a2, c2, w2) in zip(W, W[1:]): p.tracks(net, l, c, a2, min(w, w2)); taper(p, net, l, c, w, a2, w2)
    return p
# ---- the slot to the ferrites
for net, x0, x1, xv, sides in ((S1, *[at('J101', n)[0] for n in (122, 123)], None, 'FB'), (M1, *[at('J101', n)[0] for n in (125, 126)], None, 'FB')):
    for s in ('F.Cu', 'B.Cu'): wide('contacts', net, s, [(x0, 87.5), (x0, 85.2), (x1, 85.2), (x1, 87.5)], .3, .48)
xa = (at('J101', 122)[0] + at('J101', 123)[0]) / 2; xb = (at('J101', 125)[0] + at('J101', 126)[0]) / 2
p = steps('+18 V, F', S1, 'F.Cu', [(xa, 85.2), (xa, 83.955), (xa + .605, 83.35), (134.155, 83.35), (134.75, 82.755), (134.75, 66.4)], .85, [(0, 3.05, .8), (3.75, 99, .3)]); taper(p, S1, I('F.Cu'), 0, 1.05, .75, .8)      # rounded shoulders where the line leaves the two contacts
steps('+18 V, In1', S1, 'In1.Cu', [(134.75, 66.4), (137.1, 64.05), (137.1, 44.7)], 1.5, [(0, 2.7, .35), (3.6, 14.2, 1.0), (15.2, 99, .35)])
steps('-18 V, In4', M1, 'In4.Cu', [(xb, 85.2), (134.9, 85.2 - (134.9 - xb)), (134.9, 59.9), (140.55, 54.25), (140.55, 43.88)], [.6, .3, 2], [(0, 3.9, .45), (4.8, 13.5, 1.0), (14.4, 26.0, .33), (27.0, 99, 1.0)])
wide('-18 V, FB102', M1, 'B.Cu', [(140.55, 43.88), at('FB102', 1)], .5, .7)
# ---- behind the ferrites: the same on both sides
for net, s, fb, c1, c2, c3, d, dp, c4, u, un, ui in ((S2, 'F.Cu', 'FB101', 'C101', 'C102', 'C150', 'D101', 1, 'C151', 'U106', 3, 0), (M2, 'B.Cu', 'FB102', 'C103', 'C104', 'C160', 'D102', 2, 'C161', 'U107', 2, 0)):
    n = '18 V behind the ferrite '
    wide(n + 'FB-C', net, s, [at(fb, 2), at(c1, 1)], 1, .76); wide(n + 'C-C', net, s, [at(c1, 1), at(c2, 1)], 1, .92); wide(n + 'C-C', net, s, [at(c2, 1), at(c3, 1)], 1, .92); wide(n + 'C-D', net, s, [at(c3, 1), at(d, dp)], 1, .72)
    wide(n + 'D-C151', net, s, [at(d, dp), (at(d, dp)[0], at(c4, 1)[1]), at(c4, 1)], 1.0, .9, pad(d, dp), pad(c4, 1), .72, .43)
    if u == 'U106': wide(n + 'C151-U106', net, s, [at(c4, 1), at(u, un)], 1, .43)
    else: wide(n + 'C161-U107', net, s, [at(c4, 1), at(u, 2, 0)], 1, .9, pad(c4, 1), pad(u, 2, 0), .43); wide(n + 'U107', net, s, [at(u, 2, 0), at(u, 2, 1)], 1, 1.2)
# ---- +15 V from U106 to its vias
F = 'F.Cu'; tab = at('U106', 2, 1); cap = at('C154', 1); c3 = at('C153', 1); d5 = at('D105', 1)
wide('+15 V U106', P15, F, [at('U106', 2, 0), tab], 1, 1.2); wide('+15 V U106-C154', P15, F, [tab, cap], 1, .9, pad('U106', 2, 1), pad('C154', 1), None, .43)
wide('+15 V C154-C153', P15, F, [cap, (c3[0], cap[1]), c3], 1.0, .9, pad('C154', 1), pad('C153', 1), .43); wide('+15 V C153-D105', P15, F, [c3, d5], 1, .72)
wide('+15 V D105-vias', P15, F, [d5, (d5[0], 43.61), (152.625, 43.61 + 152.625 - d5[0]), (152.625, 46.0)], .95, .72)
r = at('R122', 1); wide('+15 V R122', P15, F, [(r[0], tab[1]), r], 1, .75)
v = at('C152', 2); e = at('R121', 2); wide('C152 ground', G, F, [v, (v[0], 30.35), (e[0], 30.35)], .4, .4)
# ---- +15 V in the sixteen channels
for ch in range(16):
    k = ch % 8; s = 1 if ch >= 8 else -1; o, i = ('F.Cu', 'In1.Cu') if s > 0 else ('B.Cu', 'In6.Cu'); ax = 30.825 + 16 * k; R = lambda p, n: f'{p}{7 + ch}{n:02d}'; X = lambda x, y: (ax + s * x, y)
    c9, c11, c15, c17, c19 = (R('C', n) for n in (9, 11, 15, 17, 19)); u2, u3, u4, u5, u6, u7 = (R('U', n) for n in (2, 3, 4, 5, 6, 7)); A = lambda r, n=1: at(r, n)
    wide('ch C09-U02', P15, o, [A(c9), A(u2, 5)], 1, .8, pad(c9, 1), pad(u2, 5), .43, .48)
    wide('ch C09-C11', P15, o, [A(c9), (A(c11)[0], A(c9)[1]), A(c11)], .8, .43)
    q = A(u3, 5); dy = A(c11)[1] - q[1]; wide('ch C11-U03', P15, o, [A(c11), (q[0] + s * (.32 + dy), A(c11)[1]), (q[0] + s * .32, q[1]), q], [2.6, .1], .4)      # 0.4 mm only: the pads of the node F (C#06, R#10) are 0.49 mm away, the specification (12.6) asks for 0.5
    q = A(u4, 11); dx = abs(q[0] - A(c11)[0]); wide('ch C11-U04 inside', P15, i, [A(c11), (q[0], A(c11)[1] + dx), q], 1.0, .3)
    wide('ch C17-C15', P15, o, [A(c17), A(c15)], 1, .43)
    q, a = A(u6, 5), A(c15); j = abs(q[0] - a[0]); p6 = wide('ch C15-U06', P15, o, [a, (a[0], 79.8), (q[0], 79.8 - j), q], 1.1, .48); taper(p6, P15, I(o), .27, .64, .57, .48)      # shoulders of the joint in C#15
    q, a = A(u7, 5), A(c19); j = abs(q[0] - a[0]); wide('ch C19-U07', P15, o, [a, (q[0], a[1] - j), q], .3, .8, pad(c19, 1), pad(u7, 5), .51, .48)
    q, a = A(u5, 11), A(c15); h = 81.375; wide('ch C15-U05', P15, o, [a, (a[0] + s * .19, a[1]), (a[0] + s * (.19 + h - a[1]), h), (q[0] - s * (.628 + q[1] - h), h), (q[0] - s * .628, q[1]), q], [.15, .3, .3, .3], .1, fixed=True)      # 0.1 mm only, in the middle between the pads of R#13 (LINE and S3): 0.375 mm to both, the specification asks for 0.5, was 0.20 to LINE
for n, w in REP.items(): print('  ', n, 'width / at the pads', sorted(w, key=str))
print('removed', dict(gone)); b.Save(sys.argv[2])
