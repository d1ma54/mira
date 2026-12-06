#!/usr/bin/env python3
"""lvds_left2.py board ref_board : LVDS pairs U401 -> FPGA and the ADC clock pair, left half, redone (AFE 0.16.14).
Pairs 0.09 / 0.12 mm (centre spacing 0.21) on In1 and on F, bends are tangent arcs (concentric inside a pair).
ref_board = board of 0.16.11 (only the FPGA fan-out stubs of these nets): everything else on the SA LVDS nets is removed first.

 D0, D1, D2      : F stub -> microvias right behind the FPGA -> pair on In1
 D3, FCO, DCO    : F stub -> pair on F across the In1 diagonals -> microvias (two columns) -> pair on In1
 D4..D7, CLK     : In1 stub -> pair on In1
"""
import sys, math, re, pcbnew
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import pairlib as pl
mm = pcbnew.ToMM; MM = pcbnew.FromMM
fn, ref = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(fn); F, I1 = pcbnew.F_Cu, pcbnew.In1_Cu
W = 0.09; H = 0.105; HV = 0.2        # track, half centre spacing of the pair, half spacing of the two microvias of a pair
RC = 1.0; RT = 0.3                   # bend radius of a pair centreline, of single lines
X0 = 79.33                           # west ends of the fan-out stubs
rx = re.compile(r'/SA_(D[PN]\d|DCO_[PN]|FCO_[PN]|CLK_[PN])$')

