#!/usr/bin/env python3
"""even_3012.py IN OUT [report.json] : every supply line one even width = 80 % of its smallest pad (30.12.2026, rule of the project manager, 29.12).
A line = the copper of one net on one layer between its pads and vias. Lines that are already as wide stay. A line that cannot take the full width gets the
widest even width that fits (steps of 0.02) and is listed with what stands in the way. Feedback nets of the regulators (FB) stay thin on purpose."""
import sys, os, re, json, collections as C, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); mm_ = lambda v: v / 1e6; OUT = (0, b.GetLayerID('B.Cu')); vec = pcbnew.VECTOR2I
N = C.defaultdict(set)
for f in b.GetFootprints():
    for p in f.Pads(): N[p.GetNetname()].add(f.GetReference())
def supply(n):
    s = short(n)
    if not n or s == 'GND' or s.endswith('-FB)'): return False
    return bool(re.match(r'[+-]\d', s)) or 'AVCC' in s or any(re.match(r'(U|L|FB)1\d\d$|FB\d', r) for r in N[n])
S = {n for n in N if supply(n)}; items = C.defaultdict(list); holes = []
for t in list(b.GetTracks()) + list(b.GetPads()):
    for l in b.GetEnabledLayers().CuStack():
        if t.IsOnLayer(l) and not (isinstance(t, pcbnew.PAD) and not t.GetNumber() and False): items[l].append((t.GetBoundingBox(), t.GetEffectiveShape(l), t.GetNetname(), t))
    d = t.GetDrillValue() if t.Type() == VT else t.GetDrillSizeX() if isinstance(t, pcbnew.PAD) else 0
    if d and not (t.Type() == VT and t.GetViaType() == pcbnew.VIATYPE_MICROVIA): holes.append((t.GetPosition(), d / 2, t.GetNetname()))
bga = lambda q: 78.78 <= q[0] <= 94.87 and 29.755 <= q[1] <= 45.395
def why(t, w, l, net):
    """what stands closer than the rule to the track t when it is w wide"""
    old = t.GetWidth(); t.SetWidth(round(w * 1e6)); sh = t.GetEffectiveShape(l); bb = t.GetBoundingBox(); bb.Inflate(210000); far = t.GetBoundingBox(); far.Inflate(600000); r = set()
    c = 100000 if bga(P(t.GetStart())) and bga(P(t.GetEnd())) else 200000
    for box_, s, n, o in items[l]:
        if n != net and bb.Intersects(box_) and sh.Collide(s, c - 1000): r.add((short(n) or 'pad', o.GetParentFootprint().GetReference() + '.' + o.GetNumber() if isinstance(o, pcbnew.PAD) else 'via' if o.Type() == VT else 'track'))
    for q, rad, n in holes:
        if n != net and far.Contains(q) and sh.Collide(q, int(rad + 199000)): r.add((short(n) or 'hole', 'hole'))
    t.SetWidth(old); return r
T = C.defaultdict(list); PD = C.defaultdict(list); rep = []; done_ = 0
for t in b.GetTracks():
    if t.Type() != VT and t.GetNetname() in S: T[t.GetNetname(), t.GetLayer()].append(t)
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNumber() and p.GetNetname() in S:
            for l in OUT:
                if p.IsOnLayer(l): PD[p.GetNetname(), l].append((p, f.GetReference() + '.' + p.GetNumber(), mm_(min(p.GetSizeX(), p.GetSizeY()))))
VIA = C.defaultdict(list)
for v in b.GetTracks():
    if v.Type() == VT and v.GetNetname() in S: VIA[v.GetNetname()].append(v)
for (net, l), ts in sorted(T.items()):
    par = list(range(len(ts)))
    def g(i):
        while par[i] != i: i = par[i]
        return i
    ends = C.defaultdict(list); pads = C.defaultdict(set)
    for i, t in enumerate(ts):
        for q in (t.GetStart(), t.GetEnd()): ends[round(q.x / 2e4), round(q.y / 2e4)].append(i)
    for v in ends.values():
        for i in v[1:]: par[g(i)] = g(v[0])
    pt = lambda t, j: vec(int(t.GetStart().x + (t.GetEnd().x - t.GetStart().x) * j / 20), int(t.GetStart().y + (t.GetEnd().y - t.GetStart().y) * j / 20))
    for p, name, s in PD.get((net, l), []):
        h = [i for i, t in enumerate(ts) if p.GetBoundingBox().Intersects(t.GetBoundingBox()) and any(p.HitTest(pt(t, j)) for j in range(21))]
        for i in h[1:]: par[g(i)] = g(h[0])
        for i in h: pads[i].add((round(s, 3), name))
    if l not in OUT:   # inner layer: the ring of the via is the pad
        for v in VIA[net]:
            if not v.IsOnLayer(l): continue
            h = [i for i, t in enumerate(ts) if v.HitTest(t.GetStart()) or v.HitTest(t.GetEnd())]
            for i in h[1:]: par[g(i)] = g(h[0])
            for i in h: pads[i].add((round(mm_(v.GetWidth(l)), 3), 'via %.2f,%.2f' % P(v.GetPosition())))
    G = C.defaultdict(list)
    for i in range(len(ts)): G[g(i)].append(i)
    for I in G.values():
        q = sorted(set().union(*[pads[i] for i in I]))
        if not q: continue
        need = int(q[0][0] * .8 * 50 + 1e-6) / 50; need = .4 if .4 <= need <= .44 else need
        thin = [i for i in I if mm_(ts[i].GetWidth()) < need - .004]
        if not thin: continue
        w = need; low = min(mm_(ts[i].GetWidth()) for i in thin); block = set()
        while w > low + .004:
            r = set().union(*[why(ts[i], w, l, net) for i in thin])
            if w == need: block = r
            if not r: break
            w = round(w - .02, 3)
        old = C.Counter()
        for i in thin: old[round(mm_(ts[i].GetWidth()), 3)] += round(mm_(ts[i].GetLength()), 2)
        if w > low + .004:
            for i in thin:
                if mm_(ts[i].GetWidth()) < w: mark(net, P(ts[i].GetStart()), P(ts[i].GetEnd())); ts[i].SetWidth(round(w * 1e6))
        else: w = low
        xy = [P(ts[i].GetStart()) for i in thin] + [P(ts[i].GetEnd()) for i in thin]
        rep.append(dict(net=short(net), layer=L(l), need=need, got=w, old={str(k): round(v, 1) for k, v in old.items()}, pads=[n for _, n in q][:8], block=sorted(map(list, block)), box=[round(f(c[k] for c in xy), 2) for f in (min, max) for k in (0, 1)]))
json.dump(rep, open(sys.argv[3] if len(sys.argv) > 3 else sys.argv[2] + '.rep.json', 'w'), ensure_ascii=False, indent=0)
print('lines too thin', len(rep), ' now full', sum(r['got'] >= r['need'] - .004 for r in rep), ' partly', sum(r['need'] - .004 > r['got'] > min(map(float, r['old'])) + .004 for r in rep), ' not at all', sum(r['got'] <= min(map(float, r['old'])) + .004 for r in rep))
done(sys.argv[2])
