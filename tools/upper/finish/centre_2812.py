# Five vias that stood beside the axis of their track, put on it (28.12.2026, asked by the project manager).
# Run on the board made with straight_2812.py: unstep.py IN OUT LOG --hand centre_2812.py. Millimetres.
# ---- -15 V: the capacitor stands 0.2 mm beside the pin of the op amp, so the line turns before the via and goes straight through it into the capacitor
for l, m, x, v, c, far in (('F', 'B', 99.375, 99.225, 99.175, 101.599), ('B', 'F', 106.275, 106.425, 106.475, 104.051)):
    lo, hi = min(x, v, c) - .1, max(x, v, c) + .1
    erase(l, lo, 74.6, hi, 80.85, '-15V'); erase(m, lo, 74.6, hi, 78.35, '-15V'); erase(m, min(v, far) - .01, 78.25, max(v, far) + .01, 78.35, '-15V')
    via('-15V via on the axis', '-15V', v, 78.3, c, 78.3)
    draw('-15V to its capacitor', l, .3, '-15V', [(c, 78.3), (c, 80.79)])
    for q in (l, m): draw('-15V from the pin', q, .3, '-15V', [(x, 74.6825), (x, 75.7)]); smooth('-15V gentle S', q, .3, '-15V', (x, 75.7), (c, 77.7)); draw('-15V to the via', q, .3, '-15V', [(c, 77.7), (c, 78.3)])
    draw('-15V on', m, .3, '-15V', [(c, 78.3), (far, 78.3)])
# ---- SRL_RCK: the +3V3 line of the registers goes 0.05 mm down on both sides, over its whole length and towards the centres of its capacitors;
# seven vias and C135 below it make room, and the through vias of SRL_RCK come onto their line
shift('D418 via', 'Net-(D418-K1{slash}A2)', [('v', 47.95, 47.1, 0, .05), ('B', 50, 47.1, 0, .05)], 6)
shift('U403B-+ aside', 'Net-(U403B-+)', [('6', 64.61, 47, .04, 0), ('v', 64.61, 44.6, .04, 0), ('v', 64.61, 49.525, .04, 0)], 6)
n = 'Net-(U403A-+)'; erase('B', 64.2, 47.05, 65.85, 47.15, n); erase('1', 65.72, 46.99, 65.83, 47.11, n)
via('U403A-+ via', n, 65.825, 47.1, 65.83, 47.15); via('U403A-+ microvia', n, 64.225, 47.1, 64.275, 47.15)
draw('U403A-+ B', 'B', .16, n, [(64.275, 47.15), (65.83, 47.15)]); draw('U403A-+ In6', '6', .16, n, [(64.225, 47.1), (64.275, 47.15)]); erase('1', 65.05, 46.2, 66.5, 47.67, n); row('1', n, 'y', 47.65, 47.905, 65.07, 65.08); draw('U403A-+ In1', '1', .16, n, [(66.475, 46.25), (66.475, 46.505), (65.83, 47.15)]); draw('U403A-+ In1', '1', .16, n, [(65.83, 47.15), (65.075, 47.905)])
shift('SB_SYNC via', 'SB_SYNC', [('v', 113.95, 47.1, 0, .05)], 5)
for n, x in (('I_SLOW3', 56.8), ('SRR_RCK', 148.375), ('Net-(D423-K1{slash}A2)', 83.5)): shift(n + ' via', n, [('v', x, 47.05, 0, .025)], 4)
part_only('C135', 0, .005)
for l in 'FB': row(l, '+3V3', 'y', 46.65, 46.7, 22, 152)
row('1', '+3V3', 'y', 46.65, 46.7, 22, 152)
erase('F', 33.8, 46.1, 34.38, 46.72, '+3V3'); draw('+3V3 corner', 'F', .1, '+3V3', [(33.875, 46.15), (34.425, 46.7)])
for x in (36.425, 52.425): via('SRL_RCK via', 'SRL_RCK', x, 46.2, x, 46.25)
part('C263 aside', 'C263', .1, 0); via('SRL_RCK via', 'SRL_RCK', 70.425, 46.2, 70.475, 46.25); draw('SRL_RCK In6', '6', .1, 'SRL_RCK', [(70.425, 46.2), (70.475, 46.25)])
