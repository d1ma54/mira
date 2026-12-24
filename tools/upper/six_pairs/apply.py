#!/usr/bin/env python3
"""apply.py IN SOLUTION.json CONFIG.json OUT : puts a solution of nego.py on the board: the old copper of the changed nets inside the
window goes, the new lines come with rounded corners; all copper of these nets gets one width (0.1 mm)."""
import sys, json, math
import board as K_; from board import *
IN, SOL, CF, OUTF = sys.argv[1:5]; b = load(IN)
cfg = json.load(open(CF)); s = json.load(open(SOL)); LY = [F, I1, I4, I6, B]; R = cfg['region']; X1 = cfg.get('x1', {}); short = lambda n: n.split('/')[-1]
WIDTH = cfg.get('width', {})
for n, items in s['nets'].items():
    k = short(n); x1 = X1.get(k, R[2])
    def loc(p): return R[0] - 1e-3 < p[0] < x1 + 1e-3 and R[1] - 1e-3 < p[1] < R[3] + 1e-3
    for t in list(b.GetTracks()):
        if t.GetNetname() != n: continue
        if t.Type() == C.PCB_VIA_T: ok = loc(xy(t.GetPosition()))
        else: ok = loc(xy(t.GetStart())) and loc(xy(t.GetEnd()))
        if ok: drop(t)
        elif t.Type() != C.PCB_VIA_T: t.SetWidth(MM(WIDTH.get(k, .1)))
u = b.FindFootprintByReference('U201')
for n, q in s['balls'].items():
    k = short(n); old = cfg['ball'][k]
    if old != q: u.FindPadByNumber(old).SetNetCode(0) if u.FindPadByNumber(old).GetNetname() == n else None
for n, q in s['balls'].items(): u.FindPadByNumber(q).SetNet(b.FindNet(n))
for n, items in s['nets'].items():
    k = short(n); run = []; w = WIDTH.get(k, .1)
    def flush():
        global run
        if run: pl.emit(b, pl.round_path([(p[0], p[1], .3) for p in run[1]]), LY[run[0]], b.FindNet(n), w)
        run = []
    for i in items:
        if i[0] == 'T':
            a, c = (i[2], i[3]), (i[4], i[5])
            if run and run[0] == int(i[1]) and math.dist(run[1][-1], a) < 1e-6: run[1].append(c)
            else: flush(); run = [int(i[1]), [a, c]]
        else:
            flush(); x, y = i[1], i[2]
            v = C.PCB_VIA(b); v.SetPosition(pl.V(x, y)); v.SetNet(b.FindNet(n))
            if i[6]: v.SetViaType(C.VIATYPE_THROUGH); v.SetLayerPair(F, B); v.SetWidth(F, MM(.4)); v.SetDrill(MM(.3))
            else: top, bot = (F, I1) if 0 in i[5] else (I6, B); v.SetViaType(C.VIATYPE_MICROVIA); v.SetLayerPair(top, bot); v.SetWidth(top, MM(.25)); v.SetDrill(MM(.1))
            b.Add(v)
    flush()
# ---- new copper meets the old one on another grid: ends of one net closer than 0.03 mm become one point
import collections
from draw import CHANGED
ends = collections.defaultdict(list); snapped = 0
for t in b.GetTracks():
    if t.Type() != C.PCB_VIA_T and (sh(t) in CHANGED or t.GetNetname() in s['nets']):
        for e, q in enumerate((t.GetStart(), t.GetEnd())):
            if any(k[0] < mm(q.x) < k[2] and k[1] < mm(q.y) < k[3] for k in AREAS): ends[(t.GetNetCode(), t.GetLayer())].append((t, e))      # nothing inside the channels moves
at = lambda q: q[0].GetStart() if q[1] == 0 else q[0].GetEnd()
for L in ends.values():
    for i, p in enumerate(L):
        for q in L[i + 1:]:
            if p[0] is q[0]: continue
            u, v = at(p), at(q); d = math.hypot(u.x - v.x, u.y - v.y)
            if not 0 < d < MM(.03): continue
            straight = [k for k in (p, q) if k[0].Type() == C.PCB_TRACE_T and k[0].GetLength() > 12 * d]
            if not straight: continue
            m = max(straight, key=lambda k: k[0].GetLength()); o = q if m is p else p; w = at(o)
            (m[0].SetStart if m[1] == 0 else m[0].SetEnd)(C.VECTOR2I(w.x, w.y)); snapped += 1
print('ends snapped', snapped)
# ---- an old line that runs on past its joint with new copper is cut there
for t in [t for t in b.GetTracks() if t.Type() == C.PCB_TRACE_T and (sh(t) in CHANGED or t.GetNetname() in s['nets']) and t.GetLength() > MM(2)]:
    l = t.GetLayer(); n = sh(t); me = t.m_Uuid.AsString(); O = [o for o in b.GetTracks() if o.GetNetCode() == t.GetNetCode() and o.IsOnLayer(l) and o.m_Uuid.AsString() != me]
    for e in (0, 1):
        p, q = xy(at((t, e))), xy(at((t, 1 - e))); L = math.dist(p, q); u = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        if any(math.dist(p, xy(o.GetPosition())) < mm(o.GetWidth(l)) / 2 if o.Type() == C.PCB_VIA_T else min(math.dist(p, xy(o.GetStart())), math.dist(p, xy(o.GetEnd()))) < .01 for o in O): continue
        if any(k.GetNetCode() == t.GetNetCode() and k.IsOnLayer(l) and k.HitTest(pl.V(*p)) for k in b.GetPads()): continue
        J = []
        for o in O:
            if o.Type() == C.PCB_VIA_T: continue
            for g in (0, 1):
                v = xy(at((o, g))); d = (v[0] - p[0]) * u[0] + (v[1] - p[1]) * u[1]; off = abs((v[0] - p[0]) * u[1] - (v[1] - p[1]) * u[0])
                if .02 < d < 1 and off < .05: J.append((d, o, g))
        if J:
            d, o, g = min(J, key=lambda j: j[0]); w = pl.V(p[0] + u[0] * d, p[1] + u[1] * d)
            if o.Type() == C.PCB_TRACE_T and o.GetWidth() == t.GetWidth():        # one line with a rounded corner instead of the two
                o0 = xy(at((o, 1 - g))); n_, w_ = t.GetNet(), mm(t.GetWidth()); drop(o); drop(t); pl.emit(b, pl.round_path([(*o0, .3), (*xy(w), .3), (*q, .3)]), l, n_, w_)
            else: (t.SetStart if e == 0 else t.SetEnd)(w)
            print('cut', n, 'on', b.GetLayerName(l), 'by %.3f mm at' % d, xy(w)); break
C.ZONE_FILLER(b).Fill(b.Zones()); b.Save(OUTF); print('saved', OUTF)
