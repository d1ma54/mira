# +18 V from contacts 122 and 123 to FB101 (28.12.2026, drawn by the project manager): both contacts meet in their via,
# one track leaves it straight up, then right, then up; every bend is an arc. Millimetres.
# Run on the board made with centre_all_2812.py: unstep.py IN OUT LOG --hand fb101_2812.py. edge_comb.py still draws the old exit: rerun this after it.
n = 'Net-(FB101-Pad1)'
erase('F', 131.6, 82.0, 134.8, 85.55, n); erase('F', 132.25, 84.9, 132.35, 87.6, n); erase('F', 134.7, 66.3, 134.8, 82.1, n)
draw('contact 123', 'F', .3, n, [(132.3, 87.5), (132.3, 85.2), (131.875, 85.2)], (300000,)); draw('contact 122', 'F', .3, n, [(131.75, 85.2), (131.875, 85.2)])
draw('+18V up', 'F', .3, n, [(131.875, 85.2), (131.875, 83.95), (132.475, 83.35), (134.15, 83.35), (134.75, 82.75), (134.75, 66.4)], (700000,) * 4)
