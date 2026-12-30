#!/usr/bin/env python3
"""lost_drops.py IN [OUT] : teardrops whose via, pad or track is gone. DRC does not see them: they belong to the right net and touch nothing.
A teardrop must touch a track of its net on its layer and a via or a pad of its net."""
import sys, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; S = pcbnew
tr, vi, pa = (collections.defaultdict(list) for _ in range(3))
for t in b.GetTracks(): (vi if t.Type() == S.PCB_VIA_T else tr)[t.GetNetCode()].append(t)
for f in b.GetFootprints():
    for p in f.Pads(): pa[p.GetNetCode()].append(p)
bad = []; n = 0
for z in list(b.Zones()):
    if not z.IsTeardropArea(): continue
    n += 1; l = z.GetLayer(); o = z.Outline(); c = z.GetNetCode(); q = z.GetBoundingBox(); q.Inflate(S.FromMM(.02))
    hit = lambda x: x.IsOnLayer(l) and q.Intersects(x.GetBoundingBox()) and o.Collide(x.GetEffectiveShape(l), S.FromMM(.01))
    t = any(hit(x) for x in tr[c]); v = any(hit(x) for x in vi[c]) or any(hit(x) for x in pa[c]); k = any(hit(x) for x in tr[c])
    if not t or not v: bad.append(z); print(z.GetNetname(), b.GetLayerName(l), '%.2f %.2f' % (mm(q.GetCenter().x), mm(q.GetCenter().y)), 'track' if t else 'no track', 'via or pad' if v else 'no via or pad')
print('teardrops', n, 'lost', len(bad))
if len(sys.argv) > 2:
    for z in bad: b.Remove(z)
    S.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[2])
