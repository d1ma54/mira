# C151 and C152 under the +18 V filter stand on the two bars (28.12.2026, asked by the project manager): C151.1 under C150.1, C152.2 under C150.2.
# Run on the board made with filter18_2812.py: unstep.py IN OUT LOG --hand c151_2812.py. Millimetres.
n = 'GND'; A = 'Net-(U106-ADJ)'; P18 = 'Net-(D101-K)'
erase('F', 141.17, 35.6, 141.19, 43.9, n); draw('ground bar', 'F', .5, n, [(141.18, 35.64), (141.18, 40.46)]); erase('F', 138.8, 40.41, 142.15, 43.9, n); erase('F', 137.7, 40.4, 138.3, 42.2, P18); erase('1', 139.75, 40.95, 143.25, 42.2, A)
part_only('C151', .405, 0); part_only('C152', .37, 0)
via('C152 ADJ', A, 139.8, 42.15, 140.16, 42.14); draw('C152 ADJ', '1', .21, A, [(143.2, 41), (141.3, 41), (140.16, 42.14)], (500000,))
draw('C151 +18V', 'F', .4, P18, [(138.23, 40.46), (138.23, 42.14)])
draw('ground bar', 'F', .4, n, [(141.18, 40.46), (141.18, 43.82)]); draw('C152 to via', 'F', .4, n, [(141.18, 42.14), (142.1, 42.14)])
draw('C151 ground', 'F', .3, n, [(139.25, 42.14), (139.25, 41.75), (140.54, 40.46), (141.18, 40.46)], (500000, 500000))
