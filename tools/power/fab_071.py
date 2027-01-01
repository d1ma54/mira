#!/usr/bin/env python3
"""fab_071.py IN.kicad_pcb OUT.kicad_pcb : as fab_070.py, with the notes for the factory of Power 0.7.1: layer build, notch and finger limits of the slot, mask openings, bow, panel frame, electrical test."""
import os
HERE = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(HERE, 'fab_070.py')).read()
TEXT = """FAB NOTES, MIRA Power ${VERSION}
1. 4 layers, FR-4 Tg 150 or higher, copper 35 um on all layers. Between the layers: 0.20 / 0.84 / 0.20 mm.
2. Thickness 1.40 +-0.10 mm, measured over the gold fingers (inner copper runs under them on purpose). Bow and twist 0.75 % or less.
3. Fingers: 0.60 +-0.03 mm wide, hard gold 0.76 um (30 u") over nickel. The rest: ENIG.
4. NO bevel at the finger edge. Inner copper is 0.8 mm away from this edge.
5. Card outline +-0.10 mm. Key notch 1.50 +-0.05 mm wide; fingers within 0.10 mm of their place to the notch. The card goes into a DDR4 DIMM-288 socket.
6. One solder mask window over all fingers, open to the edge: no mask between the fingers. The other openings are drawn as large as the pads: widen them by 0.05 mm on each side, but not at U201, U203, U301, U303, U402, U403.
7. 0.25 mm holes (own drill, 49 pieces) in the pads under U101, U201, U203, U303: resin filled, copper capped, IPC-4761 type VII. All other vias: 0.30 mm, covered by the mask.
8. Smallest track and gap 0.20 mm. Smallest hole 0.25 mm. Smallest ring 0.10 mm.
9. Panel: frame on all four sides. Tabs on the upper edge only 18-26 mm from the left corner and the last 4 mm at the right corner, on the short edges only higher than 18 mm above the finger edge (no copper within 0.8 mm of the edge there). Nowhere else, never on the finger edge.
10. Conductors for plating the fingers: cut off without burrs after plating.
11. Electrical test of every card."""
a, z = T.index('NOTE = """') + 10, T.index('"""\nt = pcbnew.PCB_TEXT'); exec(T[:a] + TEXT + T[z:])
