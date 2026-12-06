#!/usr/bin/env python3
"""sch_dac_east_balls.py fpga.kicad_sch : DAC bus A, east group (RN207 / RN208) - the seven lines are re-assigned among
their seven balls so that they leave the south-east corner of the FPGA without crossing (step 6.3)."""
import re, sys
fn = sys.argv[1]; t = open(fn).read()
BALL = {'A7': 9, 'B8': 8, 'A8': 7, 'B2': 10, 'A4': 13, 'B5': 11, 'B7': 12}
def block(s, start):
    d = 0
    for i in range(start, len(s)):
        if s[i] == '(': d += 1
        elif s[i] == ')':
            d -= 1
            if d == 0: return i + 1
i = t.find('(symbol "MIRA:LFE5U-25F-BG256"'); lib = t[i:block(t, i)]; pins = {}
for um in re.finditer(r'\(symbol "LFE5U-25F-BG256_(\d+)_(\d+)"', lib):
    a = um.start()
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s*\(length ([\d.]+)\).*?\(number "(\w+)"', lib[a:block(lib, a)], re.S):
        pins[m.group(5)] = (int(um.group(1)), float(m.group(1)), float(m.group(2)), int(m.group(3)))
units = {int(m.group(4)): (float(m.group(1)), float(m.group(2))) for m in
         re.finditer(r'\(symbol \(lib_id "MIRA:LFE5U-25F-BG256"\) \(at ([-\d.]+) ([-\d.]+) (\d+)\) \(unit (\d+)\)', t)}
n = 0
for b, line in BALL.items():
    u, px, py, a = pins[b]; x, y, d = round(units[u][0] + px, 2), round(units[u][1] - py, 2), (-1 if a == 0 else 1)
    m = re.search(r'\(label "DAC_A(\d+)_F" \(at %g %g ' % (x + d * 7.62, y), t)
    assert m, b
    t = t[:m.start()] + '(label "DAC_A%d_F" (at %g %g ' % (line, x + d * 7.62, y) + t[m.end():]; n += 1
open(fn, 'w').write(t); print('ball labels', n)
