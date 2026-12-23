#!/usr/bin/env python3
"""prune.py BOARD DRC.json : trim the free ends of tracks that KiCad reports as dangling, back to the last contact with
their own net (pad, via, another track). Only the upper zone (y < 44.72): the channels are frozen. Also removes a micro via
that stands on a through via of the same net (hole_to_hole). Prints every cut. Run again after a new DRC until nothing is left."""
import sys, json, math, pcbnew
mm = pcbnew.ToMM; FM = pcbnew.FromMM; YMAX = 44.72
fn, drc = sys.argv[1:3]
b = pcbnew.LoadBoard(fn); d = json.load(open(drc))
ids = lambda kind: [i['uuid'] for v in d['violations'] if v['type'] == kind for i in v['items']]
T = {t.m_Uuid.AsString(): t for t in b.GetTracks()}
KEEP = []
P = lambda v: (mm(v.x), mm(v.y))
def contacts(t):
    """parameters s (mm from start) where the axis of t touches other copper of its net on its layer"""
    a, e = P(t.GetStart()), P(t.GetEnd()); L = math.dist(a, e); lay = t.GetLayer(); out = []
    n = max(2, int(L / 0.005)); near = []
    for o in b.GetTracks():
        if o.m_Uuid.AsString() != t.m_Uuid.AsString() and o.GetNetCode() == t.GetNetCode() and o.IsOnLayer(lay): near.append(o)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(lay): near.append(p)
    box = t.GetBoundingBox(); near = [o for o in near if o.GetBoundingBox().Intersects(box)]
    for k in range(n + 1):
        q = (a[0] + (e[0] - a[0]) * k / n, a[1] + (e[1] - a[1]) * k / n); v = pcbnew.VECTOR2I(FM(q[0]), FM(q[1]))
        if any(o.HitTest(v) for o in near): out.append((k * L / n, q, near))
    # anchor = exact node (end of another track, centre of a via or pad) on the axis, if there is one
    nodes = []
    for o in near:
        pts = [P(o.GetStart()), P(o.GetEnd())] if o.Type() in (pcbnew.PCB_TRACE_T, pcbnew.PCB_ARC_T) else [P(o.GetPosition())]
        for q in pts:
            s = ((q[0] - a[0]) * (e[0] - a[0]) + (q[1] - a[1]) * (e[1] - a[1])) / L
            off = abs((q[0] - a[0]) * (e[1] - a[1]) - (q[1] - a[1]) * (e[0] - a[0])) / L
            if -0.01 <= s <= L + 0.01 and off < 0.06: nodes.append((min(max(s, 0), L), off))
    return a, e, L, [x[0] for x in out], nodes
for u in dict.fromkeys(ids('track_dangling')):
    t = T[u]; name = t.GetNetname().split('/')[-1]; lay = b.GetLayerName(t.GetLayer())
    if max(mm(t.GetStart().y), mm(t.GetEnd().y)) > YMAX: print('SKIP channel zone', name); continue
    if t.Type() == pcbnew.PCB_ARC_T:
        print('cut arc', name, lay, P(t.GetStart()), round(mm(t.GetLength()), 3)); b.Remove(t); KEEP.append(t); continue
    a, e, L, touch, nodes = contacts(t)
    if not touch or L < 0.05: print('remove loose', name, lay, a, e); b.Remove(t); KEEP.append(t); continue
    def tight(s0):        # the exact node nearest to a contact
        c = [s for s, off in nodes if abs(s - s0) < 0.25]
        return min(c, key=lambda s: abs(s - s0)) if c else s0
    startfree = touch[0] > 0.02; endfree = touch[-1] < L - 0.02
    lo = tight(touch[0]) if startfree else 0.0; hi = tight(touch[-1]) if endfree else L
    if not startfree and not endfree:                 # both ends touch: a chord with an end off the node
        print('CHECK', name, lay, a, e, 'touches at both ends'); continue
    if hi - lo < 0.02:
        print('cut whole', name, lay, a, e, round(L, 3)); b.Remove(t); KEEP.append(t); continue
    at = lambda s: pcbnew.VECTOR2I(FM(a[0] + (e[0] - a[0]) * s / L), FM(a[1] + (e[1] - a[1]) * s / L))
    s0, s1 = at(lo), at(hi)
    if startfree: t.SetStart(s0)
    if endfree: t.SetEnd(s1)
    print('trim', name, lay, 'was', a, e, 'now', P(t.GetStart()), P(t.GetEnd()), 'cut', round(L - mm(t.GetLength()), 3))
for u in dict.fromkeys(ids('via_dangling')):           # a micro via whose inner branch is gone
    v = T.get(u)
    if v and v.Type() == pcbnew.PCB_VIA_T and v.GetViaType() == pcbnew.VIATYPE_MICROVIA and mm(v.GetY()) < YMAX: print('remove via', v.GetNetname().split('/')[-1], P(v.GetPosition())); b.Remove(v); KEEP.append(v)
for v in d['violations']:
    if v['type'] == 'hole_to_hole':
        x = [T[i['uuid']] for i in v['items'] if i['uuid'] in T]
        mic = [q for q in x if q.GetViaType() == pcbnew.VIATYPE_MICROVIA]
        if len(x) == 2 and len(mic) == 1 and x[0].GetNetCode() == x[1].GetNetCode():
            print('remove micro via', mic[0].GetNetname(), P(mic[0].GetPosition())); b.Remove(mic[0]); KEEP.append(mic[0])
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
