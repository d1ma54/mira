"""cur.py IN OUT : section 7, how the current becomes a voltage: follower U#06, difference amplifier U#07 (30.12.2026). The same in all 16 channels.
fb:   output of the follower: straight from pin 1 down and to pin 4, the way to R#14 leaves this bar at a right angle (before: two waves around pin 4).
fast: R#18 0.32 mm up, so that its pad stands in line with pin 1 of U#07: one straight bar R#18 - pin 1, R#15 comes from above (before: two steps of 0.65 and 0.32 mm).
      One width, 0.1 mm, all the way to the oscilloscope (before: 0.2 on the surface, 0.1 inside). 0.15 mm was tried: it does not fit between the vias of the inner layers
      in seven places. The net only feeds 1 kOhm and 10 kOhm inputs, 0.3 Ohm more changes nothing.
in+:  R#16 0.37 mm towards the middle, exactly above pin 3 of U#07: no step.
in-:  one width, 0.1 mm, as in the VSET amplifier: least capacitance.
slow: I_SLOW enters R#18 through the middle of its pad and goes on straight to C#08; small tails beside the pad removed.
Local x, y are counted from the middle of U#05; x is mirrored on the front side."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish')); import lay; from lay import *
b = load(sys.argv[1]); Y = -5.6
def cell(u):
    f = fp(f'U{u}05'); s = 1 if f.IsFlipped() else -1; X0, Y0 = P(f.GetPosition()); own, inn = ('B.Cu', 'In6.Cu') if s > 0 else ('F.Cu', 'In1.Cu')
    G = lambda x, y: (X0 + s * x, Y0 + y); loc = lambda q: ((q[0] - X0) * s, q[1] - Y0); full = lambda r, n: next(p.GetNetname() for p in fp(r).Pads() if p.GetNumber() == n)
    N = {k: full(f'{r[0]}{u}{r[1:]}', n) for k, r, n in (('FB', 'U06', '1'), ('FAST', 'U07', '1'), ('IN-', 'U07', '4'), ('IN+', 'U07', '3'), ('SLOW', 'R18', '2'), ('OUT', 'U03', '1'))}
    T = lambda k, lay, w, R, *q: tr(N[k], lay, [G(*v) for v in q], w, R)
    def tr(net, lay, pts, w, R):                                                              # nets with the same short name in every channel: by the full name
        m = lay_net[0]; lay_net[0] = net
        track(net, lay, pts, w, R); lay_net[0] = m
    mine = [(k, t, loc(P(t.GetStart())), loc(P(t.GetEnd()))) for t in list(b.GetTracks()) for k in N if t.GetNetname() == N[k]]
    slow = {}; low = any(k == 'SLOW' and t.Type() == VT and p[1] > -3 and abs(p[0] + 7.24) < 1.5 for k, t, p, e in mine)   # channels 9, 11, 14 since c25.py: the via stands on the straight line to C#08
    for k, t, p, e in mine:
        v = t.Type() == VT; l = None if v else L(t.GetLayer()); lo, hi = min(p[1], e[1]), max(p[1], e[1])
        if k == 'FB' and not v and min(p[0], e[0]) > 3.5 and hi < 3.0: off(t)                  # everything at U#06 down to the corner of the way round
        elif k in ('FAST', 'IN+') and not v and l == own: off(t)
        elif k == 'IN-' and l == own: t.SetWidth(100000); mark(t.GetNetname(), G(*p), G(*e))
        elif k == 'OUT' and l == own and max(p[0], e[0]) < -2.9 and lo > -9.3: off(t)
        elif k == 'SLOW' and low:
            if not v and t.Type() != ARC and l == own and all(abs(q[0] + 7.24) < .01 for q in (p, e)) and hi > -1: off(t)
        elif k == 'SLOW':
            if v:
                if abs(p[0] + 7.24) < 1.5 and -6 < p[1] < -5: slow['via'] = (p, t.GetViaType() == pcbnew.VIATYPE_MICROVIA); off(t)
            elif l == own and all(-7.95 < q[0] < -6.1 and q[1] > -6.2 for q in (p, e)): off(t)
            elif l == own and lo < -6.2 and abs(p[0] - e[0]) < .01 and abs(p[0] + 7.85) < .05 and hi > -6.2: slow['in'] = (p[0], lo); off(t)
            elif l != own and (t.Type() == ARC or abs(p[1] - e[1]) > .01) and any(abs(q[0] + 7.24) < 1.7 and q[1] > -6.5 for q in (p, e)): slow.setdefault('deep', []).append((l, t.Type() == ARC, p, e)); off(t)
    place(f'R{u}18', *G(-7.24, (Y - 6.62) / 2)); place(f'R{u}16', *G(-3.6, -8.7))
    T('FB', inn, .1, .25, (3.6, -6.62), (3.6, -4.34), (5.5, -4.34)); T('FB', inn, .1, 0, (5.05, -4.34), (5.05, 2.7))
    T('FB', inn, .1, .25, (4.8, -4.34), (5.05, -4.34), (5.05, -4.09)); T('FB', inn, .1, .2, (5.25, -4.34), (5.05, -4.34), (5.05, -4.14))
    T('FAST', own, .1, 0, (-5.5, -6.62), (-7.24, -6.62)); T('FAST', own, .1, 0, (-6.15, -8.19), (-6.15, -6.62))
    for d in (-1, 1): T('FAST', own, .1, .25, (-6.15 + d * .25, -6.62), (-6.15, -6.62), (-6.15, -6.87))
    T('IN+', own, .2, 0, (-5.22, -8.19), (-3.6, -8.19), (-3.6, -6.62))
    T('OUT', own, .2, .2, (-3.6, -9.21), (-2.98, -9.21), (-2.98, -4.54))
    T('SLOW', own, .12, 0, (-7.24, Y), (-7.24, -.51))
    if low: pass
    elif 'in' in slow: x, y = slow['in']; T('SLOW', own, .12, .15, (x, y), (x, Y), (-7.24, Y))
    else:
        p, small = slow['via']; q = (p[0], Y); T('SLOW', own, .12, 0, (-7.24, Y), q); l = slow['deep']
        if small: micro(N['SLOW'], G(*q), s < 0)
        else: fvia(N['SLOW'], G(*q), .4)
        for lay_, arc, a, e in l:
            if arc: c = (p[0], e[1] if abs(a[0] - p[0]) < .01 else a[1]); z = e if abs(a[0] - p[0]) < .01 else a; r = abs(c[1] - Y); T('SLOW', lay_, .12, r / 2, q, c, z)
            elif abs(a[1] - e[1]) > .5: z = e if near(a, p, .02) else a; T('SLOW', lay_, .12, 0, q, z)
    print(u - 7, slow)
lay_net = [None]; _netof = lay.netof
lay.netof = lambda n: lay_net[0] and b.FindNet(lay_net[0]) or b.FindNet(n) or _netof(n)
for u in range(7, 23): cell(u)
done(sys.argv[2])
