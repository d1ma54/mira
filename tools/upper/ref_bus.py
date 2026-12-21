#!/usr/bin/env python3
"""ref_bus.py board.kicad_pcb [--dry] : reference buses of the scope drivers (step 6.5.1-6.5.2).
Four nets (two per half board), each: 8 lane ends under the channels (In1 / In6, y 44.6) + the buffer parts on the back side.
Every lane end gets a through via 0.45/0.3 (straight above it where one fits, otherwise after a short run on the lane
layer or over the outer layer through a microvia); the vias of one net are joined by a trunk on In4 (preferred rows:
net A y 43.80, net B y 45.10), the buffer parts are joined on the back side and fed into the trunk through one via.
Paths are found by gridroute.py with the board clearances; lanes of other nets keep a free strip to the north."""
import sys, math, time
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import numpy as np, pcbnew
from pairlib import round_path, emit
from gridroute import *
MM = pcbnew.FromMM; V2 = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
fn = sys.argv[1]; DRY = '--dry' in sys.argv
b = pcbnew.LoadBoard(fn)
# ---- 0. the +2V8 feed (U104 -> axis via of cell 1) crossed In4 from y 40.3 to 47.35 and cut both trunks: same path on In3,
#         which is empty there (x 24-39, y 38-47) and joins the +2V8 zone at y 47.05
moved = 0
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.In4_Cu and t.GetNetname() == '+2V8' and min(mm(t.GetStart().y), mm(t.GetEnd().y)) < 46:
        t.SetLayer(pcbnew.In3_Cu); moved += 1
print('+2V8 tracks In4 -> In3:', moved)
it = Items(b)
F, I1, I4, I6, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In4_Cu, pcbnew.In6_Cu, pcbnew.B_Cu
NETS = {'Net-(U403A-+)': 43.80, 'Net-(U403B-+)': 45.10, 'Net-(U503A-+)': 43.80, 'Net-(U503B-+)': 45.10}
log = lambda *a: print(*a, flush=True)
ROW_A, ROW_B = 43.80, 45.10
ISB = lambda n: 'B-+' in n
vias = {n: [] for n in NETS}

# ---- lane ends: tops of vertical In1 / In6 tracks at the upper edge of the cells
lanes = []
for a in it.tr:
    if a[5] in (I1, I6) and abs(a[0] - a[2]) < 0.01 and 44.55 < min(a[1], a[3]) < 45.35 and max(a[1], a[3]) > 45.5:
        lanes.append((a[0], min(a[1], a[3]), a[5], a[6]))
