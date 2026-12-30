#!/usr/bin/env python3
"""centre.py BOARD [--json FILE] : tracks that leave a pad straight but beside its centre (30.12.2026, asked by the project manager).
For every straight track that crosses the edge of a pad of its net: the distance from the pad centre to the line of the track. 0.02 mm and less is the centre."""
import sys, math, json, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = lambda v: (v.x / 1e6, v.y / 1e6); by = collections.defaultdict(list); out = []
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_TRACE_T: by[t.GetNetCode(), t.GetLayer()].append(t)
for f in b.GetFootprints():
    for p in f.Pads():
        for l in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not p.IsOnLayer(l) or not p.GetNetCode(): continue
            sh = p.GetEffectiveShape(l); c = mm(p.GetPosition()); bb = p.GetBoundingBox(); seen = set()
            for t in by[p.GetNetCode(), l]:
                if not bb.Intersects(t.GetBoundingBox()): continue
                i, j = sh.Collide(t.GetStart(), 0), sh.Collide(t.GetEnd(), 0)
                if i == j: continue
                a, e = (mm(t.GetStart()), mm(t.GetEnd())) if i else (mm(t.GetEnd()), mm(t.GetStart())); m = math.dist(a, e)
                if m < .02: continue
                u = ((e[0] - a[0]) / m, (e[1] - a[1]) / m); d = u[0] * (c[1] - a[1]) - u[1] * (c[0] - a[0])
                if abs(d) <= .02: continue
                k = (round(u[0], 2), round(u[1], 2), round(d, 3))
                if k in seen: continue
                seen.add(k); out.append(dict(pad=f.GetReference() + '.' + p.GetNumber(), net=t.GetNetname(), lay=b.GetLayerName(l), w=t.GetWidth() / 1e6, c=c, a=a, e=e, off=round(abs(d), 3), slant=min(abs(u[0]), abs(u[1])) > .05, size=(round(bb.GetWidth() / 1e6, 2), round(bb.GetHeight() / 1e6, 2))))
if '--json' in sys.argv: json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w'))
print('beside the centre', len(out), 'slanted', sum(r['slant'] for r in out))
