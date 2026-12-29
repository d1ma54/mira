"""lay.py : helpers for hand-written layout steps (29.12.2026, taken from core_2912.py). Use: from lay import *; load(IN); ...; done(OUT).
Places that change are remembered; their teardrops go away and OUT.args lists the rectangles for drops_silk.py."""
import math, pcbnew
mm = pcbnew.ToMM; VT, ARC = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; KEEP = []; RECT = {}; b = None
V = lambda q: pcbnew.VECTOR2I(round(q[0] * 1e6), round(q[1] * 1e6)); P = lambda v: (v.x / 1e6, v.y / 1e6); near = lambda a, c, e=.012: math.dist(a, c) < e; short = lambda n: n.split('/')[-1]
def load(f):
    global b; b = pcbnew.LoadBoard(f); return b
def L(l): return b.GetLayerName(l)
def mark(net, *qs): RECT.setdefault(short(net), []).extend(qs)
def off(o): mark(o.GetNetname(), P(o.GetStart()), P(o.GetEnd())); b.Remove(o); KEEP.append(o)
def fp(ref): return b.FindFootprintByReference(ref)
def at(name): r, n = name.split('.'); return P(next(p for p in fp(r).Pads() if p.GetNumber() == n).GetPosition())
def netof(n): return next(x for k, x in b.GetNetInfo().NetsByName().items() if short(str(k)) == n)
def novia(net, *qs):
    for q in qs:
        h = [t for t in b.GetTracks() if t.Type() == VT and short(t.GetNetname()) == net and near(P(t.GetPosition()), q)]; assert len(h) == 1, (net, q, len(h)); off(h[0])
def cut(net, x0, y0, x1, y1, *lays):
    """tracks and arcs (not vias) of the net with both ends in the box"""
    n = 0; I = lambda q: x0 <= q[0] <= x1 and y0 <= q[1] <= y1
    for t in list(b.GetTracks()):
        if t.Type() != VT and short(t.GetNetname()) == net and L(t.GetLayer()) in lays and I(P(t.GetStart())) and I(P(t.GetEnd())): off(t); n += 1
    assert n, (net, lays, x0, y0, x1, y1); return n
def fvia(net, q, w=.5):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(q)); v.SetDrill(300000); v.SetWidth(round(w * 1e6)); v.SetNet(netof(net)); b.Add(v); mark(net, q)
def micro(net, q, top=False):
    v = pcbnew.PCB_VIA(b); v.SetPosition(V(q)); v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(*((pcbnew.F_Cu, b.GetLayerID('In1.Cu')) if top else (b.GetLayerID('In6.Cu'), pcbnew.B_Cu))); v.SetDrill(100000); v.SetWidth(250000); v.SetNet(netof(net)); b.Add(v); mark(net, q)
def track(net, lay, pts, w, R=()):
    """straight pieces through pts, corner i rounded with radius R[i] (a number = all corners)"""
    pts = [at(q) if isinstance(q, str) else q for q in pts]; R = [R] * len(pts) if isinstance(R, (int, float)) else list(R) + [0] * len(pts); last = pts[0]
    def add(o): o.SetWidth(round(w * 1e6)); o.SetLayer(b.GetLayerID(lay)); o.SetNet(netof(net)); b.Add(o)
    def line(a, c):
        if math.dist(a, c) > .001: t = pcbnew.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(c)); add(t)
    for i in range(1, len(pts)):
        if i == len(pts) - 1 or not R[i - 1]: line(last, pts[i]); last = pts[i]; continue
        a, c, d = pts[i - 1], pts[i], pts[i + 1]; u = [(a[k] - c[k]) / math.dist(a, c) for k in (0, 1)]; v = [(d[k] - c[k]) / math.dist(d, c) for k in (0, 1)]; th = math.acos(max(-1, min(1, u[0] * v[0] + u[1] * v[1]))); s = R[i - 1] / math.tan(th / 2)
        assert s <= math.dist(last, c) + 1e-6 and s <= math.dist(c, d) + 1e-6, ('radius too large', net, c)
        p, q = [tuple(c[k] + z[k] * s for k in (0, 1)) for z in (u, v)]; h = [u[k] + v[k] for k in (0, 1)]; n = math.hypot(*h); D = R[i - 1] / math.sin(th / 2); m = tuple(c[k] + h[k] / n * (D - R[i - 1]) for k in (0, 1))
        line(last, p); o = pcbnew.PCB_ARC(b); o.SetStart(V(p)); o.SetMid(V(m)); o.SetEnd(V(q)); add(o); last = q
    mark(net, *pts)
def marks(f): [mark(p.GetNetname(), P(p.GetPosition())) for p in f.Pads() if p.GetNetname()]
def shift(ref, dx, dy): f = fp(ref); marks(f); f.Move(V((dx, dy))); marks(f)
def place(ref, x, y, a=None):
    f = fp(ref); marks(f); f.SetPosition(V((x, y)))
    if a is not None: f.SetOrientationDegrees(a)
    marks(f)
