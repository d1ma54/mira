#!/usr/bin/env python3
"""reset_3012.py IN OUT : RESET_N on In4 in one even line (asked by the project manager 30.12.2026): one short turn at the slot contact, straight up, one long 45 degree run,
one bend under the pins of U501, one level over the FPGA. Only In4 of this net changes. Then: drops_silk.py with OUT.args, zone fill, DRC."""
import sys; sys.path.insert(0, '/home/dima54/Projects/mira-afe/tools/upper/finish')
import lay; from lay import *
b = load(sys.argv[1]); N, I4 = 'RESET_N', 'In4.Cu'
for t in list(b.GetTracks()):
    if short(t.GetNetname()) == N and t.Type() != VT and L(t.GetLayer()) == I4: off(t)
track(N, I4, ['R202.2', (84.15, 28.25), (85.05, 27.35), (93.0243, 27.35), (106.5243, 40.85), (110.6743, 40.85), (111.8, 41.9757), (111.8, 44.3), (122.7875, 55.2875), (122.7875, 81.4), (124.65, 83.2625), (124.65, 85.0)], .1, (.4,) + (.8,) * 9)
done(sys.argv[2])
