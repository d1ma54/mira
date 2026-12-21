#!/usr/bin/env python3
"""sch_keys_to_regs.py fpga.kicad_sch : BLEEDn / CONNn move from FPGA balls to the channel range registers.
Register of channel n (the one driving RNG1_n): Q7 -> BLEEDn, Q3 -> CONNn. The FPGA balls become no-connect."""
import re, sys, uuid
fn = sys.argv[1]; t = open(fn).read()
U = lambda: str(uuid.uuid4())
WIRE = r'\(wire \(pts \(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)\) \(stroke \(width 0\) \(type default\)\) \(uuid "[^"]+"\)\) ?'
n_fpga = 0
for m in list(re.finditer(r'\(label "((?:BLEED|CONN)\d+)" \(at ([-\d.]+) ([-\d.]+) \d+\) \(effects .*?\(uuid "[^"]+"\)\) ?', t)):
    name, lx, ly = m.group(1), float(m.group(2)), float(m.group(3))
    ws = [w for w in re.finditer(WIRE, t) if abs(float(w.group(2)) - ly) < 1e-3 and abs(float(w.group(4)) - ly) < 1e-3
          and any(abs(float(w.group(k)) - lx) < 1e-3 for k in (1, 3))]
    assert len(ws) == 1, (name, len(ws))
    w = ws[0]; px = float(w.group(1)) if abs(float(w.group(3)) - lx) < 1e-3 else float(w.group(3))
    t = t.replace(w.group(0), '(no_connect (at %g %g) (uuid "%s")) ' % (px, ly, U()), 1)
    t = t.replace(m.group(0), '', 1); n_fpga += 1
n_reg = 0
for m in list(re.finditer(r'\(label "RNG1_(\d+)" \(at ([-\d.]+) ([-\d.]+) 0\)', t)):
    n, lx, ly = int(m.group(1)), float(m.group(2)), float(m.group(3))
    px = lx - 1.27                                   # pin ends; Q6 is on this line, Q7 2.54 below, Q3 7.62 above
    add = ''
    for name, y in (('BLEED%d' % n, ly + 2.54), ('CONN%d' % n, ly - 7.62)):
        nc = '(no_connect (at %g %g) (uuid "' % (px, y); i = t.find(nc); assert i >= 0, (name, px, y)
        j = t.find('))', i) + 2; t = t[:i] + t[j:].lstrip(' ')
        add += '(wire (pts (xy %g %g) (xy %g %g)) (stroke (width 0) (type default)) (uuid "%s")) ' % (px, y, px + 2.54, y, U())
        add += '(label "%s" (at %g %g 0) (effects (font (size 1.27 1.27)) (justify left bottom)) (uuid "%s")) ' % (name, px + 2.54, y, U())
    k = t.find('(label "RNG1_%d" ' % n); t = t[:k] + add + t[k:]; n_reg += 1
t = t.replace('Pin plan follows the board: west banks 2/3 serve the left half', 'Line keys (BLEED, CONN) are driven by the range registers: Q7 = BLEED, Q3 = CONN. Pin plan follows the board: west banks 2/3 serve the left half', 1)
open(fn, 'w').write(t); print('FPGA labels removed', n_fpga, 'registers wired', n_reg)
