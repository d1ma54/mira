#!/usr/bin/env python3
"""lvds_half.py board left|right [ref_board] : LVDS pairs of a scope ADC -> FPGA and the ADC clock pair (AFE 0.16.14 left, 0.16.16 right).
Pairs 0.09 / 0.12 mm (centre spacing 0.21) on In1 and on F, bends are tangent arcs (concentric inside a pair).
The right half is the mirror image of the left one about x 86.8275 (the middle between the stub ends): all geometry below is
written in left-half coordinates and mirrored when it is put on the board. Only the right clock pair is different (it leaves the
FPGA to the north and runs along the top edge to C580 / C581).
ref_board (left only) = board of 0.16.11 with just the fan-out stubs: everything else on these nets is removed first.

 left  D0, D1, D2   / right D7, D6, D5   : F stub -> microvias right behind the FPGA -> pair on In1
 left  D3, FCO, DCO / right D4, DCO, FCO : F stub -> pair on F across the In1 diagonals -> microvias (two columns) -> pair on In1
 left  D4..D7, CLK  / right D3..D0       : In1 stub -> pair on In1
"""
import sys, math, re, pcbnew
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import pairlib as pl
mm = pcbnew.ToMM; MM = pcbnew.FromMM
fn, SIDE = sys.argv[1], sys.argv[2]; ref = sys.argv[3] if len(sys.argv) > 3 else None
RIGHT = SIDE == 'right'; PFX = 'SB' if RIGHT else 'SA'; XMIR = 86.8275
mx = (lambda x: 2 * XMIR - x) if RIGHT else (lambda x: x)
b = pcbnew.LoadBoard(fn); F, I1 = pcbnew.F_Cu, pcbnew.In1_Cu
W = 0.09; H = 0.105; HV = 0.2        # track, half centre spacing of the pair, half spacing of the two microvias of a pair
RC = 1.0; RT = 0.3                   # bend radius of a pair centreline, of single lines
X0 = 79.33                           # west ends of the fan-out stubs
rx = re.compile(r'/%s_(D[PN]\d|DCO_[PN]|FCO_[PN]|CLK_[PN])$' % PFX)

