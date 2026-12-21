#!/usr/bin/env python3
"""lvds_tune3.py board SA|SB : length matching inside the LVDS pairs with smooth waves (AFE 0.16.14).
The shorter line of a pair gets bumps made of three tangent arcs (pairlib.hump), side by side, on its straight pieces outside
the FPGA package; the side and the radius are the largest that keep 0.2 mm (+0.02) to foreign copper and the pair gap to the
partner. All bumps of a group share one angle phi, chosen so that the skew becomes zero; a skew up to 0.03 mm is left alone. The clock pair is matched together with
its pieces behind the coupling capacitors (capacitor pad 2 -> ADC pin)."""
import sys, re, math, collections, pcbnew
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import pairlib as pl
sys.path.insert(0, '/home/dima54/Projects/mira-sandbox/work/restart/s3'); import geo
mm = pcbnew.ToMM; MM = pcbnew.FromMM
fn, SIDE = sys.argv[1], sys.argv[2]
ADC = {'SA': 'U401', 'SB': 'U501'}[SIDE]
TOL = 0.03                                # skew left alone, mm (0.2 ps)
b = pcbnew.LoadBoard(fn); G = geo.Board(b)
rx = re.compile(r'/(%s)_(D[PN]\d|DCO_[PN]|FCO_[PN]|CLK_[PN])$' % SIDE)
def lengths():
    L = collections.defaultdict(float); N = {}
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T: continue
        m = rx.search(t.GetNetname())
        if m: L[m.group(2)] += mm(t.GetLength()); N[m.group(2)] = t.GetNet()
        elif t.GetNetname() == 'Net-(%s-CLK+)' % ADC: L['CLK_P'] += mm(t.GetLength())
        elif t.GetNetname() == 'Net-(%s-CLK-)' % ADC: L['CLK_N'] += mm(t.GetLength())
    return L, N
def partner(k):
    if k.startswith('DP'): return 'DN' + k[2:]
    if k.startswith('DN'): return 'DP' + k[2:]
    return k[:-1] + ('N' if k[-1] == 'P' else 'P')
def inpkg(x, y): return 79.9 < x < 93.8 and 30.8 < y < 44.8
def wave(a, u, v, r, phi, nb, s0):
    items = []; p = (a[0] + u[0] * s0, a[1] + u[1] * s0)
    for _ in range(nb):
        it, p = pl.hump(p, u, v, r, phi); items += it
    return items, p
def free(items, netname, pname, layer, hw):
    for it in items:
        for x, y in pl.arc_points(it[1], it[2], it[3], 0.02)[1:-1]:
            if inpkg(x, y): return False
            for lay, desc in G.block(x, y, netname, hw + 0.22, [layer]):
                if desc.endswith(pname) and not G.block(x, y, netname, hw + 0.115, [layer]): continue
                return False
    return True
L, N = lengths(); done = set()
for k in sorted(N):
    p = partner(k)
    if k in done or p not in N: continue
    done |= {k, p}
    d = L[k] - L[p]
    if abs(d) <= TOL: continue
    short = p if d > 0 else k; need = abs(d); added = 0.0; used = []
    net = N[short]; name = net.GetNetname(); pname = N[partner(short)].GetNetname()
    PMAX = math.radians(105)                  # largest bump angle (a little past a half circle)
    ext = lambda r, nb, phi: nb * 4 * r * (phi - math.sin(phi))
    def options():
        out = []
        for t in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetCode() == net.GetNetCode()]:
            a = (mm(t.GetStart().x), mm(t.GetStart().y)); e = (mm(t.GetEnd().x), mm(t.GetEnd().y)); sl = math.dist(a, e)
            if sl < 0.5 or inpkg(*a) or inpkg(*e): continue
            u = ((e[0] - a[0]) / sl, (e[1] - a[1]) / sl); hw = mm(t.GetWidth()) / 2; best = None
            for r in (0.3, 0.25, 0.2, 0.15):
                nb = int((sl - 0.06) / (4 * r))  # bumps at 90 deg are the widest (4 r each)
                if nb < 1: continue
                for sg in (1, -1):
                    v = (-u[1] * sg, u[0] * sg); s0 = (sl - nb * 4 * r * math.sin(PMAX)) / 2
                    items, _ = wave(a, u, v, r, PMAX, nb, s0)
                    if free(items, name, pname, t.GetLayer(), hw):
                        if not best or ext(r, nb, PMAX) > best[0]: best = (ext(r, nb, PMAX), r, nb, v)
                        break
            if best: out.append((best[0], t, a, e, u, hw, best[1], best[2], best[3]))
        return out
    while need - added > TOL:
        rest = need - added; opts = options()
        if not opts: break
        # one piece that can take all the rest with the gentlest bumps (In1 before F); otherwise the largest piece, filled
        full = [o for o in opts if o[0] >= rest]
        if full: cap, t, a, e, u, hw, r, nb, v = max(full, key=lambda o: (o[1].GetLayer() != pcbnew.F_Cu, o[0]))
        else: cap, t, a, e, u, hw, r, nb, v = max(opts, key=lambda o: o[0])
        phi = PMAX
        if cap >= rest:
            lo, hi = 0.0, PMAX
            for _ in range(60):
                phi = (lo + hi) / 2
                if ext(r, nb, phi) < rest: lo = phi
                else: hi = phi
        sl = math.dist(a, e); s0 = (sl - nb * 4 * r * math.sin(phi)) / 2
        items, end = wave(a, u, v, r, phi, nb, s0)
        if not free(items, name, pname, t.GetLayer(), hw): print('  blocked', short); break
        start = items[0][1]; Ly = t.GetLayer(); w = mm(t.GetWidth()); b.Remove(t); G.items = [q for q in G.items]  # the removed track stays in G: same net, never blocks
        full = ([('L', a, start)] if math.dist(a, start) > 1e-6 else []) + items + ([('L', end, e)] if math.dist(end, e) > 1e-6 else [])
        for q in pl.emit(b, full, Ly, net, w): G.add_item(q)
        added += ext(r, nb, phi); used.append((nb, r, round(math.degrees(phi))))
    print('%-6s need %.2f added %.2f  bumps (n, r, phi) %s' % (short, need, added, used))
L, N = lengths()
print('skew after:', {k: round(L[k] - L[partner(k)], 3) for k in sorted(N) if k.endswith('P') or k.startswith('DP')})
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
