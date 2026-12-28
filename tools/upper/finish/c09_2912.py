#!/usr/bin/env python3
"""c09_2912.py IN OUT : +15 V of the channel amplifiers runs through its capacitors, in all sixteen channels (29.12.2026, variant 1 chosen by the project manager).
Before: two +15 V vias per place, the right one straight in front of U#02 pin 5, so the current passed C#09 by; C#09 hung on a 0.77 mm stub, the ground of C#11 went
4.75 mm over a 0.1 mm track on the inner layer, and the switch U#04 took +15 V from a via with no capacitor on the way.
After: C#09 stands 0.77 mm lower with its pad on the line and one via in that pad (the pads of the front and back channel lie on each other), a straight track to
U#02 pin 5; the line to U#03 runs through C#09 and C#11; both grounds are vias in the pads; U#04 is fed from the pad of C#11.
Moved for it: VSET and OUT on In1 / In6; on In4 I_SLOW3 and I_SLOW15 pass between the new vias, the pairs TX7 and LINK_CLK go round them (channels 5 / 13).
Teardrops are made afterwards: drops_silk.py IN OUT --in RECTANGLES NETS (this script prints the arguments)."""
import sys, math, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); L = b.GetLayerName; mm = pcbnew.ToMM; VIA, ARC = pcbnew.PCB_VIA_T, pcbnew.PCB_ARC_T; Q = math.sqrt(2) - 1

def rnd(pts, r):
    """corners of a broken line as tangent arcs; r: one radius or one per corner. A point (x, y, mx, my) ends an arc through its middle (mx, my)."""
    out = [pts[0]]; r = r if isinstance(r, list) else [r] * (len(pts) - 2)
    for R, p, q, s in zip(r, pts, pts[1:], pts[2:]):
        u, v = ((p[0] - q[0], p[1] - q[1]), (s[0] - q[0], s[1] - q[1])); lu, lv = math.hypot(*u), math.hypot(*v); u, v = (u[0] / lu, u[1] / lu), (v[0] / lv, v[1] / lv)
        a = math.acos(u[0] * v[0] + u[1] * v[1]) / 2; d = R / math.tan(a); assert d < min(lu, lv), (p, q, s, R)
        h = (u[0] + v[0], u[1] + v[1]); k = (R / math.sin(a) - R) / math.hypot(*h)
        out += [(q[0] + u[0] * d, q[1] + u[1] * d), (q[0] + v[0] * d, q[1] + v[1] * d, q[0] + h[0] * k, q[1] + h[1] * k)]
    return out + [pts[-1]]

def arc_down(s, e):
    """one arc from s that reaches e going straight down"""
    w, h = e[0] - s[0], e[1] - s[1]; R = (w * w + h * h) / (2 * w); c = (e[0] - R, e[1]); a = math.asin(h / R) / 2
    return [s, (*e, c[0] + R * math.cos(a), c[1] - R * math.sin(a))]