# ---- 1. back to the stubs
key = lambda t: (t.Type(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
if ref:
    rb = pcbnew.LoadBoard(ref); keep = {key(t) for t in rb.GetTracks() if rx.search(t.GetNetname())}
    drop = [t for t in b.GetTracks() if rx.search(t.GetNetname()) and key(t) not in keep]
    for t in drop: b.Remove(t)
    print('removed', len(drop), 'kept stubs', len(keep))

def net(name):
    for n in b.GetNetsByName().values():
        if str(n.GetNetname()).split('/')[-1] == name: return n
    raise SystemExit('no net ' + name)
def pad(ref, num):
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]; return mx(mm(p.GetPosition().x)), mm(p.GetPosition().y)
def stub(name, layer):
    n = net(name)
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == layer and t.GetNetCode() == n.GetNetCode():
            for q in (t.GetStart(), t.GetEnd()):
                if abs(mx(mm(q.x)) - X0) < 0.02: return mm(q.y)
    raise SystemExit('no stub ' + name)
def line(path, layer, name, fixed=False): pl.emit(b, pl.round_path([(mx(q[0]), q[1], q[2]) for q in path], fixed), layer, net(name), W)
def micro(x, y, name):
    v = pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(F, I1); v.SetPosition(pl.V(mx(x), y)); v.SetWidth(F, MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(net(name)); b.Add(v)
def jog(x, y, yt, lead=0.06):
    """west-going single line from (x, y): short lead, 45 deg step to yt; returns vertices after the start"""
    d = abs(yt - y)
    if d < 1e-6: return []
    return [(x - lead, y, RT), (x - lead - d, yt, RT)]

XSPLIT = 70.0; XM = 69.45
if RIGHT:
    ADC = 'U501'
    pins = {'D7': ('16', '15'), 'D6': ('18', '17'), 'D5': ('20', '19'), 'D4': ('22', '21'), 'DCO': ('24', '23'), 'FCO': ('26', '25'),
            'D3': ('28', '27'), 'D2': ('30', '29'), 'D1': ('32', '31'), 'D0': ('34', '33')}
    EARLY, FAR, INNER, TOP, BOTTOM = ('D7', 'D6', 'D5'), ('D4', 'DCO', 'FCO'), ('D3', 'D2', 'D1', 'D0'), 'D7', 'D0'
else:
    ADC = 'U401'
    pins = {'D0': ('34', '33'), 'D1': ('32', '31'), 'D2': ('30', '29'), 'D3': ('28', '27'), 'FCO': ('26', '25'), 'DCO': ('24', '23'),
            'D4': ('22', '21'), 'D5': ('20', '19'), 'D6': ('18', '17'), 'D7': ('16', '15')}
    EARLY, FAR, INNER, TOP, BOTTOM = ('D0', 'D1', 'D2'), ('D3', 'FCO', 'DCO'), ('D4', 'D5', 'D6', 'D7', 'CLK'), 'D0', 'D7'
def names(k):
    if k == 'CLK': return PFX + '_CLK_P', PFX + '_CLK_N'
    return (PFX + '_DP%s' % k[1], PFX + '_DN%s' % k[1]) if k[1:].isdigit() else (PFX + '_%s_P' % k, PFX + '_%s_N' % k)
def order(k, layer):
    """the two nets of a pair, upper stub first: [(net name, stub y, pin number)]"""
    p, n = names(k); r = [(p, stub(p, layer), pins.get(k, (None, None))[0]), (n, stub(n, layer), pins.get(k, (None, None))[1])]
    return sorted(r, key=lambda q: q[1])

def to_side_pins(k, c, layer):
    """pair centreline c ends at (XSPLIT, yt), yt = middle of the two pins: step out to the pins, microvia at the pin tip"""
    A, Bp = pl.pair_paths(c, H, RC); up, dn = (A, Bp) if A[0][1] < Bp[0][1] else (Bp, A)
    for (nm, _, pin), ln in zip(order(k, layer), (up, dn)):
        xpin, ypin = pad(ADC, pin); yl = ln[-1][1]; d = abs(ypin - yl)
        assert (ypin < c[-1][1]) == (ln is up), k
        line(ln[:-1] + [(XSPLIT, yl, RT), (XSPLIT - d, ypin, RT), (XM, ypin, 0)], I1, nm); micro(XM, ypin, nm); line([(XM, ypin, 0), (xpin, ypin, 0)], F, nm)
def to_end_pins(k, c, vy, layer):
    """pair runs west below / above the pin row, each line turns into its own pin (x of the pin), microvia at vy"""
    A, Bp = pl.pair_paths(c, H, RC); up, dn = (A, Bp) if A[0][1] < Bp[0][1] else (Bp, A)
    o = order(k, layer); xs = [pad(ADC, q[2])[0] for q in o]
    for (nm, _, pin), ln, other in zip(o, (up, dn), (dn, up)):
        xpin, ypin = pad(ADC, pin); yl = ln[-1][1]
        # the line farther from the pin row must take the pin farther west, otherwise the two lines would cross
        assert (abs(yl - ypin) > abs(other[-1][1] - ypin)) == (xpin == min(xs)), k
        line(ln[:-1] + [(xpin, yl, RT), (xpin, vy, 0)], I1, nm); micro(xpin, vy, nm); line([(xpin, vy, 0), (xpin, ypin, 0)], F, nm)

# ---- 2. front pairs
XV1 = 78.75                               # microvias of the first three pairs right behind the FPGA
COL = dict(zip(FAR, (75.35, 74.85, 75.35)))  # microvia columns behind the In1 diagonals (left: between the JTAG pins)
XT = 74.2                                 # all front pairs turn down here
for k in EARLY + FAR:
    o = order(k, F); yc = (o[0][1] + o[1][1]) / 2; sg = ((o[0][0], o[0][1], -1), (o[1][0], o[1][1], 1))
    if k in COL:
        xv = COL[k]
        for nm, y0, s in sg:
            yt = yc + s * H; yv = yc + s * HV
            path = [(X0, y0, 0)] + jog(X0, y0, yt) + [(xv + 0.15 + (HV - H), yt, RT), (xv + 0.15, yv, RT), (xv, yv, 0)]
            line(path, F, nm); micro(xv, yv, nm)
    else:
        xv = XV1
        for nm, y0, s in sg:
            yv = yc + s * HV
            line([(X0, y0, 0)] + jog(X0, y0, yv) + [(xv, yv, 0)], F, nm); micro(xv, yv, nm)
    xc = xv - 0.15 - (HV - H) - 0.05      # the pair is formed here
    for nm, _, s in sg:
        line([(xv, yc + s * HV, 0), (xv - 0.15, yc + s * HV, RT), (xv - 0.15 - (HV - H), yc + s * H, RT), (xc, yc + s * H, 0)], I1, nm)
    if k == TOP:                           # to the top pins from above
        yt = 31.9; c = [(xc, yc), (XT, yc), (XT - (yt - yc), yt), (68.4, yt)]; to_end_pins(k, c, 32.3, F)
    else:
        yt = (pad(ADC, pins[k][0])[1] + pad(ADC, pins[k][1])[1]) / 2
        c = [(xc, yc), (XT, yc), (XT - (yt - yc), yt), (XSPLIT, yt)]; to_side_pins(k, c, F)

# ---- 3. inner pairs
XMG = 79.01; XTI = 78.81
tgt = {BOTTOM: 42.905, 'CLK': 43.855}
for k in INNER:
    p, n = names(k); o = [(p, stub(p, I1)), (n, stub(n, I1))]; o.sort(key=lambda q: q[1]); yc = (o[0][1] + o[1][1]) / 2
    for (nm, y0), s in zip(o, (-1, 1)):
        yt = yc + s * H; d = abs(yt - y0)
        if d > 0.2:      # a 45 deg step does not fit before the pair starts: S of two quarter arcs
            line([(X0, y0, 0), (X0 - 0.02 - d / 2, y0, RT), (X0 - 0.02 - d / 2, yt, RT), (XMG, yt, 0)], I1, nm)
        elif d > 1e-6: line([(X0, y0, 0), (X0 - 0.02, y0, RT), (X0 - 0.02 - d, yt, RT), (XMG, yt, 0)], I1, nm)
        else: line([(X0, y0, 0), (XMG, yt, 0)], I1, nm)
    if k == BOTTOM:                        # to the bottom pins from below
        yt = tgt[k]; c = [(XMG, yc), (XTI, yc), (XTI - (yt - yc), yt), (68.4, yt)]; to_end_pins(k, c, 42.6, I1)
    elif k == 'CLK':                       # left clock: P straight into C480 pad 1, N steps down to C481 pad 1
        yt = tgt[k]; c = [(XMG, yc), (XTI, yc), (XTI - (yt - yc), yt), (66.6, yt)]
        A, Bp = pl.pair_paths(c, H, RC); up, dn = (A, Bp) if A[0][1] < Bp[0][1] else (Bp, A)
        (x1, y1), (x2, y2) = pad('C480', '1'), pad('C481', '1')
        assert abs(up[-1][1] - y1) < 1e-3, (up[-1], y1)
        line(up[:-1] + [(x1, y1, 0)], I1, p); micro(x1, y1, p)
        yl = dn[-1][1]; line(dn[:-1] + [(66.6, yl, RT), (66.6 - (y2 - yl), y2, RT), (x2, y2, 0)], I1, n); micro(x2, y2, n)
    else:
        yt = (pad(ADC, pins[k][0])[1] + pad(ADC, pins[k][1])[1]) / 2
        c = [(XMG, yc), (XTI, yc), (XTI - (yt - yc), yt), (XSPLIT, yt)]; to_side_pins(k, c, I1)

# ---- 4. right clock: north stubs on F -> microvias -> pair on In1 along the top edge -> C580 pad 1 (P), C581 pad 1 (N)
if RIGHT:
    mx = lambda x: x                       # board coordinates from here on
    def end_n(name):
        n = net(name); return min(((mm(q.y), mm(q.x)) for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetNetCode() == n.GetNetCode() for q in (t.GetStart(), t.GetEnd())))
    (ypn, xp), (ynn, xn) = end_n('SB_CLK_P'), end_n('SB_CLK_N')      # P is the east stub
    (x1, y1), (x2, y2) = pad('C580', '1'), pad('C581', '1')
    yv = ypn - 0.1; xc = (xp + xn) / 2; sp = 1 if xp > xn else -1
    for nm, x in (('SB_CLK_P', xp), ('SB_CLK_N', xn)):
        line([(x, ypn, 0), (x, yv, 0)], F, nm); micro(x, yv, nm)
    # the two lines come together going north, the pair turns east; P (inner line of the turn) arrives at the level of C580 pad 1
    hv = abs(xp - xn) / 2; ya = yv - 0.1; yb = ya - (hv - H)
    for nm, x, s in (('SB_CLK_P', xp, sp), ('SB_CLK_N', xn, -sp)):
        line([(x, yv, 0), (x, ya, RT), (xc + s * H, yb, RT), (xc + s * H, yb - 0.05, 0)], I1, nm)
    yline = y1 - H if sp > 0 else y1 + H   # centreline of the east-going pair: its south line is P when P is the east stub
    c = [(xc, yb - 0.05), (xc, yline), (x1 - 1.2, yline)]
    A, Bp = pl.pair_paths(c, H, 0.6); south, north = (A, Bp) if A[-1][1] > Bp[-1][1] else (Bp, A)
    assert abs(south[-1][1] - y1) < 1e-3 and sp > 0, (south[-1], y1)
    line(south[:-1] + [(x1, y1, 0)], I1, 'SB_CLK_P'); micro(x1, y1, 'SB_CLK_P')
    yl = north[-1][1]; xj = x1 - 1.2
    line(north[:-1] + [(xj, yl, RT), (xj + abs(yl - y2), y2, RT), (x2, y2, 0)], I1, 'SB_CLK_N'); micro(x2, y2, 'SB_CLK_N')
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
