# U106 adjust to R120 in the same S as U107 on the back, +18 V in the middle between the tab and the pins of U106 (28.12.2026).
# The drawing of the project manager was an example, not the final course. Run on the board made with straight_supply_2812.py. Millimetres.
A6 = 'Net-(U106-ADJ)'; P18 = 'Net-(D101-K)'; W = tuple(range(1500000, 100000, -100000))
erase('F', 143.7, 38.1, 145.0, 40.4, A6); erase('F', 139.7, 31.2, 148.5, 38.2, P18)
draw('U106 R120', 'F', .3, A6, [(143.795, 38.13), (143.795, 39.48), (144.875, 39.48), (144.875, 40.305)], W)
draw('+18V to U106', 'F', .3, P18, [(139.673, 31.24), (143.32, 31.24), (143.32, 34.98), (148.395, 34.98), (148.395, 38.13)], W)
