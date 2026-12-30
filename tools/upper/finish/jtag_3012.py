#!/usr/bin/env python3
"""jtag_3012.py IN OUT : JTAG lines strictly at right angles (asked by the project manager 30.12.2026): from the centre of each contact of J201 straight
down, then right, then down to the ball. R201 and R203 change places: CFG_1 then runs straight down to its ball and TDO passes beside it without a
sidestep; RESET_N, INITN, DONE at right angles too. Then: drops_silk.py with OUT.args, zone fill, DRC."""
import sys; sys.path.insert(0, '/home/dima54/Projects/mira-afe/tools/upper/finish')
import lay; from lay import *
b = load(sys.argv[1]); J = lambda s: 'Net-(J201-%s)' % s; C = lambda s: 'Net-(U201G-%s)' % s; F, I1 = 'F.Cu', 'In1.Cu'
WHOLE = {J('TCK'): (F, I1), J('TMS'): (F,), J('TDI'): (F,), J('TDO'): (I1,), 'RESET_N': (F,), C('INITN'): (F,), C('DONE'): (I1,), C('CFG_1'): (I1,)}
old = [at('R201.2'), at('R203.2')]
for t in list(b.GetTracks()):
    n = short(t.GetNetname()); v = t.Type() == VT
    if n not in WHOLE: continue
    if (not v and L(t.GetLayer()) in WHOLE[n]) or (v and (n == J('TCK') or (n in (C('CFG_1'), C('INITN')) and any(math.dist(P(t.GetPosition()), q) < .05 for q in old)))): off(t)
y = P(fp('R201').GetPosition())[1]; place('R201', 85.625, y); place('R203', 84.8875, y)
for r, n in (('R201', 'CFG_1'), ('R203', 'INITN')): fvia(C(n), at(r + '.2'), .4)
track(C('CFG_1'), I1, ['R201.2', 'U201.P10'], .1)
track(C('DONE'), I1, ['R204.2', (at('R204.2')[0], 33.4), 'U201.P9'], .1, .15)
track(C('INITN'), F, ['R203.2', (84.8875, 29.05), (86.425, 29.05), 'U201.T9'], .1, (.25, .4))
track('RESET_N', F, ['R202.2', (84.15, 29.4), (86.025, 29.4), (86.025, 32.6), 'U201.R9'], .1, (.4, .4, .15))
track(J('TMS'), F, ['J201.6', (77.25, 29.75), (84.825, 29.75), 'U201.T11'], .1, .8)
track(J('TDI'), F, ['J201.5', (75.98, 30.15), (84.495, 30.15), (84.495, 32.6), 'U201.R11'], .1, (.8, .8, .15))
Q = (85.225, 31.4); micro(J('TCK'), Q, True); track(J('TCK'), I1, ['J201.3', (73.44, 29.5), (85.225, 29.5), Q], .1, .8); track(J('TCK'), F, [Q, (85.225, 31.8), 'U201.T10'], .1, .15)
track(J('TDO'), I1, ['J201.4', (74.71, 26.1), (86.075, 26.1), (86.075, 35.0), 'U201.M10'], .1, (.7, .8, .15))
done(sys.argv[2])
