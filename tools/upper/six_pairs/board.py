"""board.py : small drawing helpers of the six_pairs scripts (net by its last name, rip, line, via, micro, move)."""
import os, sys, math, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import pairlib as pl
C = pcbnew; MM = C.FromMM; mm = lambda v: v / 1e6
F, I1, I4, I6, B = C.F_Cu, C.In1_Cu, C.In4_Cu, C.In6_Cu, C.B_Cu
FP = '/FPGA, configuration, range registers/'
AREAS = ((77, 23, 104, 47.6), (96, 81, 125, 90.2))          # the FPGA with its surroundings; the slot contacts of the pairs
DROPS = ((20, 20, 160, 44.1), (77, 23, 104, 46.4), (96, 81, 125, 90.2)); DROPS_P = ((77, 23, 104, 44.1), (96, 81, 125, 90.2))      # where teardrops are renewed: changed signals; supplies
POWER = ('GND', '+3V3', '+1V1', '+2V5', 'Net-(C210-Pad1)')
b = None; KEEP = []
def load(fn): global b; b = C.LoadBoard(fn); return b
def drop(x): b.Remove(x); KEEP.append(x)                     # removed items must stay referenced, otherwise pcbnew loses its lists
def net(n):
    for k in (FP + n, '/' + n, n):
        x = b.FindNet(k)
        if x: return x
    x = C.NETINFO_ITEM(b, FP + n); b.Add(x); return b.FindNet(FP + n)
def xy(p): return (mm(p.x), mm(p.y))
def near(a, c, e=.012): return abs(a[0] - c[0]) < e and abs(a[1] - c[1]) < e
def sh(t): return t.GetNetname().split('/')[-1]
# ---------------------------------------------------------------- removal
def tears(nets):
    """take off the teardrops that belong to changed copper; a teardrop counts by the place of its pad or via, as in drops_silk.py --in"""
    n = 0; A = {}
    for p in list(b.GetPads()) + [t for t in b.GetTracks() if t.Type() == C.PCB_VIA_T]: A.setdefault(p.GetNetCode(), []).append((*xy(p.GetPosition()), p))
    for z in list(b.Zones()):
        if not z.IsTeardropArea(): continue
        k = z.GetNetname().split('/')[-1]; R = DROPS_P if k in POWER else DROPS if k in nets else ()
        if not R: continue
        q = z.GetBoundingBox(); x0, y0, x1, y1 = mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom()); l = z.GetLayer()
        x, y, _ = min((a for a in A[z.GetNetCode()] if a[2].IsOnLayer(l)), key=lambda a: (math.hypot(max(x0 - a[0], 0, a[0] - x1), max(y0 - a[1], 0, a[1] - y1)), math.hypot(a[0] - (x0 + x1) / 2, a[1] - (y0 + y1) / 2)))
        if any(r[0] < x < r[2] and r[1] < y < r[3] for r in R): drop(z); n += 1
    print('teardrops taken off', n)
def rip(name, f=None, via=None):
    """remove tracks of net `name` with f(layer, a, b) true and vias with via(x, y) true (None: all)"""
    n = 0
    for t in list(b.GetTracks()):
        if sh(t) != name: continue
        if t.Type() == C.PCB_VIA_T:
            if via is None or via(*xy(t.GetPosition())): drop(t); n += 1
        elif f is None or f(t.GetLayer(), xy(t.GetStart()), xy(t.GetEnd())): drop(t); n += 1
    return n
def renet(old, new, f, via):
    for t in list(b.GetTracks()):
        if sh(t) != old: continue
        if t.Type() == C.PCB_VIA_T: ok = via(*xy(t.GetPosition()))
        else: ok = f(t.GetLayer(), xy(t.GetStart()), xy(t.GetEnd()))
        if ok: t.SetNet(net(new))
# ---------------------------------------------------------------- drawing
def line(name, layer, pts, w=.1, r=.3):
    """polyline with rounded corners; two equal points in a row give a sharp corner"""
    pl.emit(b, pl.round_path([(p[0], p[1], p[2] if len(p) > 2 else r) for p in pts]), layer, net(name), w)
def via(name, x, y, d=.4, h=.3):
    v = C.PCB_VIA(b); v.SetPosition(pl.V(x, y)); v.SetNet(net(name)); v.SetViaType(C.VIATYPE_THROUGH); v.SetLayerPair(F, B); v.SetWidth(F, MM(d)); v.SetDrill(MM(h)); b.Add(v)
def micro(name, x, y, side):
    v = C.PCB_VIA(b); v.SetPosition(pl.V(x, y)); v.SetNet(net(name)); v.SetViaType(C.VIATYPE_MICROVIA)
    top, bot = (F, I1) if side == 'F' else (I6, B)
    v.SetLayerPair(top, bot); v.SetWidth(top, MM(.25)); v.SetDrill(MM(.1)); b.Add(v)
def place(ref, x, y, rot):
    f = b.FindFootprintByReference(ref); f.SetOrientationDegrees(rot); f.SetPosition(pl.V(x, y))
def move(ref, dx, dy):
    f = b.FindFootprintByReference(ref); p = f.GetPosition(); f.SetPosition(C.VECTOR2I(p.x + MM(dx), p.y + MM(dy)))