# ---- 1. back to the stubs
key = lambda t: (t.Type(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
rb = pcbnew.LoadBoard(ref); keep = {key(t) for t in rb.GetTracks() if rx.search(t.GetNetname())}
drop = [t for t in b.GetTracks() if rx.search(t.GetNetname()) and key(t) not in keep]
for t in drop: b.Remove(t)
print('removed', len(drop), 'kept stubs', len(keep))

def net(name):
    for n in b.GetNetsByName().values():
        if str(n.GetNetname()).split('/')[-1] == name: return n
    raise SystemExit('no net ' + name)
def pad(ref, num):
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num][0]; return mm(p.GetPosition().x), mm(p.GetPosition().y)
def stub(name, layer):
    n = net(name)
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == layer and t.GetNetCode() == n.GetNetCode():
            for q in (t.GetStart(), t.GetEnd()):
                if abs(mm(q.x) - X0) < 0.02: return mm(q.y)
    raise SystemExit('no stub ' + name)
def line(path, layer, name, fixed=False): pl.emit(b, pl.round_path(path, fixed), layer, net(name), W)
def micro(x, y, name):
    v = pcbnew.PCB_VIA(b); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(F, I1); v.SetPosition(pl.V(x, y)); v.SetWidth(F, MM(0.25)); v.SetDrill(MM(0.1)); v.SetNet(net(name)); b.Add(v)
def jog(x, y, yt, lead=0.06):
    """west-going single line from (x, y): short lead, 45 deg step to yt; returns vertices after the start"""
    d = abs(yt - y)
    if d < 1e-6: return []
    return [(x - lead, y, RT), (x - lead - d, yt, RT)]

ADC = 'U401'; XSPLIT = 70.0; XM = 69.45
pins = {'D0': ('34', '33'), 'D1': ('32', '31'), 'D2': ('30', '29'), 'D3': ('28', '27'), 'FCO': ('26', '25'), 'DCO': ('24', '23'),
        'D4': ('22', '21'), 'D5': ('20', '19'), 'D6': ('18', '17'), 'D7': ('16', '15')}
def names(k):
    if k == 'CLK': return 'SA_CLK_P', 'SA_CLK_N'
    return ('SA_DP%s' % k[1], 'SA_DN%s' % k[1]) if k[1:].isdigit() else ('SA_%s_P' % k, 'SA_%s_N' % k)

def to_side_pins(k, c):
    """pair centreline c ends at (XSPLIT, yt), yt = middle of the two pins: step out to the pins, microvia at the pin tip"""
    p, n = names(k); A, Bp = pl.pair_paths(c, H, RC)
    up, dn = (A, Bp) if A[0][1] < Bp[0][1] else (Bp, A)
    (px, py), (nx, ny) = pad(ADC, pins[k][0]), pad(ADC, pins[k][1])
    for nm, ln, (xpin, ypin) in ((p, up, (px, py)), (n, dn, (nx, ny))):
        yl = ln[-1][1]; d = abs(ypin - yl)
        path = ln[:-1] + [(XSPLIT, yl, RT), (XSPLIT - d, ypin, RT), (XM, ypin, 0)]
        line(path, I1, nm); micro(XM, ypin, nm); line([(XM, ypin, 0), (xpin, ypin, 0)], F, nm)
def to_end_pins(k, c, vy):
    """pair runs west below / above the pin row, each line turns into its own pin (x of the pin), microvia at vy"""
    p, n = names(k); A, Bp = pl.pair_paths(c, H, RC); up, dn = (A, Bp) if A[0][1] < Bp[0][1] else (Bp, A)
    (px, py), (nx, ny) = pad(ADC, pins[k][0]), pad(ADC, pins[k][1])
    for nm, ln, other, (xpin, ypin) in ((p, up, dn, (px, py)), (n, dn, up, (nx, ny))):
        yl = ln[-1][1]
        # the line farther from the pin row must take the pin farther west, otherwise the two lines would cross
        assert (abs(yl - ypin) > abs(other[-1][1] - ypin)) == (xpin == min(px, nx)), k
        line(ln[:-1] + [(xpin, yl, RT), (xpin, vy, 0)], I1, nm); micro(xpin, vy, nm); line([(xpin, vy, 0), (xpin, ypin, 0)], F, nm)

# ---- 2. front pairs
XV1 = 78.75                               # microvias of D0..D2 right behind the FPGA
COL = {'D3': 75.35, 'FCO': 74.85, 'DCO': 75.35}   # microvia columns behind the In1 diagonals, between the JTAG pins
XT = 74.2                                 # all front pairs turn down here
for k in ('D0', 'D1', 'D2', 'D3', 'FCO', 'DCO'):
    p, n = names(k); yp, yn = stub(p, F), stub(n, F); yc = (yp + yn) / 2
    if k in COL:
        xv = COL[k]
        for nm, y0, s in ((p, yp, -1), (n, yn, 1)):
            yt = yc + s * H; yv = yc + s * HV
            path = [(X0, y0, 0)] + jog(X0, y0, yt) + [(xv + 0.15 + (HV - H), yt, RT), (xv + 0.15, yv, RT), (xv, yv, 0)]
            line(path, F, nm); micro(xv, yv, nm)
    else:
        xv = XV1
        for nm, y0, s in ((p, yp, -1), (n, yn, 1)):
            yv = yc + s * HV
            line([(X0, y0, 0)] + jog(X0, y0, yv) + [(xv, yv, 0)], F, nm); micro(xv, yv, nm)
    xc = xv - 0.15 - (HV - H) - 0.05      # the pair is formed here
    for nm, s in ((p, -1), (n, 1)):
        line([(xv, yc + s * HV, 0), (xv - 0.15, yc + s * HV, RT), (xv - 0.15 - (HV - H), yc + s * H, RT), (xc, yc + s * H, 0)], I1, nm)
    if k == 'D0':                          # to the top pins from above
        yt = 31.9; c = [(xc, yc), (XT, yc), (XT - (yt - yc), yt), (68.4, yt)]; to_end_pins(k, c, 32.3)
    else:
        yt = (pad(ADC, pins[k][0])[1] + pad(ADC, pins[k][1])[1]) / 2
        c = [(xc, yc), (XT, yc), (XT - (yt - yc), yt), (XSPLIT, yt)]; to_side_pins(k, c)

# ---- 3. inner pairs
XMG = 79.01; XTI = 78.81
tgt = {'D7': 42.905, 'CLK': 43.855}
for k in ('D4', 'D5', 'D6', 'D7', 'CLK'):
    p, n = names(k); yp, yn = stub(p, I1), stub(n, I1); yc = (yp + yn) / 2
    for nm, y0, s in ((p, yp, -1), (n, yn, 1)):
        yt = yc + s * H; d = abs(yt - y0)
        if d > 0.2:      # a 45 deg step does not fit before the pair starts: S of two quarter arcs
            line([(X0, y0, 0), (X0 - 0.02 - d / 2, y0, RT), (X0 - 0.02 - d / 2, yt, RT), (XMG, yt, 0)], I1, nm)
        elif d > 1e-6: line([(X0, y0, 0), (X0 - 0.02, y0, RT), (X0 - 0.02 - d, yt, RT), (XMG, yt, 0)], I1, nm)
        else: line([(X0, y0, 0), (XMG, yt, 0)], I1, nm)
    if k in ('D4', 'D5', 'D6'):
        yt = (pad(ADC, pins[k][0])[1] + pad(ADC, pins[k][1])[1]) / 2
        c = [(XMG, yc), (XTI, yc), (XTI - (yt - yc), yt), (XSPLIT, yt)]; to_side_pins(k, c)
    elif k == 'D7':                        # to the bottom pins from below
        yt = tgt[k]; c = [(XMG, yc), (XTI, yc), (XTI - (yt - yc), yt), (68.4, yt)]; to_end_pins(k, c, 42.6)
    else:                                  # clock: P straight into C480 pad 1, N steps down to C481 pad 1
        yt = tgt[k]; c = [(XMG, yc), (XTI, yc), (XTI - (yt - yc), yt), (66.6, yt)]
        A, Bp = pl.pair_paths(c, H, RC); up, dn = (A, Bp) if A[0][1] < Bp[0][1] else (Bp, A)
        (x1, y1), (x2, y2) = pad('C480', '1'), pad('C481', '1')
        assert abs(up[-1][1] - y1) < 1e-3, (up[-1], y1)
        line(up[:-1] + [(x1, y1, 0)], I1, p); micro(x1, y1, p)
        yl = dn[-1][1]; line(dn[:-1] + [(66.6, yl, RT), (66.6 - (y2 - yl), y2, RT), (x2, y2, 0)], I1, n); micro(x2, y2, n)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
