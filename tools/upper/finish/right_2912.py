#!/usr/bin/env python3
"""right_2912.py IN OUT : the corner of U106, U107 and the +3.3 V entry (29.12.2026, asked by the project manager: the walk "Power" without loose ends).
Every ground pad of the filters has its via in the middle; the pads of F and B lie on each other and share it. The clock and the clear line that ran under these pads moved to In1 y = 42.4 / 41.95,
D523 lost two microvias. C162 stands at the ADJ pin before R131 (LM337 data sheet), under C154. The copper at the tab of U107 is twice as large."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *; import lay
b = load(sys.argv[1]); IN = ('In1.Cu', 'In6.Cu'); D5 = 'Net-(D%s-K1{slash}A2)'; K1, K2 = 'Net-(FB101-Pad1)', 'Net-(FB102-Pad1)'; A7 = 'Net-(U107-ADJ)'; Y = 44.18; XP, XN, XR = 152.6, 143.655, 144.35
wadj = next(mm(t.GetWidth()) for t in b.GetTracks() if short(t.GetNetname()) == A7 and t.Type() != VT)
wipe('GND', 140.4, 28.4, 152.6, 45, ('F.Cu', 'B.Cu')); wipe('GND', 130, 24, 135.6, 26.6, ('F.Cu',)); wipe('+15V', 149.7, 36, 153, 46.1, ('F.Cu',)); wipe('+15V', 145.4, 38.5, 145.7, 40, ('F.Cu',), False)
wipe('-15V', 145, 44, 151.8, 47.7); wipe('Net-(C155-Pad1)', 143, 41, 147, 44.5); wipe('Net-(C165-Pad1)', 149, 42, 153, 43.5); wipe(A7, 148.45, 37.4, 152.6, 37.9); wipe('+3V3', 128.9, 28, 130.9, 28.1, ('F.Cu',)); wipe('Net-(FB104-Pad1)', 139.5, 28, 140.7, 28.1); area('Net-(FB104-Pad1)', 'F.Cu', (140, 28.05), None)
[off(t) for t in list(b.GetTracks()) if short(t.GetNetname()) in ('-15V', '+15V', A7) and t.Type() != VT and L(t.GetLayer()) in ('F.Cu', 'B.Cu') and any(near(P(q), at(p), .3) for q in (t.GetStart(), t.GetEnd()) for p in (('C162.1',) if short(t.GetNetname()) == A7 else ('R122.1', 'D105.1', 'R132.1')))]
# parts
pin('R122', '1', (XR, 39.8)); pin('C155', '1', (XR, 43.4)); put('D105', '1', (XP, 40.15), 'L'); put('C153', '1', (XP, 42.6), 'L')
pin('R130', '1', (XN, 39.65)); pin('C164', '1', (XN, 40.85)); pin('C163', '1', (145.33, Y)); pin('D106', '2', (147.725, Y)); put('R132', '1', (149.65, Y), 'R'); X = at('R132.2')[0]; put('C165', '1', (X, 42.55), 'U'); pin('C162', '1', (150.25, 37.63)); pin('R131', '1', (151.75, 37.63))
# supplies
track('+15V', 'F.Cu', [(XR, 38.0), 'R122.1'], .64); track('+15V', 'F.Cu', ['C154.1', (XP, 37.63), 'D105.1'], .43, [1.0]); track('+15V', 'F.Cu', ['D105.1', 'C153.1'], .43); fvia('+15V', at('C153.1'), .4); track('Net-(C155-Pad1)', 'F.Cu', ['R122.2', 'C155.1'], .64)
wipe('-15V', 143, 37.5, 145.6, 44.3); track('-15V', 'B.Cu', [(XN, 37.63), 'C164.1'], .43); track('-15V', 'B.Cu', ['C164.1', (XN, Y), 'C163.1'], .43, [1.0])
wipe(A7, 145.3, 37.5, 148.5, 39.8); track(A7, 'B.Cu', ['U107.1', (148.4, 39.65), 'R130.2'], .43, [1.0])
for p in (('C163.1', 'D106.2'), ('D106.2', 'R132.1')): track('-15V', 'B.Cu', p, .43)
fvia('-15V', at('R132.1')); track('Net-(C165-Pad1)', 'B.Cu', ['R132.2', 'C165.1'], .64); track(A7, 'B.Cu', ['U107.1', 'C162.1'], .43); track(A7, 'B.Cu', ['C162.1', 'R131.1'], .43)
for p in ('C108.1', 'C107.1'): fvia('+3V3', at(p))
fvia('Net-(FB104-Pad1)', at('FB104.1'))
area('Net-(D102-A)', 'B.Cu', (146, 35), box(142.9, 24.2, 149.6, 36.3))
area('-15V', 'In3.Cu', (151.2, 60), [(20.15, 66.3), (150.65, 66.3), (150.65, 58.2), (149.1, 58.2), (149.1, 43.6), (151.5, 43.6), (151.5, 44.65), (151.75, 44.9), (151.75, 69.17), (23.05, 69.17), (23.05, 75.0), (149.0, 75.0), (149.0, 79.6), (23.05, 79.6), (23.05, 82.25), (149.0, 82.25), (149.0, 84.3), (20.15, 84.3)])
area('+15V', 'In3.Cu', (152.8, 60), [(24.6, 69.38), (152.0, 69.38), (152.0, 44.9), (151.75, 44.65), (151.75, 42.1), (153.5, 42.1), (153.5, 81.95), (24.6, 81.95), (24.6, 79.9), (150.6, 79.9), (150.6, 74.0), (24.6, 74.0)])
# +18 V: microvia in the pad of the bead; -18 V: the via cannot stand in the pad (FB101 lies on the other side), it stands right beside it
wipe(K1, 137, 43.8, 138.3, 44.8); [t.SetEnd(V((137.1, 46.0))) if P(t.GetEnd())[1] < 45 else t.SetStart(V((137.1, 46.0))) for t in b.GetTracks() if short(t.GetNetname()) == K1 and t.Type() != VT and L(t.GetLayer()) == 'In1.Cu' and any(near(P(q), (137.1, 44.7)) for q in (t.GetStart(), t.GetEnd()))]
micro(K1, at('FB101.1'), True); track(K1, 'In1.Cu', ['FB101.1', (138.23, 44.7), (137.1, 45.83), (137.1, 46.0)], .35, [.4, .4] if 0 else [.2, .2])
novia(K2, (140.55, 43.885)); wipe(K2, 138, 43.8, 140.6, 43.95); q = (140.35, 43.885); fvia(K2, q); track(K2, 'B.Cu', ['FB102.1', q], .48); wipe(K2, 134.8, 43.8, 140.6, 84.6, ('In4.Cu',), False); track(K2, 'In4.Cu', [q, (140.35, 54.45), (134.9, 59.9), (134.9, 84.476)], .33, [2.0, .3])
# inner lines out of the way of the ground vias
c = 'DAC_CLK15'; novia(c, (146.95, 42.9)); wipe(c, 146.7, 40.9, 147, 43, ('In6.Cu',)); wipe(c, 146.9, 42.8, 147, 44.7, ('In1.Cu',)); wipe(c, 109.8, 40.9, 146.9, 41.1, ('In6.Cu',), False); fvia(c, (140.25, 42.4), .4)
track(c, 'In6.Cu', [(109.881, 41.0), (140.25, 41.0), (140.25, 42.4)], .1, [.3]); track(c, 'In1.Cu', [(140.25, 42.4), (146.95, 42.4), (146.95, 44.6)], .1, [.5])
c = 'SRR_CLR_N'; wipe(c, 136, 42.3, 149.3, 47.6, ('In1.Cu',), False); track(c, 'In1.Cu', [(136.075, 44.65), (136.075, 41.95), (148.85, 41.95), (148.85, 44.6), (149.275, 45.025), (149.275, 47.55)], .1, [.5, .5, .3, .3])
c = D5 % 523; novia(c, (142.1, 40.55), (142.4, 41.5)); wipe(c, 142, 40.5, 142.5, 41.6, ('B.Cu',)); wipe(c, 129.3, 40.5, 145.6, 42.4, ('In6.Cu',), False); track(c, 'In6.Cu', [(129.357, 40.55), (140.62, 40.55), (142.42, 42.35), (145.593, 42.35)], .2, [.5, .5])
c = D5 % 522; wipe(c, 129, 37.2, 149.3, 49.8, ('In6.Cu',), False); track(c, 'In6.Cu', [(129.1, 37.3), (150.2, 37.3), (150.2, 47.55), (148.05, 49.7), (148.05, 50.275)], .1, [1.5])
# ground
for q in ('C101.2', 'C102.2', 'C150.2', 'D101.2', 'C151.2', 'C152.2', 'R121.2', 'R131.2', 'C155.2', 'D105.2', 'C153.2', 'C163.2', 'D106.1', 'C165.2', 'C107.2', 'C108.2', 'D104.2'): fvia('GND', at(q))
fvia('GND', at('C154.2')); fvia('GND', at('C164.2'), .4)
nodrops(129.5, 23.4, 153.5, 47); done(sys.argv[2])
