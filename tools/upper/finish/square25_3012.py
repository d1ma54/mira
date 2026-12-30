#!/usr/bin/env python3
"""square25_3012.py IN OUT : clean 2.5 V of the FPGA (FB201, C210 -> U201 L7, G11) in straight lines (30.12.2026, asked by the project manager: "more square").
One trunk down from C210, a T with both corners round, two branches down with 90-degree turns R 0.5 instead of two long 45-degree runs. The left branch goes round
the through via of PA_SDOA (81.325, 38.55) in one step. 45 degrees stay only for the last 0.7 mm at C212: the via at (88.025, 35.0) stands over the pad.
Then: drops_silk.py with OUT.args, zone fill, DRC."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lay; from lay import *
b = load(sys.argv[1]); N, B, W = 'Net-(C210-Pad1)', 'B.Cu', .32
for t in list(b.GetTracks()):
    if t.GetNetname() == N and t.Type() != VT and max(t.GetStart().y, t.GetEnd().y) > 27.2e6: off(t)
X, Y, XL, XR, r = 82.86, 30.2, 81.45, 86.2, .5                                  # trunk, bar of the T, the two branches, corner of the T
track(N, B, [(X, 25.94), (X, Y - r)], W); track(N, B, [(X, Y - r), (X, Y)], W)
for s, pts, R in ((-1, [(XL, Y), (XL, 37.1), (83.14, 37.1), (83.14, 39.0), 'C211.1'], [.5] * 4), (1, [(XR, Y), (XR, 35.1), (87.325, 35.1), 'C212.1'], [.5] * 3)):
    track(N, B, [(X, Y), (X + s * r, Y)], W); track(N, B, [(X + s * r, Y), *pts], W, R)
    o = pcbnew.PCB_ARC(b); k = r * (1 - .5 ** .5); o.SetStart(V((X, Y - r))); o.SetMid(V((X + s * k, Y - k))); o.SetEnd(V((X + s * r, Y))); o.SetWidth(round(W * 1e6)); o.SetLayer(pcbnew.B_Cu); o.SetNet(netof(N)); b.Add(o)
done(sys.argv[2])
