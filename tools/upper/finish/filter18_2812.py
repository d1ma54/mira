# +18 V input filter on the front: FB101, D101, C101, C102, C150...C153 (28.12.2026). The project manager drew the left side, this finishes it.
# One wide ground bar through the middles of the pads, like the supply bar on the left; three ground vias in one column instead of five scattered ones.
# Run on the board saved after hook_2812.py with the manager's own edit: unstep.py IN OUT LOG --hand filter18_2812.py. Millimetres.
n = 'GND'; X = 142.1
for x, y, ny in ((140.125, 35.65, 35.64), (142.225, 38.05, 38.05), (141.575, 42.05, 42.14)):      # by the pad levels of C101, C102, C152
    o = at('v', x, y, n); take(o); o.SetWidth(500000); o.SetDrill(300000); put(o); via('via %g' % ny, n, x, y, X, ny)
for x, y in ((140.225, 39.5), (142.125, 39.45)):      # C150 and C160 get their ground from the bars
    o = at('v', x, y, n); area.append((n, x, y)); take(o); b.Remove(o); KEEP.append(o)
erase('F', 138.7, 33.1, 142.3, 43.9, n)
smooth('D101 ground', 'F', .5, n, (141.53, 33.23), (141.18, 35.64))      # its pad stands 0.35 aside: a gentle S from middle to middle
draw('ground bar', 'F', .5, n, [(141.18, 35.64), (141.18, 43.82)])
for y in (35.64, 38.05): draw('to via %g' % y, 'F', .5, n, [(141.18, y), (X, y)])
draw('C152', 'F', .4, n, [(140.81, 42.14), (X, 42.14)])
draw('C151', 'F', .3, n, [(138.845, 42.14), (138.845, 41.9), (140.285, 40.46), (141.18, 40.46)], (400000, 400000))
# the back: only the pads that used the removed via
erase('B', 138.4, 35.6, 142.3, 42.25, n); draw('ground bar, back', 'B', .5, n, [(141.18, 35.64), (141.18, 40.46)])
for y in (35.64, 38.05): draw('to via %g, back' % y, 'B', .5, n, [(141.18, y), (X, y)])
draw('C164', 'B', .3, n, [(140.48, 42.14), (141.18, 41.44), (141.18, 40.46)], (400000,)); draw('C161', 'B', .16, n, [(138.425, 42.21), (138.425, 42.175), (140.14, 40.46), (141.18, 40.46)], (60000, 400000))
# ---- +18 V: the manager's track, its bar in one width, ends in the middles of the pads
n = 'Net-(FB101-Pad1)'; erase('F', 137.05, 31.2, 138.15, 31.8, n); erase('F', 137.05, 31.7, 137.15, 44.75, n); draw('+18V in', 'F', .3, n, [(138.097, 31.24), (137.1, 31.24), (137.1, 44.7)], (500000,))
n = 'Net-(D101-K)'; erase('F', 137.7, 31.2, 148.45, 42.2, n)
draw('FB101 to D101', 'F', .3, n, [(139.673, 31.24), (139.673, 33.23), (138.23, 33.23)], (800000,)); draw('+18V bar', 'F', .5, n, [(138.23, 33.23), (138.23, 40.46)])
smooth('C151 +18V', 'F', .3, n, (138.23, 40.46), (137.825, 42.14))
draw('+18V to U106', 'F', .3, n, [(139.673, 31.24), (141.505, 31.24), (148.395, 38.13)], (800000,))