rects, slow_rects = [], []
for k in range(8):
    ax = 30.825 + 16 * k; ch = {'F.Cu': f'/Channels/CH{8 + k}/', 'B.Cu': f'/Channels/CH{k}/'}; ch['In1.Cu'], ch['In6.Cu'] = ch['F.Cu'], ch['B.Cu']
    P = lambda x, y: pcbnew.VECTOR2I(round((ax + x) * 1e6), round(y * 1e6)); X = lambda v: mm(v.x) - ax; Y = lambda v: mm(v.y)
    at = lambda v, *q: any(abs(X(v) - x) < .03 and abs(Y(v) - y) < .03 for x, y in q)
    def track(net, lay, pts, w):
        for p, q in zip(pts, pts[1:]):
            t = pcbnew.PCB_ARC(b) if len(q) > 2 else pcbnew.PCB_TRACK(b)
            if len(q) > 2: t.SetMid(P(*q[2:]))
            t.SetStart(P(*p[:2])); t.SetEnd(P(*q[:2])); t.SetWidth(round(w * 1e6)); t.SetLayer(b.GetLayerID(lay)); t.SetNet(b.FindNet(net)); b.Add(t)
    def both(net, lays, pts, w):                                                  # the front channel and its mirror image on the back
        track(ch[lays[0]] + net if net[0] != '+' else net, lays[0], pts, w); track(ch[lays[1]] + net if net[0] != '+' else net, lays[1], [tuple(-v if i % 2 == 0 else v for i, v in enumerate(p)) for p in pts], w)
    def via(net, x, y, lays=None):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetNet(b.FindNet(net)); v.SetViaType(pcbnew.VIATYPE_MICROVIA if lays else pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(*map(b.GetLayerID, lays or ('F.Cu', 'B.Cu'))); v.SetWidth(250000 if lays else 500000); v.SetDrill(100000 if lays else 300000); b.Add(v)
    slow = {2: '/Channels/I_SLOW3', 7: '/Channels/I_SLOW15'}.get(k); fast = ('TX7_P', 'TX7_N', 'LINK_CLK_P', 'LINK_CLK_N') if k == 5 else (); runs = {}; n = collections.Counter()
    for t in list(b.GetTracks()):
        net, last, lay, s, e = t.GetNetname(), t.GetNetname().split('/')[-1], L(t.GetLayer()), t.GetStart(), t.GetEnd(); out, inn = lay in ('F.Cu', 'B.Cu'), lay in ('In1.Cu', 'In6.Cu')
        box = lambda x0, y0, x1, y1: all(x0 <= X(v) <= x1 and y0 <= Y(v) <= y1 for v in (s, e)); m = -1 if lay in ('B.Cu', 'In6.Cu') else 1
        if t.Type() == VIA: go = net == '+15V' and at(s, (.977, 69.75), (-.977, 69.75)) or net == 'GND' and at(s, (1.09, 67.975), (-1.09, 67.975), (.182, 71.03), (-.182, 71.03))
        elif net == '+15V': go = out and box(-2.45, 68.9, 2.45, 71.1) or inn and box(-1.1, 69.6, 1.1, 74.3)
        elif net == 'GND': go = out and box(-1.2, 67.9, 1.2, 68.1) or inn and box(-1.9, 67.9, 1.9, 71.1)
        elif inn and net == ch[lay] + 'VSET': go = box(-2.45, 67.8, 2.45, 68.9)
        elif inn and net == ch[lay] + 'OUT': go = box(-2.4, 69.7, 2.4, 74.3) and not (at(s, (-2.375 * m, 69.75)) and at(e, (-2.7 * m, 69.75))) and not (at(e, (-2.375 * m, 69.75)) and at(s, (-2.7 * m, 69.75)))
        elif lay == 'In4.Cu' and net == slow: go = box(-9, 60, 9, 77)
        elif lay == 'In4.Cu' and last in fast and box(-1, 59, 1, 75.3) and abs(Y(s) - Y(e)) > 10: go = True; runs[net] = (X(s), *sorted((Y(s), Y(e))))
        else: go = False
        if go: n[last, 'via' if t.Type() == VIA else lay] += 1; b.Delete(t)
        elif net == '+15V' and out and box(-4.7, 69.7, 4.7, 71.1): t.SetWidth(400000)          # the rest of the line to U#03, like -15 V beside it
    for z in list(b.Zones()):                                                     # teardrops of the tracks taken away
        if not z.IsTeardropArea(): continue
        c = z.GetBoundingBox().GetCenter(); net, lay = z.GetNetname(), L(z.GetLayer())
        if (net in ('+15V', 'GND') and abs(X(c)) < 2.2 and 67.7 < Y(c) < 71.4 or net == '+15V' and lay in ('In1.Cu', 'In6.Cu') and abs(X(c)) < 1 and 71 < Y(c) < 74.4 or lay in ('In1.Cu', 'In6.Cu') and (net == ch[lay] + 'VSET' and abs(X(c)) < 2.5 and 67.7 < Y(c) < 69 or net == ch[lay] + 'OUT' and abs(X(c)) < 2.36 and 69.6 < Y(c) < 74.4)
                or lay == 'In4.Cu' and net == slow and abs(X(c)) < 9 and 60 < Y(c) < 77): n[net.split('/')[-1], 'teardrop ' + lay] += 1; b.Delete(z)
    for ref, x, y in ((f'C{15 + k}09', 0, 69.24), (f'C{7 + k}09', 0, 69.24), (f'C{15 + k}11', -.51, 71.03), (f'C{7 + k}11', .51, 71.03)): b.FindFootprintByReference(ref).SetPosition(P(x, y))
    via('+15V', 0, 69.75); via('GND', 0, 68.73); via('GND', 0, 71.03); via('+15V', -1.02, 71.03, ('F.Cu', 'In1.Cu')); via('+15V', 1.02, 71.03, ('In6.Cu', 'B.Cu'))
    O, I = ('F.Cu', 'B.Cu'), ('In1.Cu', 'In6.Cu')
    both('+15V', O, [(0, 69.75), (2.375, 69.75)], .4); both('+15V', O, rnd([(0, 69.75), (-1.02, 69.75), (-1.02, 71.03)], .8), .4); both('+15V', O, [(-1.02, 71.03), (-1.918, 71.03)], .4)
    both('+15V', I, rnd([(-1.02, 71.03), (-.25, 71.8), (-.25, 74.243)], 1.), .2); both('OUT', I, arc_down((-2.375, 69.75), (-.75, 74.243)), .2)
    both('VSET', I, rnd([(1.082, 68.8), (.482, 68.2), (-2.025, 68.2), (-2.375, 67.85)], .4), .1)
    if k == 7: track(slow, 'In4.Cu', rnd([(5.999, 76.), (.389, 70.39), (-1.135, 70.39), (-7.025, 64.5)], .5), .12)
    if k == 2: track(slow, 'In4.Cu', rnd([(-3.475, 67.65), (-.735, 70.39), (2.515, 70.39), (8.025, 75.9)], .5), .12)
    for net, (x, y0, y1) in runs.items():                                         # a pair bows out and back: both lines get the same bends, so they stay equal
        left, right_line = 'TX7' in net, net.endswith('_N'); s = -.35 if left else .42; d = (Q if right_line == left else -Q) * .15; u, v = 67.68 - abs(s) / 2 + d, 72.08 - abs(s) / 2 - d; near = right_line != left
        track(net, 'In4.Cu', rnd([(x, y0), (x, u), (x + s, u + abs(s)), (x + s, v), (x, v + abs(s)), (x, y1)], [.35, .65, .65, .35] if near else [.65, .35, .35, .65]), .09)
    rects.append(f'{ax - 2.6:.3f},67.6,{ax + 2.6:.3f},74.6')
    if slow: slow_rects.append((slow.split('/')[-1], f'{ax - 9:.3f},60,{ax + 9:.3f},77'))
    print(k, dict(n), 'pairs', len(runs))
b.Save(sys.argv[2]); print('--in "' + ';'.join(rects) + '" +15V,VSET,OUT', *(f'--in "{r}" {m}' for m, r in slow_rects))
