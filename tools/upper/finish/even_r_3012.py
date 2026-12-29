#!/usr/bin/env python3
"""even_r_3012.py IN OUT : supplies of the range registers U220-U235 one even width (30.12.2026, rule of the project manager: 80 % of the smallest pad on the line).
The two +3V3 rails along the registers (front and back, 120 mm) and the drops to pins 10 and 16 were 0.1; the pins are 0.25 wide, so now 0.2 everywhere.
The rail went up by 0.025 and the vias that stood nearer than 0.2 step aside by the same 0.025 along their own lines. +2V8 and +3V3 on the inner layers there: 0.2 as well."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); V3, V2, G, F, B, I1, I6 = '+3V3', '+2V8', 'GND', 'F.Cu', 'B.Cu', 'In1.Cu', 'In6.Cu'; Y = 46.675
def go(net, *mv):
    """every end of the net (tracks, arcs, vias) at p goes to q"""
    for p, q in mv:
        n = 0
        for t in list(b.GetTracks()):
            if short(t.GetNetname()) != net: continue
            if t.Type() == VT:
                if near(P(t.GetPosition()), p, .004): t.SetPosition(V(q)); n += 1
                continue
            for g, s in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                if near(P(g()), p, .004): assert t.GetClass() != 'PCB_ARC', (net, p); s(V(q)); n += 1
        assert n, (net, p); mark(net, p, q)
        for t in list(b.GetTracks()):
            if short(t.GetNetname()) == net and t.Type() != VT and math.dist(P(t.GetStart()), P(t.GetEnd())) < .002: off(t)
# vias beside the rails
for n, x in (('DAC_B1', 91.375), ('DAC_B3', 92.175), ('DAC_B5', 89.38), ('DAC_A0', 83.025), ('DAC_A2', 82.225), ('DAC_A5', 84.825)): go(n, ((x, 46.275), (x, 46.25)))
UA, UB = 'Net-(U403A-+)', 'Net-(U503B-+)'
go('SRL_CLR_N', ((51.875, 46.275), (51.875, 46.25)), ((37.65, 46.275), (37.625, 46.25)))
go(UB, ((110.5, 46.273), (110.5, 46.25)), ((109.8, 46.973), (109.8, 46.95)), ((112.077, 46.273), (112.1, 46.25)))
A5 = 'Net-(U503A-+)'; cut(A5, 110.1, 45.4, 112.65, 47.8, I1); track(A5, I1, [(110.2, 45.865), (110.3, 45.765), (110.615, 45.765), (112.6, 47.75)], .16, (.1, .3)); track(A5, I1, [(110.615, 45.765), (110.815, 45.765), (111.15, 45.43)], .16, .2)
go('I_SLOW3', ((56.8, 47.075), (56.775, 47.1))); cut('I_SLOW3', 55.3, 47.0, 56.85, 48.35, F); track('I_SLOW3', F, [(55.35, 48.3), (56.55, 47.1), (56.775, 47.1)], .12, .3)
go('SRR_RCK', ((148.375, 47.075), (148.375, 47.1)), ((99.05, 46.275), (99.025, 46.25)), *(((x, 46.275), (x, 46.25)) for x in (105.225, 115.0, 117.825, 118.5, 121.175)), ((124.063, 46.275), (124.088, 46.25)))
go('Net-(D418-K1{slash}A2)', ((47.95, 47.15), (47.95, 47.175)), ((47.075, 46.275), (47.075, 46.3)), ((51.9, 47.15), (51.925, 47.175))); D8 = 'Net-(D418-K1{slash}A2)'; cut(D8, 51.4, 44.6, 51.95, 47.2, I6); track(D8, I6, [(51.434, 44.629), (51.925, 45.12), (51.925, 47.175)], .1, .2)
cut(UA, 66.3, 46.24, 66.5, 46.7, I1); cut(UA, 64.2, 47.05, 64.3, 47.2, I6)
go(UA, ((65.83, 47.15), (65.83, 47.175)), ((65.075, 47.905), (65.075, 47.93)), ((64.275, 47.15), (64.225, 47.175)), ((79.525, 46.2), (79.525, 46.175)), ((79.575, 46.2), (79.55, 46.175)), ((77.625, 46.2), (77.65, 46.175)))
track(UA, I6, [(64.225, 47.1), (64.225, 47.175)], .16); wipe(UA, 65.8, 46.6, 66.4, 47.2, (I1,), False); track(UA, I1, [(66.475, 46.25), (66.475, 46.53), (65.83, 47.175)], .16, .5)
novia(UA, (47.475, 45.9), (44.575, 45.9)); cut(UA, 44.5, 45.85, 47.5, 45.95, F); cut(UA, 47.4, 45.8, 48.6, 47.05, I1); [micro(UA, (x, 45.875), True) for x in (44.575, 47.45)]; track(UA, F, [(44.575, 45.875), (47.45, 45.875)], .16); track(UA, I1, [(47.45, 45.875), (48.575, 47.0)], .16)
go('SRR_CLR_N', ((118.225, 45.9), (118.225, 45.875)), ((118.9, 45.225), (118.9, 45.2)))
go('I_SLOW0', ((38.4, 45.9), (38.4, 45.875)), ((43.326, 45.9), (43.326, 45.875)))
go('SB_SYNC', ((113.95, 47.15), (113.95, 47.175)))
go('Net-(D423-K1{slash}A2)', ((83.5, 47.075), (83.5, 47.1)), ((84.525, 47.075), (84.55, 47.1)), ((83.5, 46.2), (83.5, 46.16)), ((82.2, 44.9), (82.24, 44.9)))
C = 'SRL_CLR_N'; cut(C, 84.3, 45.55, 86.35, 46.25, I6); novia(C, (86.325, 46.2)); fvia(C, (86.325, 46.175), .4); track(C, I6, [(84.375, 45.6), (85.75, 45.6), (86.325, 46.175)], .1)
# clock of the left chain: its two through vias leave the row, D410 makes room on In6
D = 'Net-(D410-K1{slash}A2)'; cut(D, 35.4, 44.4, 36.7, 50.9, I6); track(D, I6, [(36.65, 44.5), (36.65, 45.05), (35.5, 46.2), (35.5, 50.825)], .1, .2)
K = 'SRL_RCK'
for x in (36.425, 52.425): novia(K, (x, 46.25)); go(K, ((x, 46.2), (x, 45.96))); fvia(K, (x, 45.96), .4); track(K, B, [(x, 46.25), (x, 45.96)], .1)
# C135
wipe(V2, 34.9, 47.0, 35.5, 47.3, (B,), False); wipe(G, 36.0, 47.1, 36.95, 48.4, (B,), False); go(V2, ((34.975, 47.15), (34.975, 47.175))); shift('C135', 0, .025)
track(V2, B, [(34.975, 47.175), 'C135.1'], .32); track(G, B, ['C135.2', (36.9, 47.175), (36.9, 48.35)], .2, .4)
# rails
novia(V3, (103.65, 46.7)); wipe(V3, 34.3, 46.6, 150.6, 48.4, (F,), False); wipe(V3, 23.0, 46.6, 139.3, 48.4, (B,), False)
track(V3, F, ['U228.16', (at('U228.16')[0], Y), (150.5, Y)], .2, .2); track(V3, B, [(23.15, Y), (at('U227.16')[0], Y), 'U227.16'], .2, .2)
shiftx = {'U225': 107.2, 'U220': 27.2, 'U233': 114.45}
for k in range(220, 236):
    u = 'U%d' % k; l = B if fp(u).IsFlipped() else F
    for n in ('10', '16'):
        if (u, n) in (('U228', '16'), ('U227', '16')): continue
        x, y = at(u + '.' + n); x = shiftx.get(u, x) if n == '16' else x; track(V3, l, [(x, Y), (x, y)], .2)
for v in list(b.GetTracks()):
    if v.Type() == VT and short(v.GetNetname()) == V3 and v.GetViaType() != pcbnew.VIATYPE_MICROVIA and near(P(v.GetPosition()), (P(v.GetPosition())[0], 46.9), .01):
        x = P(v.GetPosition())[0]; [track(V3, l, [(x, Y), (x, 46.9)], .2) for l in (F, B)]
# +3V3 of the generator on In1
wipe(V3, 97.4, 39.8, 103.7, 46.8, (I1,), False); micro(V3, (103.65, Y), True)
track(V3, I1, [(97.5, 39.9), (97.85, 39.9), (102.15, 44.2), (102.55, 44.2), (103.65, 45.3), (103.65, Y)], .2, (.3, .3, .3, .3))
# +2V8 of the comparators
S = 'I_SLOW15'; cut(S, 125.8, 42.8, 126.2, 48.9, I1); cut(S, 126.0, 48.7, 126.9, 51.9, F); novia(S, (126.1, 48.8)); micro(S, (125.85, 48.8), True); track(S, I1, [(125.85, 42.9), (125.85, 48.8)], .12); track(S, F, [(125.85, 48.8), (126.1, 49.05), (126.1, 51.1), (126.85, 51.85)], .12, .3)
cut(V2, 124.3, 47.3, 126.5, 51.5, I1); track(V2, I1, [(126.478, 47.35), (126.478, 51.155), (126.158, 51.475), (124.362, 51.475)], .2, .3)
wipe(V2, 126.8, 42.7, 129.45, 48.8, (I6,), False); track(V2, I6, [(129.425, 42.85), (129.325, 42.75), (128.65, 42.75), (128.28, 43.12), (128.28, 43.995), (127.925, 44.35), (127.925, 47.7), (126.8565, 48.7685)], .2, (0, .2, .2, .2, .2, .3))
wipe(V2, 46.3, 47.3, 49.3, 51.5, (I6,), False); track(V2, I6, [(46.388, 47.35), (46.388, 48.3), (47.9, 49.812), (47.9, 51.0), (48.375, 51.475), (49.288, 51.475)], .2, .3)
done(sys.argv[2])
