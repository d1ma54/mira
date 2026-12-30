"""scope.py IN OUT : sections 8 and 9, precise ADCs and oscilloscope, small copper only (31.12.2026).
1. Tracks up to 0.03 mm off the axis from end to end: along the axis of the pin or via now. The wires from the pins of the fast ADCs to the capacitors between them
   (pins 0.5 mm apart, pads 0.64 mm) stay from centre to centre, 3 degrees off: straight ones were tried and end 0.07 mm beside the middle of the pad.
2. Setting resistors of the fast ADCs (CSB, PDWN, SCLK, SDIO): vias in the middle of the pads, right angles instead of slanted tracks. The vias of U501 stay where they are, 0.02 mm beside the middle: an inner track of the DAC clock leaves no room.
3. Sixteen input amplifiers: the corner at R#11.2 with 90 degrees and an arc instead of 45 degrees.
4. PA_CONVST: a tail of 0.75 mm beside pin 9 of U301 removed."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish')); import lay; from lay import *
import re
b = load(sys.argv[1]); OUTER = ('F.Cu', 'B.Cu')
name = {str(k): x for k, x in b.GetNetInfo().NetsByName().items()}; full = lambda r, n: next(p.GetNetname() for p in fp(r).Pads() if p.GetNumber() == n)
lay.netof = lambda n: name.get(n) or next(x for k, x in name.items() if short(k) == n)
pads = {}
for p in b.GetPads(): pads.setdefault(p.GetNetname(), []).append(p)
def hit(net, l, q): return next((p for p in pads.get(net, ()) if p.IsOnLayer(b.GetLayerID(l)) and p.HitTest(V(q))), None)
def movevia(net, a, c):
    v = [t for t in b.GetTracks() if t.Type() == VT and t.GetNetname() == net and near(P(t.GetPosition()), a)]; assert len(v) == 1, (net, a, len(v)); mark(net, a, c); v[0].SetPosition(V(c)); mark(net, c)
def drop(net, l, x0, y0, x1, y1):
    I = lambda q: x0 <= q[0] <= x1 and y0 <= q[1] <= y1
    n = [t for t in b.GetTracks() if t.Type() != VT and t.GetNetname() == net and L(t.GetLayer()) == l and I(P(t.GetStart())) and I(P(t.GetEnd()))]; assert n, (net, l); [off(t) for t in n]
# 2
R = lambda u, p: full(u, p)
N = R('U401', '38'); movevia(N, (66.55, 32.05), (66.55, 31.87)); drop(N, 'In1.Cu', 66.5, 32, 66.6, 33.4); track(N, 'In1.Cu', [(66.55, 33.35), (66.55, 31.87)], .1)
movevia(R('U401', '39'), (65.7, 32.02), (65.7, 31.87))
N = R('U401', '40'); drop(N, 'F.Cu', 64.3, 31.8, 64.95, 33.1); track(N, 'F.Cu', [(64.45, 33.062), (64.45, 31.87), (64.85, 31.87)], .1, .15)
N = R('U401', '41'); movevia(N, (64.175, 31.995), (64.0, 31.87))
N = R('U401', '9'); drop(N, 'F.Cu', 64.3, 41.9, 64.5, 43.4); track(N, 'F.Cu', [(64.45, 41.938), (64.45, 43.32)], .1)
N = R('U501', '40'); drop(N, 'F.Cu', 108.7, 41.9, 109.3, 43.2); track(N, 'F.Cu', [(109.2, 41.938), (109.2, 43.15), (108.8, 43.15)], .1, .15)
# 3
for k in list(range(403, 411)) + list(range(503, 511)):
    N = R(f'U{k}', '1'); t = [t for t in b.GetTracks() if t.Type() not in (VT, ARC) and t.GetNetname() == N and abs(abs(P(t.GetStart())[0] - P(t.GetEnd())[0]) - .28) < .006 and abs(abs(P(t.GetStart())[1] - P(t.GetEnd())[1]) - .28) < .006]; assert len(t) == 1, (k, len(t))
    t = t[0]; a, c = sorted((P(t.GetStart()), P(t.GetEnd())), key=lambda q: q[1]); l = L(t.GetLayer()); w = mm(t.GetWidth()); off(t); track(N, l, [a, (a[0], c[1]), c], w, .2)
# 4
drop(R('U301', '9'), 'F.Cu', 56.14, 36.4, 57, 36.5)
# 1
n = m = 0; NETS = re.compile(r'Net-\((D4|D5|U4|U5)')
for t in list(b.GetTracks()):
    net = t.GetNetname()
    if t.Type() in (VT, ARC) or not NETS.search(net) or L(t.GetLayer()) not in OUTER: continue
    l = L(t.GetLayer()); a, c = P(t.GetStart()), P(t.GetEnd()); d = (abs(a[0] - c[0]), abs(a[1] - c[1])); s, g = min(d), max(d)
    if s < .002: continue
    A, C = hit(net, l, a), hit(net, l, c)
    if g < .11 and A is not None and C is not None and A.GetParentFootprint().GetReference() == C.GetParentFootprint().GetReference() and A.GetNumber() == C.GetNumber(): off(t); m += 1; continue
    if g < .25 or s / g > .12 or s > .031: continue
    rank = lambda p: 0 if p is None else (1 if p.GetParentFootprint().GetReference()[0] == 'U' else 2)                    # what gives way: small part, then chip, never a via
    if max(rank(A), rank(C)) == 0: print('by hand', net, l, a, c); continue
    if rank(A) < rank(C): a, c = c, a                                                                                     # a gives way
    k = d.index(s); q = list(a); q[k] = c[k]; assert hit(net, l, q) is not None, (net, a, c); w = mm(t.GetWidth()); off(t); track(net, l, [tuple(q), c], w); n += 1
# 5: REFIN/REFOUT of the precise ADCs with the internal reference: 10 uF (AD7606B data sheet, Internal Reference Mode)
for r in ('C301', 'C321'): fp(r).SetValue('10u 6.3V')
fields(C301='C15525', C321='C15525')
print('straightened', n, 'crumbs', m); done(sys.argv[2])