ref = sorted((l for l in lanes if l[3] in NETS), key=lambda l: (int((l[0] - 22.75) // 16), 'B-+' in l[3], l[0]))   # per cell: net A first
log('lane ends', len(lanes), 'reference', len(ref))

def reserve(W, own, lays):
    """cost maps: strips north of the lane ends of other nets stay cheap for them, expensive for us"""
    C = {l: np.ones((W.ny, W.nx)) for l in lays}; anyres = np.zeros((W.ny, W.nx), bool)
    X = W.X[None, :]; Y = W.Y[:, None]
    for x, ye, lay, net in lanes:
        if net == own or not (W.ox - 1 < x < W.x1 + 1): continue
        m = (np.abs(X - x) < 0.3) & (Y < ye + 0.01) & (Y > ye - 4.5)
        anyres |= (np.abs(X - x) < 0.66) & (Y < ye + 0.01) & (Y > ye - 2.6)
        if lay in C: C[lay][m] = 6.0
    return C, anyres

new_tracks = []; new_vias = []       # (pts, layer, net), (x, y, net, through, top, bot)
def put_track(pts, layer, net):
    if len(pts) < 2: return
    new_tracks.append((pts, layer, net)); it.add_track(pts, layer, net)
def put_via(x, y, net, through, top, bot):
    new_vias.append((x, y, net, through, top, bot)); it.add_via(x, y, net, through, top, bot)

def biggest(free):
    """largest connected region of free cells (4-neighbour)"""
    lab = np.zeros(free.shape, np.int32); best = (0, 0); n = 0; ny, nx = free.shape
    for sy, sx in zip(*np.nonzero(free)):
        if lab[sy, sx]: continue
        n += 1; lab[sy, sx] = n; st = [(sy, sx)]; k = 0
        while st:
            y, x = st.pop(); k += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < ny and 0 <= xx < nx and free[yy, xx] and not lab[yy, xx]: lab[yy, xx] = n; st.append((yy, xx))
        if k > best[0]: best = (k, n)
    return lab == best[1]

def tap(x, ye, lay, net, outer, d0=6, span=(5.0, 5.5, 0.3), single=False, join=False, south=0.0, skip=None):
    """lane end -> through via (or, with join, onto copper of the same net laid earlier). Returns (via or None, cost, runs)"""
    ybot = max(ye + span[2], 45.45)
    W = Win(max(20.6, x - span[0]), max(28.9, ye - span[1]), min(152.9, x + span[0]), ybot, x, ye)
    lays = [lay] if single else [lay, outer]
    T, Vm, Mi = masks(it, W, net, lays + [I4], micro=[] if single else [(outer, lay)])
    for l in lays: T[l][W.Y > ye + span[2] + 0.01, :] = True
    # access to the own trunk on In4: net B needs a clear column down to its row, net A must stay out of those columns
    free4 = ~T[I4]; isb = ISB(net); jrow = int(round((ROW_B - W.oy) / W.s))
    colfree = np.zeros((W.ny, W.nx), bool)
    if isb and 0 <= jrow < W.ny:
        run = free4[jrow, :].copy(); colfree[jrow, :] = run
        for j in range(jrow - 1, -1, -1): run = run & free4[j, :]; colfree[j, :] = run
        run = free4[jrow, :].copy()
        for j in range(jrow + 1, W.ny): run = run & free4[j, :]; colfree[j, :] = run
    chan = np.zeros((W.ny, W.nx), bool)
    if not isb:
        for n in NETS:
            if ISB(n) and n[5:8] == net[5:8]:
                for v in vias[n]: chan |= (np.abs(W.X[None, :] - v[0]) < 0.75) & (W.Y[:, None] > v[1] - 0.7)
    C, anyres = reserve(W, net, lays)
    open4 = biggest(~T[I4])
    own = [np.zeros((W.ny, W.nx), bool) for _ in lays]
    if join:
        for pts, l, n in new_tracks:
            if n == net and l in lays:
                for p, q in zip(pts, pts[1:]): W.seg(own[lays.index(l)], p[0], p[1], q[0], q[1], 0.03)
        for vx, vy, n, thr, top, bot in new_vias:
            if n == net and not (skip and math.dist((vx, vy), skip) < 0.1):
                for k, l in enumerate(lays):
                    if thr or l in (top, bot): W.seg(own[k], vx, vy, vx, vy, 0.03)
    ix, iy = W.ij(x, ye)
    def goal(li, jx, jy, g):
        if own[li][jy, jx]: return 0.0
        if Vm[jy, jx] or not open4[jy, jx]: return None
        if (isb and not colfree[jy, jx]) or chan[jy, jx]: return None
        if anyres[jy, jx]: return None                 # a through via there would close the lane of another net
        return (south * max(0.0, 44.4 - W.Y[jy]) if south else 0.0)
    r = astar(W, [T[l] for l in lays], (0, ix, iy), goal, layers=len(lays), micro=None if single else Mi[(outer, lay)],
              mult=[C[l] for l in lays], d0=d0)
    if not r: return None
    runs = split_layers(r[1]); pts_all = []; lli, lx, ly = r[1][-1]; joined = bool(own[lli][ly, lx])
    for k, (li, nodes) in enumerate(runs):
        pts = vertices(W, nodes)
        if joined and k == len(runs) - 1 and len(pts) > 1:
            e = pts[-1]; cv = [v for v in new_vias if v[2] == net and math.dist(v[:2], e) < 0.06]
            if cv: pts = pts + [cv[0][:2]]             # last step inside the via pad
            else:
                segs = [(p[0], p[1], q[0], q[1]) for ps, l, n in new_tracks if n == net and l == lays[li] for p, q in zip(ps, ps[1:])]
                def dseg(s): 
                    L = (s[2] - s[0]) ** 2 + (s[3] - s[1]) ** 2; u = 0 if L < 1e-12 else max(0, min(1, ((e[0] - s[0]) * (s[2] - s[0]) + (e[1] - s[1]) * (s[3] - s[1])) / L))
                    return math.hypot(e[0] - s[0] - u * (s[2] - s[0]), e[1] - s[1] - u * (s[3] - s[1]))
                pts = snap_end(pts, min(segs, key=dseg))
        put_track(pts, lays[li], net); pts_all.append((lays[li], pts))
        if k: put_via(pts[0][0], pts[0][1], net, False, min(lay, outer), max(lay, outer))
    if joined: return None, r[0], pts_all
    vx, vy = W.xy(lx, ly); put_via(vx, vy, net, True, F, B)
    return (vx, vy), r[0], pts_all

# ---- 1. taps
failed = []
t0 = time.time()
retry = []
ISB = lambda n: 'B-+' in n
def do_tap(x, ye, lay, net, **kw):
    r = tap(x, ye, lay, net, F if lay == I1 else B, south=1.0 if ISB(net) else 0.0, **kw)
    if not r: return False
    if r[0]: vias[net].append(r[0])
    log('tap %.2f %-6s %s %s cost %.1f %s' % (x, b.GetLayerName(lay), net[5:10], 'via (%.2f, %.2f)' % r[0] if r[0] else 'joins own copper', r[1],
        '' if len(r[2]) == 1 else 'over ' + b.GetLayerName(r[2][1][0])))
    return True
for x, ye, lay, net in ref:
    if not do_tap(x, ye, lay, net): retry.append((x, ye, lay, net))
for x, ye, lay, net in retry:
    if not do_tap(x, ye, lay, net, span=(10.0, 8.0, 0.6), join=True):
        failed.append((x, ye, lay, net)); log('TAP FAIL %.2f %s %s' % (x, b.GetLayerName(lay), net))
log('taps done %.0f s, failed %d' % (time.time() - t0, len(failed)))

# ---- 2. buffer parts on the back side: join the pads of each net, one through via
src = {}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNetname() in NETS and f.GetReference()[0] in 'RC': src.setdefault(p.GetNetname(), []).append((mm(p.GetPosition().x), mm(p.GetPosition().y), f.GetReference()))
for net, pads in src.items():
    pads.sort(key=lambda p: p[1]); done = [pads[0]]
    for p in pads[1:]:
        q = min(done, key=lambda d: math.dist(d[:2], p[:2]))
        W = Win(min(p[0], q[0]) - 2.5, min(p[1], q[1]) - 2.5, max(p[0], q[0]) + 2.5, max(p[1], q[1]) + 2.5, p[0], p[1])
        T, _, _ = masks(it, W, net, [B], via=False); H = hmap_to(W, [q[:2]]); gx, gy = W.ij(q[0], q[1])
        r = astar(W, [T[B]], (0,) + W.ij(p[0], p[1]), lambda li, jx, jy, g: 0.0 if abs(jx - gx) <= 1 and abs(jy - gy) <= 1 else None, hmap=H)
        if not r: failed.append(('src', p[2], q[2], net)); log('SRC FAIL', p[2], q[2]); continue
        pts = vertices(W, r[1]) + [q[:2]]; put_track(pts, B, net)      # last step inside the pad; done.append(p)
        log('src %s - %s %s len %.1f' % (p[2], q[2], net[5:10], r[0]))
    p = max(pads, key=lambda p: p[1])
    r = tap(p[0], p[1], B, net, I6, d0=None, span=(5.0, 4.0, 8.0), single=True, south=0.6 if ISB(net) else 0.0)
    if not r or not r[0]: failed.append(('srcvia', net)); log('SRC VIA FAIL', net); continue
    log('src via %s (%.2f, %.2f)' % (net[5:10], r[0][0], r[0][1]))
    if not ISB(net): vias[net].append(r[0]); continue
    # net B: its trunk is south of the net A row, so the feed goes on In1 / front layer to a via of net B in the south band
    r2 = tap(r[0][0], r[0][1], I1, net, F, d0=None, span=(9.0, 2.0, 7.0), join=True, south=4.0, skip=r[0])
    if not r2: failed.append(('srcfeed', net)); log('SRC FEED FAIL', net); vias[net].append(r[0]); continue
    if r2[0]: vias[net].append(r2[0])
    log('src feed %s %s cost %.1f' % (net[5:10], 'via (%.2f, %.2f)' % r2[0] if r2[0] else 'joins own copper', r2[1]))

# ---- 3. trunks on In4: first the row from the westmost via to the eastmost one, then every other via onto it
def link(net, row, s, others, tree, off, x0, x1):
    W = Win(x0, min([s[1], 39.5] + [v[1] for v in others]) - 2, x1, 46.6, s[0], s[1])
    T, _, _ = masks(it, W, net, [I4], via=False)
    X = W.X[None, :]; Y = W.Y[:, None]; half = net[5:8]
    # discipline: net A reaches its vias from the north, net B from the south, so the two combs never lock each other
    bv = [v for n in NETS if ISB(n) and n[5:8] == half for v in vias[n]]
    if ISB(net):
        ok = (Y >= 44.80) & (X > -1)
        for v in bv: ok = ok | ((np.abs(X - v[0]) < 1.0) & (Y >= v[1] - 0.05))
        T[I4] |= ~ok
    else:
        T[I4] |= (Y > 44.75) & (X > -1)
        for v in bv: T[I4] |= (np.abs(X - v[0]) < 0.4) & (Y > v[1] - 0.4)
    tgt = np.zeros((W.ny, W.nx), bool); pts = [v for v in others if W.ox < v[0] < W.x1]
    for v in pts: W.seg(tgt, v[0], v[1], v[0], v[1], 0.03)
    for a in tree:
        if max(a[0], a[2]) > W.ox and min(a[0], a[2]) < W.x1:
            W.seg(tgt, a[0], a[1], a[2], a[3], 0.03); n = max(1, int(math.dist(a[:2], a[2:]) / 0.5))
            pts += [(a[0] + (a[2] - a[0]) * k / n, a[1] + (a[3] - a[1]) * k / n) for k in range(n + 1)]
    H = hmap_to(W, pts[-150:])
    C = np.full((W.ny, W.nx), off); C[np.abs(W.Y - row) < 0.026, :] = 1.0
    r = astar(W, [T[I4]], (0,) + W.ij(s[0], s[1]), lambda li, jx, jy, g: 0.0 if tgt[jy, jx] else None, hmap=H, mult=[C], bend=0.5, limit=6000000)
    if not r:
        failed.append(('trunk', net, s)); log('TRUNK FAIL %s (%.2f, %.2f)' % (net[5:10], s[0], s[1])); return
    p = vertices(W, r[1]); e = p[-1]
    def dseg(a):
        L = (a[2] - a[0]) ** 2 + (a[3] - a[1]) ** 2; u = 0 if L < 1e-12 else max(0, min(1, ((e[0] - a[0]) * (a[2] - a[0]) + (e[1] - a[1]) * (a[3] - a[1])) / L))
        return math.hypot(e[0] - a[0] - u * (a[2] - a[0]), e[1] - a[1] - u * (a[3] - a[1]))
    nv = min(others, key=lambda v: math.dist(v, e))
    if not tree or math.dist(e, nv) < 0.08: p = p + [nv]          # last step inside the via pad
    else: p = snap_end(p, min(tree, key=dseg))
    put_track(p, I4, net); tree += [(a[0], a[1], c[0], c[1]) for a, c in zip(p, p[1:])]
    log('trunk %s (%.2f, %.2f) len %.1f bends %d' % (net[5:10], s[0], s[1], r[0], len(p) - 2))

for net, row in NETS.items():
    vs = sorted(vias[net]); tree = []
    if len(vs) < 2: continue
    link(net, row, vs[-1], [vs[0]], tree, 2.5, vs[0][0] - 3, vs[-1][0] + 3)
    for i in range(1, len(vs) - 1):
        link(net, row, vs[i], [vs[0], vs[-1]], tree, 1.3, vs[i][0] - 8, vs[i][0] + 8)
log('FAILED:', failed)
log('new tracks %d (%.1f mm), vias %d through + %d micro' % (len(new_tracks), sum(math.dist(a, c) for p, _, _ in new_tracks for a, c in zip(p, p[1:])),
    sum(1 for v in new_vias if v[3]), sum(1 for v in new_vias if not v[3])))
if DRY: sys.exit()
for pts, layer, net in new_tracks:
    emit(b, round_path([(p[0], p[1], 0.15) for p in pts]), layer, b.FindNet(net), 0.1)
for x, y, net, thr, top, bot in new_vias:
    v = pcbnew.PCB_VIA(b); v.SetPosition(V2(x, y)); v.SetNet(b.FindNet(net))
    if thr: v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(F, B); v.SetWidth(F, MM(0.45)); v.SetDrill(MM(0.3))
    else: v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(top, bot); v.SetWidth(top, MM(0.25)); v.SetDrill(MM(0.1))
    b.Add(v)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn)
