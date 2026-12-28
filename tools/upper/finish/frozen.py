#!/usr/bin/env python3
"""frozen.py BASE NEW : what changed in the channels (y > 44.72): tracks, vias, teardrops, parts, by net. A report, not a ban: the channels may be changed (28.12.2026)."""
import sys, collections, pcbnew
Y = pcbnew.FromMM(44.72); r = lambda v: (round(v.x / 1000), round(v.y / 1000))
def items(fn):
    b = pcbnew.LoadBoard(fn); C = set()
    for t in b.GetTracks():
        if min(t.GetStart().y, t.GetEnd().y) > Y: C.add((t.GetNetname(), t.GetClass(), t.GetLayer(), *sorted((r(t.GetStart()), r(t.GetEnd()))), t.GetWidth(t.TopLayer()) if t.Type() == pcbnew.PCB_VIA_T else t.GetWidth()))
    for z in b.Zones():
        q = z.GetBoundingBox()
        if z.IsTeardropArea() and q.GetTop() > Y: C.add((z.GetNetname(), 'teardrop', z.GetLayer(), r(q.GetPosition()), r(q.GetEnd()), 0))
    for f in b.GetFootprints():
        if f.GetPosition().y > Y: C.add((f.GetReference(), 'part', f.GetLayer(), r(f.GetPosition()), (round(f.GetOrientationDegrees()),), 0))
    return C
a, c = items(sys.argv[1]), items(sys.argv[2])
n = collections.Counter((x[0].split('/')[-1], x[1], s) for s, d in (('gone', a - c), ('new', c - a)) for x in d)
print('channel items', len(a), 'changed', sum(n.values()), dict(n.most_common(25)))
