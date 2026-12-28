# SB_SYNC under U501 on In1 had a 90 degree hook after the via of D510-K2 (28.12.2026, asked by the project manager).
# Now it goes round the via and straight on to its own via. Run on the board made with fb101_2812.py: unstep.py IN OUT LOG --hand hook_2812.py. Millimetres.
erase('1', 113.6, 34.25, 115.52, 36.27, 'SB_SYNC')
draw('SB_SYNC', '1', .1, 'SB_SYNC', [(113.607, 34.3), (114.169, 34.3), (114.45, 34.581), (114.45, 35.2), (115.5, 36.25)], (400000, 400000, 500000))
# the same kind of hook at two more vias, and a leftover of an old branch on C210
erase('1', 147.77, 46.14, 148.55, 47.08, 'SRR_RCK'); draw('SRR_RCK', '1', .1, 'SRR_RCK', [(147.775, 46.15), (148.375, 46.75), (148.375, 47.075)], (400000,))
erase('6', 117.57, 36.24, 119.73, 38.21, 'AVCC_B'); draw('AVCC_B', '6', .12, 'AVCC_B', [(117.575, 38), (117.975, 38), (119.725, 36.25)], (500000,))
erase('B', 97.05, 30.35, 97.70, 30.95, 'Net-(C210-Pad1)')
