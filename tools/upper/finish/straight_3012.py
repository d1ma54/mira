#!/usr/bin/env python3
"""straight_3012.py IN OUT : supplies of walk 1 without long slanted runs, 90-degree turns with arcs; 2.5 V under the FPGA as an area (30.12.2026, asked by the project manager)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); F, B, I1, I3, I4, I6 = 'F.Cu', 'B.Cu', 'In1.Cu', 'In3.Cu', 'In4.Cu', 'In6.Cu'
# ---- -18 V from the slot to FB102: RESET_N goes round the corner in front of it
cut('RESET_N', 124.4, 43, 139.8, 68.5, I4); track('RESET_N', I4, [(139.725, 43.05), (139.725, 52.9), (134.2, 52.9), (134.2, 58.725), (124.525, 68.4)], .16, (.6, .6, .5))
N = 'Net-(FB102-Pad1)'; cut(N, 134, 43, 141, 86, I4); track(N, I4, [(140.35, 43.885), (140.35, 53.5), (134.825, 53.5), (134.825, 85.2), (134.425, 85.2)], .4, (1.2, 1.2, .3))
# ---- +18 V from the slot to FB101
N = 'Net-(FB101-Pad1)'; cut(N, 134, 43, 139, 67, I1); track(N, I1, [(138.23, 43.885), (138.23, 45.2), (137.1, 45.2), (137.1, 65.4), (134.75, 65.4), (134.75, 66.4)], .35, (.55, .55, 1, .9))
# ---- 1.8 V: sense line of the divider R114
cut('+1V8', 31.2, 34.9, 33.8, 43, B); track('+1V8', B, ['R114.1', (33.7, 34.95), (33.7, 41.6), (31.785, 41.6), (31.785, 42.8)], .32, (1, .9, .6))
# ---- 2.5 V from U103 to the FPGA
cut('+2V5', 40.5, 28.7, 80.2, 31.9, I4); track('+2V5', I4, [(40.5957, 31.78), (53.6, 31.78), (53.6, 30.1), (65.5, 30.1), (65.5, 28.85), (80.0922, 28.85)], .32, (.8, .8, .6, .6))
# ---- 2.5 V behind FB201 to C211 and to C210's second line
N = 'Net-(C210-Pad1)'
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == N and t.Type() != VT and L(t.GetLayer()) == B:
        p, q = P(t.GetStart()), P(t.GetEnd())
        if max(p[1], q[1]) > 29.8 and max(p[0], q[0]) < 84.9: off(t)
track(N, B, [(83.1, 25.74), (83.1, 30.9), (81.5, 30.9), (81.5, 36.3), (83.9, 36.3), (83.9, 39.0), (84.825, 39.0)], .32, (.75, .75, .9, .9, .8))
cut(N, 85.2, 29.6, 86.3, 34.5, B); track(N, B, [(85.3, 29.7), (85.3, 32.9), (86.22, 32.9), (86.22, 34.4757)], .32, .45)
# ---- 2.8 V of U502
cut('+2V8', 129.7, 34.7, 133.9, 42.8, B); track('+2V8', B, [(133.84, 34.7271), (133.84, 39.3), (131.4, 39.3), (131.4, 42.75), (129.75, 42.75)], .32, .8)
# ---- 2.8 V of the scope drivers on the back, eight times the same
for k in range(8):
    x = 30.3875 + 16 * k; ends = lambda t: (P(t.GetStart()), P(t.GetEnd()))
    c = [t for t in b.GetTracks() if t.Type() != VT and short(t.GetNetname()) == '+2V8' and L(t.GetLayer()) == I6 and all(x - .1 <= q[0] <= x + 3 for q in ends(t)) and max(q[1] for q in ends(t)) > 47.6]
    pts = [q for t in c for q in ends(t)]; e = max(pts, key=lambda q: q[0] + q[1]); s = min((q for q in pts if q[0] < x + .15), key=lambda q: q[1]); [off(t) for t in c]
    if k == 1: track('+2V8', I6, [s, (s[0], 50.4), (48.4, 50.4), (48.4, e[1]), e], .2, .5)                                # the clamp line D414 is in the way below
    elif k == 6: X = 127.925; Y = 47.5757; track('+2V8', I6, [(X, Y), (X, e[1]), e], .2, .8); track('+2V8', I6, [s, (s[0], 49.9), (X, 49.9)], .2, .8); [track('+2V8', I6, [(X, 49.9 + d), (X, 49.9), (X - .5, 49.9)], .2, .5) for d in (-.5, .5)]      # the line of U502 goes straight down, the area joins it
    else: track('+2V8', I6, [s, (s[0], e[1]), e], .2, .8)
# ---- 3.3 V of the generator: two doubled stubs at the microvia
cut('+3V3', 97.4, 39.7, 103.7, 46.7, I1); track('+3V3', I1, [(97.5, 39.78), (97.73, 39.78), (102.15, 44.2), (102.55, 44.2), (103.65, 45.3), (103.65, 46.675)], .2, .3)
# ---- 3.3 V into the FPGA
cut('+3V3', 75.8, 35, 84.9, 37.5, I6); track('+3V3', I6, [(75.83, 35.05), (75.83, 35.86), (83.6, 35.86), (83.6, 37.4), (84.825, 37.4)], .2, (.4, .75, .75))
# ---- 3.3 V pin 34 of U302: 0.1 -> 0.2
for t in b.GetTracks():
    if short(t.GetNetname()) == '+3V3' and near(P(t.GetStart()), (118.825, 32.45)) and near(P(t.GetEnd()), (116.525, 30.15)): t.SetWidth(200000); mark('+3V3', P(t.GetStart()), P(t.GetEnd()))
# ---- 2.5 V to the ball J7 and C215, C217: an area on In6 instead of 0.1 mm on In3
cut('+2V5', 84.7, 36.5, 88.1, 37.5, I3); z = pcbnew.ZONE(b); z.SetLayer(b.GetLayerID(I6)); z.SetNet(netof('+2V5')); z.SetZoneName('+2V5 balls'); o = z.Outline(); o.NewOutline()
for q in ((84.45, 35.2), (86.3, 34.35), (89.0, 34.0), (89.7, 34.9), (89.7, 39.65), (84.45, 39.65)): o.Append(V(q))
z.SetLocalClearance(150000); z.SetMinThickness(100000); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetAssignedPriority(21); z.SetCornerSmoothingType(pcbnew.ZONE_SETTINGS.CORNER_SMOOTHING_FILLET); z.SetCornerRadius(300000); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
done(sys.argv[2])
