#!/usr/bin/env python3
"""clamp_2912.py IN OUT : the clamp diodes D411 ... D517 at y 32.99 on the back (29.12.2026). The K2 rail went in scallops from pad to pad and once over the top because the ground of D424 stood in its way:
now one straight rail under the row with a straight stub to every pad, and the grounds of the row on one straight rail above it."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from lay import *
b = load(sys.argv[1]); B = ('B.Cu',); G = 'GND'
def row(net, x0, x1, k2, g, yg):
    nodrops(x0 - 1, 31.6, x1 + 2, 34.2); wipe(net, x0 - .1, 32.2, x1 + .1, 33.8, B, False); y = 33.705
    track(net, 'B.Cu', [(k2[0], 32.987), (k2[0], y), (k2[-1], y), (k2[-1], 32.987)], .1, .25)
    for x in k2[1:-1]: track(net, 'B.Cu', [(x, 32.987), (x, y)], .1)
row(short('Net-(D410-K2)'), 44.8, 54.6, [44.8, 47.25, 49.7, 52.15, 54.6], None, None)
row(short('Net-(D510-K2)'), 116.55, 126.35, [116.55, 119.0, 121.45, 123.9, 126.35], None, None)
# grounds above the row
y = 32.26
wipe(G, 46.05, 31.7, 48.6, 33.0, B, False); wipe(G, 53.4, 31.7, 55.97, 33.0, B, False); wipe(G, 50.3, 32.9, 51.05, 34.65, B, False); wipe(G, 55.8, 31.5, 56.2, 32.0, B, False)
track(G, 'B.Cu', [(46.1, 32.987), (46.1, 30.0)], .1); track(G, 'B.Cu', [(46.1, y), (55.9, y)], .1)
for x in (48.55, 51.0, 53.45): track(G, 'B.Cu', [(x, 32.987), (x, y)], .1)
track(G, 'B.Cu', [(55.9, 32.987), (55.9, 31.6), (56.175, 31.6)], .1, .2)
wipe(G, 117.8, 31.7, 120.4, 33.0, B, False); wipe(G, 122.7, 31.7, 125.3, 33.0, B, False)
track(G, 'B.Cu', [(117.85, 32.987), (117.85, 30.15)], .1); track(G, 'B.Cu', [(125.2, 32.987), (125.2, 30.0)], .1)
track(G, 'B.Cu', [(117.85, y), (120.3, y), (120.3, 32.987)], .1, .25); track(G, 'B.Cu', [(127.65, y), (122.75, y), (122.75, 32.987)], .1, .25)      # the line of D517 to its micro via passes between
done(sys.argv[2])