def swapfp(ref, name, value=None):
    """another footprint of the MIRA library for a two-pin part: same place, nets, fields"""
    import os
    f = fp(ref); marks(f); lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../hardware/libraries/MIRA.pretty'); n = pcbnew.FootprintLoad(lib, name); n.SetFPID(pcbnew.LIB_ID('MIRA', name)); flip = f.IsFlipped(); nets = {p.GetNumber(): p.GetNet() for p in f.Pads()}
    n.SetReference(f.GetReference()); n.SetValue(value or f.GetValue()); n.SetPath(f.GetPath()); n.SetSheetname(f.GetSheetname()); n.SetSheetfile(f.GetSheetfile()); n.SetAttributes(f.GetAttributes()); b.Add(n); n.SetPosition(f.GetPosition())
    if flip: n.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    n.SetOrientation(f.GetOrientation()); [p.SetNet(nets[p.GetNumber()]) for p in n.Pads() if p.GetNumber() in nets]
    for q in f.GetFields():
        if q.GetName() not in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description') and not n.HasField(q.GetName()): n.SetField(q.GetName(), q.GetText()); n.GetField(q.GetName()).SetVisible(False)
    n.Reference().SetVisible(f.Reference().IsVisible()); b.Remove(f); KEEP.append(f); marks(n); return n
def fields(**kw):
    for r, v in kw.items(): fp(r).SetField('LCSC', v); fp(r).GetField('LCSC').SetVisible(False)
def pin(ref, num, q, a=None):
    """turns the part and moves it so that this pad stands at q"""
    f = fp(ref); marks(f)
    if a is not None: f.SetOrientationDegrees(a)
    c = at(f'{ref}.{num}'); f.Move(V((q[0] - c[0], q[1] - c[1]))); marks(f)
def put(ref, num, q, to, top=None):
    """pad num at q, the other pad of the two-pin part in direction to = 'R', 'L', 'U', 'D'; top = True / False puts it on that side"""
    f = fp(ref); marks(f)
    if top is not None and f.IsFlipped() == top: f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    o = '2' if num == '1' else '1'
    for a in (0, 90, 180, 270):
        f.SetOrientationDegrees(a); c, d = at(f'{ref}.{num}'), at(f'{ref}.{o}'); v = (d[0] - c[0], d[1] - c[1])
        if {'R': v[0] > .3, 'L': v[0] < -.3, 'D': v[1] > .3, 'U': v[1] < -.3}[to] and min(abs(v[0]), abs(v[1])) < .01: return pin(ref, num, q)
    raise SystemExit(ref)
def area(net, lay, q, pts):
    """the supply area at point q gets a new outline, or goes away with pts = None"""
    z = [z for z in b.Zones() if not z.IsTeardropArea() and short(z.GetNetname()) == net and L(z.GetFirstLayer()) == lay and z.Outline().Contains(V(q))]; assert len(z) == 1, (net, lay, len(z)); z = z[0]
    if pts is None: b.Remove(z); KEEP.append(z); return
    s = pcbnew.SHAPE_POLY_SET(); s.NewOutline(); [s.Append(V(p)) for p in pts]; z.Outline().RemoveAllContours(); z.Outline().Append(s)
def wipe(net, x0, y0, x1, y1, lays=('F.Cu', 'B.Cu', 'In6.Cu'), vias=True):
    """like cut, but may find nothing; vias = True takes the vias of the box as well"""
    I = lambda q: x0 <= q[0] <= x1 and y0 <= q[1] <= y1
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) == net and I(P(t.GetStart())) and I(P(t.GetEnd())) and (vias if t.Type() == VT else L(t.GetLayer()) in lays): off(t)
def nodrops(x0, y0, x1, y1):
    """all teardrops of the box go; they are made again"""
    for z in list(b.Zones()):
        if z.IsTeardropArea():
            c = P(z.GetBoundingBox().GetCenter())
            if x0 <= c[0] <= x1 and y0 <= c[1] <= y1: mark(z.GetNetname(), c); b.Remove(z); KEEP.append(z)
box = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def done(out):
    gone = 0
    for z in list(b.Zones()):
        if z.IsTeardropArea():
            c = P(z.GetBoundingBox().GetCenter())
            if any(math.dist(c, q) < .9 for q in RECT.get(short(z.GetNetname()), ())): b.Remove(z); KEEP.append(z); gone += 1
    b.Save(out); print('teardrops off', gone)
    open(out + '.args', 'w').write(' '.join('--in "%s" "%s"' % (';'.join('%.2f,%.2f,%.2f,%.2f' % (x - .95, y - .95, x + .95, y + .95) for x, y in qs), n) for n, qs in RECT.items()))
