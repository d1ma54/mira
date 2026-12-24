#!/usr/bin/env python3
"""round_corners.py board [shrink.json] [--list] [--nets=A,B] : replace sharp bends of tracks in the upper zone (y < YMAX) with tangent arcs.
A bend = a point where exactly two straight tracks of one net, layer and width meet at an angle, with no pad, via or third
track there. Radius: R (0.5 mm) or as much as the two legs allow (half of a leg that has a bend at its other end too).
shrink.json {"x,y,layer": factor} comes from the DRC pass (round_loop.sh): a bend whose arc broke a clearance gets a smaller
radius (factor 0 = left sharp). Writes <board>.bends.json with the bends made."""
import sys, math, json, collections, pcbnew
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import pairlib as pl
mm = pcbnew.ToMM; MM = pcbnew.FromMM
fn = sys.argv[1]; args = [a for a in sys.argv[2:] if not a.startswith('--')]; LIST = '--list' in sys.argv
NETS = next((set(a[7:].split(',')) for a in sys.argv if a.startswith('--nets=')), None)                # only these nets, by the last part of the name
SH = json.load(open(args[0])) if args else {}
YMAX = 44.72; R = 0.5
PAIRS = tuple('/%s_%s' % (n, h) for n in ('TRIG', 'LINK_CLK', 'RX0', 'RX1', *('TX%d' % i for i in range(8))) for h in 'PN')      # slot pairs on In4: rounded over the channels too
b = pcbnew.LoadBoard(fn)
K = lambda p: (p.x // 500, p.y // 500)          # 0.5 um buckets
node = collections.defaultdict(list); solid = set()
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        for l in b.GetEnabledLayers().CuStack():
            if t.IsOnLayer(l): solid.add((l, K(t.GetPosition())))
    else:
        for e in (0, 1): node[(t.GetLayer(), t.GetNetCode(), K(t.GetStart() if e == 0 else t.GetEnd()))].append((t, e))
pads = collections.defaultdict(list)
for f in b.GetFootprints():
    for p in f.Pads(): pads[p.GetNetCode()].append(p)
def at_pad(layer, netc, pt): return any(p.IsOnLayer(layer) and p.HitTest(pt) for p in pads[netc])
P = lambda v: (mm(v.x), mm(v.y))
bends = {}                                        # track id -> {end: tangent length wanted}
info = []
for (layer, netc, k), lst in node.items():
    if len(lst) != 2 or (layer, k) in solid or NETS and lst[0][0].GetNetname().split('/')[-1] not in NETS: continue
    (t1, e1), (t2, e2) = lst
    if t1.Type() != pcbnew.PCB_TRACE_T or t2.Type() != pcbnew.PCB_TRACE_T or t1.GetWidth() != t2.GetWidth(): continue
    c = t1.GetStart() if e1 == 0 else t1.GetEnd()
    deep = layer == pcbnew.In4_Cu and t1.GetNetname().endswith(PAIRS)
    if mm(c.y) > YMAX and not deep or at_pad(layer, netc, c): continue
    a = P(t1.GetEnd() if e1 == 0 else t1.GetStart()); d = P(t2.GetEnd() if e2 == 0 else t2.GetStart()); cc = P(c)
    if max(a[1], d[1]) > YMAX and not deep: continue
    L1, L2 = math.dist(a, cc), math.dist(cc, d)
    if L1 < 1e-4 or L2 < 1e-4: continue
    v1 = ((cc[0] - a[0]) / L1, (cc[1] - a[1]) / L1); v2 = ((d[0] - cc[0]) / L2, (d[1] - cc[1]) / L2)
    th = math.acos(max(-1, min(1, v1[0] * v2[0] + v1[1] * v2[1])))
    if th < math.radians(5) or th > math.radians(150): continue
    info.append(dict(layer=layer, net=netc, c=cc, a=a, d=d, th=th, t1=t1, e1=e1, t2=t2, e2=e2, L1=L1, L2=L2))
if LIST:
    cnt = collections.Counter((b.GetLayerName(i['layer']), round(math.degrees(i['th']))) for i in info)
    print(len(info), 'bends'); [print(' ', k, v) for k, v in sorted(cnt.items())]; sys.exit()
# a branch, via or pad of the same net resting on the part of the legs that the arc would cut off: leave that bend sharp
touch = collections.defaultdict(list)
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T:
        for l in b.GetEnabledLayers().CuStack():
            if t.IsOnLayer(l): touch[(l, t.GetNetCode())].append((P(t.GetPosition()), mm(t.GetWidth(l)) / 2, t.m_Uuid.AsString()))
    else:
        for e in (t.GetStart(), t.GetEnd()): touch[(t.GetLayer(), t.GetNetCode())].append((P(e), 0.0, t.m_Uuid.AsString()))
def rests(i):
    T = R * math.tan(i['th'] / 2) + .02; me = (i['t1'].m_Uuid.AsString(), i['t2'].m_Uuid.AsString()); w = mm(i['t1'].GetWidth()) / 2; c = i['c']
    for q, r, u in touch[(i['layer'], i['net'])]:
        if u in me or math.dist(q, c) > T + r + w: continue
        for o, L in ((i['a'], i['L1']), (i['d'], i['L2'])):
            v = ((o[0] - c[0]) / L, (o[1] - c[1]) / L); s = (q[0] - c[0]) * v[0] + (q[1] - c[1]) * v[1]; off = abs((q[0] - c[0]) * v[1] - (q[1] - c[1]) * v[0])
            if -r - .02 <= s <= min(T, L) + r and off < w + r + .02: return True
    for p in pads[i['net']]:
        if p.IsOnLayer(i['layer']) and p.HitTest(pl.V(*c), MM(T * .7)): return True
    return False
n0 = len(info); info = [i for i in info if not rests(i)]; print('bends with a branch, via or pad on them, left as they are:', n0 - len(info))
# tangent lengths: wanted, then fitted to the legs (a leg shared by two bends is split in proportion)
for i in info:
    key = '%.3f,%.3f,%s' % (i['c'][0], i['c'][1], b.GetLayerName(i['layer'])); i['key'] = key
    i['T'] = R * SH.get(key, 1.0) * math.tan(i['th'] / 2)
use = collections.defaultdict(float)
for i in info:
    use[i['t1'].m_Uuid.AsString()] += i['T']; use[i['t2'].m_Uuid.AsString()] += i['T']
for i in info:
    k = 1.0
    for t, L in ((i['t1'], i['L1']), (i['t2'], i['L2'])):
        u = use[t.m_Uuid.AsString()]
        if u > L - .02: k = min(k, max(L - .02, 0) / u)       # a short straight piece stays between two arcs
    i['T'] *= k
# apply: trim the two legs, add the arc
trim = collections.defaultdict(dict)
made = []
for i in info:
    T = i['T']; r = T / math.tan(i['th'] / 2)
    if r < 0.05: continue
    c = i['c']; a = i['a']; d = i['d']
    v1 = ((c[0] - a[0]) / i['L1'], (c[1] - a[1]) / i['L1']); v2 = ((d[0] - c[0]) / i['L2'], (d[1] - c[1]) / i['L2'])
    s = (c[0] - v1[0] * T, c[1] - v1[1] * T); e = (c[0] + v2[0] * T, c[1] + v2[1] * T)
    bx, by = v2[0] - v1[0], v2[1] - v1[1]; bl = math.hypot(bx, by); bx, by = bx / bl, by / bl
    dd = r / math.cos(i['th'] / 2); m = (c[0] + bx * dd - bx * r, c[1] + by * dd - by * r)
    trim[i['t1'].m_Uuid.AsString()][i['e1']] = s; trim[i['t2'].m_Uuid.AsString()][i['e2']] = e
    arc = pcbnew.PCB_ARC(b); arc.SetStart(pl.V(*s)); arc.SetMid(pl.V(*m)); arc.SetEnd(pl.V(*e)); arc.SetLayer(i['layer']); arc.SetWidth(i['t1'].GetWidth()); arc.SetNet(i['t1'].GetNet()); b.Add(arc)
    made.append(dict(k=i['key'], x=c[0], y=c[1], r=round(r, 3), layer=b.GetLayerName(i['layer'])))
gone = []
for t in list(b.GetTracks()):
    tr = trim.get(t.m_Uuid.AsString())
    if not tr: continue
    if 0 in tr: t.SetStart(pl.V(*tr[0]))
    if 1 in tr: t.SetEnd(pl.V(*tr[1]))
    if t.GetLength() < 2000: gone.append(t)       # the leg is fully taken by its two arcs
for t in gone: b.Remove(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
json.dump(made, open(fn + '.bends.json', 'w'))
print('bends rounded', len(made), 'left sharp', len(info) - len(made), 'legs removed', len(gone))
