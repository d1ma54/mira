#!/usr/bin/env python3
"""exits.py BOARD [--json FILE] : how tracks leave the pads (30.12.2026, asked by the project manager). A track must cross the edge of a pad as a straight piece
aimed at the pad centre and go on straight for a while; only then it may turn. Finds: 'arc' = an arc crosses the edge of the pad, 'near' = the straight piece
outside the pad is shorter than NEED before an arc or a bend."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; VT, AT = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; P = lambda v: (v.x / 1e6, v.y / 1e6)
NEED = lambda w: .1                                       # straight copper outside the pad, mm
T = collections.defaultdict(list); E = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() == VT: continue
    T[(t.GetNetCode(), t.GetLayer())].append(t)
    for e in (t.GetStart(), t.GetEnd()): E[(t.GetNetCode(), t.GetLayer(), round(e.x / 2e3), round(e.y / 2e3))].append(t)
def at(n, l, q, me):
    x, y = round(q.x / 2e3), round(q.y / 2e3); return [t for i in (-1, 0, 1) for j in (-1, 0, 1) for t in E.get((n, l, x + i, y + j), ()) if t is not me]
def cross(shape, a, c):
    """share of the way from a (inside) to c (outside) where the edge is"""
    lo, hi = 0., 1.
    for _ in range(18):
        m = (lo + hi) / 2; q = pcbnew.VECTOR2I(int(a.x + (c.x - a.x) * m), int(a.y + (c.y - a.y) * m))
        if shape.Collide(q, 0): lo = m
        else: hi = m
    return lo
out = []
for p in b.GetPads():
    if not p.GetNetCode(): continue
    for l in p.GetLayerSet().CuStack():
        L = T.get((p.GetNetCode(), l))
        if not L: continue
        bb = p.GetBoundingBox(); shape = None
        for t in L:
            if not bb.Intersects(t.GetBoundingBox()): continue
            shape = shape or p.GetEffectiveShape(l); s, e = t.GetStart(), t.GetEnd(); a, c = shape.Collide(s, 0), shape.Collide(e, 0)
            if a == c: continue
            if c: s, e = e, s
            r = dict(pad=f'{p.GetParentFootprint().GetReference()}.{p.GetNumber()}', net=p.GetNetname(), lay=b.GetLayerName(l), w=mm(t.GetWidth()), c=P(p.GetPosition()), a=P(s), e=P(e))
            if t.Type() == AT and t.GetRadius() > 5e6: continue                      # as good as straight
            if t.Type() == AT: out.append(dict(r, kind='arc', R=round(mm(t.GetRadius()), 3))); continue
            k = cross(shape, s, e); n = mm(math.hypot(e.x - s.x, e.y - s.y)); free = n * (1 - k); r.update(free=round(free, 3))
            if free >= NEED(r['w']) - .003: continue
            nx = at(p.GetNetCode(), l, e, t); d = (e.x - s.x, e.y - s.y)
            via = any(v.Type() == VT and v.GetNetCode() == p.GetNetCode() and v.HitTest(e) for v in b.GetTracks()) if not nx or len(nx) > 1 else False
            if via: continue
            def turns(o):
                if o.Type() == AT: return True
                q = (o.GetEnd().x - o.GetStart().x, o.GetEnd().y - o.GetStart().y); return abs(d[0] * q[1] - d[1] * q[0]) > .02 * math.hypot(*d) * math.hypot(*q)
            if nx and all(turns(o) for o in nx): out.append(dict(r, kind='near', next=[o.GetClass()[4:] for o in nx]))
if '--json' in sys.argv: json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w'))
C = collections.Counter
print('places', len(out), dict(C(r['kind'] for r in out)), 'by layer', dict(C(r['lay'] for r in out)))
if '-v' in sys.argv:
    for r in out: print(r)
