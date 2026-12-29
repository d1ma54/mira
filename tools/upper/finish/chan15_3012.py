#!/usr/bin/env python3
"""chan15_3012.py IN OUT : +15 V of the switch U#05 (pin 11) in all 16 channels 0.2 instead of 0.1 (30.12.2026).
The line ran 0.2 mm from the pad LINE of R#13; now it runs in the middle between the two pads of R#13, 0.32 mm from each, and is as wide as 80 % of the pin."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1])
for n in range(16):
    c, u, r = 'C%d15.1' % (n + 7), 'U%d05.11' % (n + 7), 'R%d13' % (n + 7); (x0, y0), (x1, y1) = at(c), at(u); s = 1 if x1 > x0 else -1; f = 'F.Cu' if not fp(c[:-2]).IsFlipped() else 'B.Cu'
    ym = (at(r + '.1')[1] + at(r + '.2')[1]) / 2
    for t in list(b.GetTracks()):
        if t.Type() != VT and short(t.GetNetname()) == '+15V' and L(t.GetLayer()) == f and mm(t.GetWidth()) < .25:
            p, q = P(t.GetStart()), P(t.GetEnd())
            if all(-.05 <= s * (z[0] - x0) <= s * (x1 - x0) + .05 and y0 - .05 <= z[1] <= y1 + .05 for z in (p, q)): off(t)
    X = lambda d: x0 + s * d
    track('+15V', f, [(x0, y0), (X(.235), y0), (X(.235 + ym - y0), ym), (x1 - s * (.69 + y1 - ym), ym), (x1 - s * .69, y1), (x1, y1)], .2, (.3, .3, .2, .2))
done(sys.argv[2])
