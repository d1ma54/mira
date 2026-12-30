"""amp.py IN OUT : section 5, the channel amplifier U#03 and the four ranges (30.12.2026). The same in all 16 channels.
row: under the switch U#04 the pairs stand 50 uA (R#09 C#05), 500 nA (R#10 C#06), 5 mA (C#24 R#08) from left to right. Before, 5 mA stood in the middle and went
     round the switch on 0.1 mm, 500 nA dived to the inner layer; now 5 mA goes straight down to its pin, 500 nA stays on the surface: two microvias less.
line: C#07 and R#12 stand on the lines of their neighbours, so F and OUT need no small steps.
width: the whole way of the line current, OUT -> range -> F, is 0.2 mm = 80 % of the 0.25 mm pads, on all layers; SENSE only looks at the voltage: 0.1 mm.
OUT, F and SENSE run at right angles; OUT to R#11 leaves U#04 at pin 9, there the way up is free.
Local x, y are counted from the middle of U#04; x is mirrored on the front side."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish')); import lay; from lay import *
b = load(sys.argv[1])
net = lambda r, n: next(p.GetNetname() for p in fp(r).Pads() if p.GetNumber() == n)
ROW = (('R', '09', -2.275), ('C', '05', -1.345), ('R', '10', -.415), ('C', '06', .515), ('C', '24', 1.445), ('R', '08', 2.375))
Y1, Y2 = -2.78, -3.80              # pads 1 (ranges) and 2 (F) of the row
def cell(u):
    f = fp(f'U{u}04'); s = 1 if f.IsFlipped() else -1; X, Y = P(f.GetPosition()); own, inn = ('B.Cu', 'In6.Cu') if s > 0 else ('F.Cu', 'In1.Cu')
    G = lambda x, y: (X + s * x, Y + y); W = lambda *q: [G(*v) for v in q]
    N = {k: net(f'U{u}' + r, n) for k, r, n in (('OUT', '03', '1'), ('F', '05', '1'), ('SENSE', '05', '12'), ('D1', '04', '16'), ('D4', '04', '5'), ('D2', '04', '13'))}
    S = {k: short(v) for k, v in N.items()}; NT = {k: b.FindNet(v) for k, v in N.items()}
    for t in list(b.GetTracks()):
        k = next((k for k, v in N.items() if v == t.GetNetname()), None)
        if not k: continue
        q, e = [((p[0] - X) * s, p[1] - Y) for p in (P(t.GetStart()), P(t.GetEnd()))]
        if t.Type() == VT:
            if k == 'D2' or k == 'OUT' and near(q, (.75, -1.46)) or k == 'F' and q[1] < 0 or k == 'SENSE' and q[0] > 7: off(t)
        elif not (k == 'OUT' and L(t.GetLayer()) == own and max(abs(q[0]), abs(e[0])) < .95 and max(abs(q[1]), abs(e[1])) < 1.5): off(t)     # the bridge between the four pins stays
    for a, r, x in ROW: place(f'{a}{u}{r}', *G(x, (Y1 + Y2) / 2))
    shift(f'C{u}07', s * .05, .31); shift(f'R{u}12', 0, -.32)
    lay.netof, keep = (lambda n: NT[n]), lay.netof          # the names F and SENSE repeat in every channel
    T = lambda k, l, w, R, *q: track(k, l, W(*q), w, R)
    for k, x0, x1 in (('D4', -2.275, -1.345), ('D2', -.415, .515), ('D1', 1.445, 2.375)): T(k, own, .2, 0, (x0, Y1), (x1, Y1))
    T('D4', own, .2, .25, (-2.275, Y1), (-2.275, .75), (-1.46, .75)); T('D1', own, .2, .25, (2.375, Y1), (2.375, .75), (1.46, .75))
    T('D2', own, .2, (.2, .2), (1.46, -.75), (1.46, -2.195), (.515, -2.195), (.515, Y1))
    T('F', own, .2, (.4, .4), (-2.275, Y2), (3.315, Y2), (3.315, -2.75), (4.25, -2.75)); T('F', own, .2, 0, (4.25, -2.75), (5.5, -2.75), (5.5, -1.02), (7.24, -1.02))
    micro('F', G(4.25, -2.75), s < 0); T('F', inn, .2, .4, (4.25, -2.75), (2.85, -2.75), (2.85, 8.0), (-1.46, 8.0), (-1.46, 6.35))
    T('OUT', own, .2, .4, (-3.97, -3.61), (-2.98, -3.61), (-2.98, 1.46), (-.73, 1.46)); T('OUT', own, .2, .25, (4.25, -3.77), (4.25, -4.4), (5.5, -4.4))
    micro('OUT', G(-.75, -1.46), s < 0); T('OUT', inn, .2, .4, (-.75, -1.46), (-.75, -5.375), (5.5, -5.375), (5.5, -4.4)); T('OUT', inn, .2, 0, (2.38, -5.375), (2.38, -5.95))
    micro('SENSE', G(7.24, 0), s < 0); T('SENSE', inn, .1, .4, (1.46, 6.35), (2.4, 6.35), (2.4, -3.6), (7.24, -3.6), (7.24, 0)); T('SENSE', inn, .1, .4, (4.65, -7.85), (6.4, -7.85), (6.4, -3.6))
    for k, w, c, y in (('OUT', .2, 2.38, -5.375 - .25),): [T(k, inn, w, .25, (c + d * .25, -5.375), (c, -5.375), (c, y)) for d in (-1, 1)]
    for d in (-1, 1): T('SENSE', inn, .1, .25, (6.4 + d * .25, -3.6), (6.4, -3.6), (6.4, -3.85))
    lay.netof = keep
    for k in N:                                             # the marks for the teardrops under the real short name
        if k in RECT: RECT.setdefault(S[k], []).extend(RECT.pop(k)) if S[k] != k else None
for u in range(7, 23): cell(u)
# channel 12: SLOT_ID0 passes between R#19 and R#12; 0.05 mm up keeps 0.5 mm to F
novia('SLOT_ID0', (88.4, 74.0)); cut('SLOT_ID0', 86.6, 73.1, 88.5, 74.1, 'F.Cu'); cut('SLOT_ID0', 88.3, 73.9, 88.5, 84, 'In1.Cu')
micro('SLOT_ID0', (88.4, 73.95), True); track('SLOT_ID0', 'In1.Cu', [(88.4, 83.95), (88.4, 73.95)], .1); track('SLOT_ID0', 'F.Cu', [(88.4, 73.95), (86.7, 73.95), (86.7, 73.2)], .1, .75)
# channel 3: the step of SLOT_ID1 1.15 mm higher, above the corner of SENSE
cut('SLOT_ID1', 86.6, 51.4, 87.1, 83.8, 'In6.Cu'); track('SLOT_ID1', 'In6.Cu', [(86.65, 51.5), (86.65, 71.9), (87.05, 71.9), (87.05, 83.75)], .1, .2)
done(sys.argv[2])
