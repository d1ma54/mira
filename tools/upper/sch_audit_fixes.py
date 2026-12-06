#!/usr/bin/env python3
"""sch_audit_fixes.py hardware/AFE : schematic fixes found by the board check of 06.12 (AFE 0.18.2).
scope_adc: 49.9R between each VCM buffer output and its 100 nF (TPH2502 drives about 10 pF directly); the divider R#94 / R#95,
the capacitor and the drivers hang on the far side, so the drop on the resistor is common to both halves of the driver.
fpga: LINK_CLK takes the PLL input pair P11 / P12 (LRC_GPLL0), RX0 takes M11 / N11."""
import re, sys, uuid, os
d = sys.argv[1]; NS = uuid.UUID('6ba7b811-9dad-11d1-80b4-00c04fd430c8')
uid = lambda k: str(uuid.uuid5(NS, 'mira-afe-audit-0182-' + k))
fn = os.path.join(d, 'scope_adc.kicad_sch'); t = open(fn).read()
assert '"R#96"' not in t and '(reference "R496")' not in t and '(reference "R497")' not in t
def cut(x1, y1, x2, y2):
    global t
    n = 0
    for a, b, c, e in ((x1, y1, x2, y2), (x2, y2, x1, y1)):
        t, k = re.subn(r'\(wire \(pts \(xy %g %g\) \(xy %g %g\)\) \(stroke \(width [\d.]+\) \(type \w+\)\) \(uuid "[^"]+"\)\)\s*' % (a, b, c, e), '', t); n += k
    assert n == 1, (x1, y1, x2, y2, n)
out = []
def wire(x1, y1, x2, y2): out.append('(wire (pts (xy %g %g) (xy %g %g)) (stroke (width 0) (type default)) (uuid "%s"))' % (x1, y1, x2, y2, uid('w%g,%g,%g,%g' % (x1, y1, x2, y2))))
def junction(x, y): out.append('(junction (at %g %g) (diameter 0) (color 0 0 0 0) (uuid "%s"))' % (x, y, uid('j%g,%g' % (x, y))))
paths = re.findall(r'\(path "([^"]+)" \(reference "(R[45]94)"\)', t); assert len(paths) == 2
HIDE = '(effects (font (size 1.27 1.27)) (hide yes))'
def res(k, x, y):
    inst = ' '.join('(path "%s" (reference "%s%s") (unit 1))' % (p, r[:2], k) for p, r in paths)
    out.append('(symbol (lib_id "Device:R") (at %g %g 90) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "%s") '
      '(property "Reference" "R#%s" (at %g %g 90) (effects (font (size 1.27 1.27)))) (property "Value" "49.9R" (at %g %g 90) (effects (font (size 1.27 1.27)))) '
      '(property "Footprint" "MIRA:R_0201_0603Metric" (at %g %g 0) %s) (property "Datasheet" "" (at %g %g 0) %s) (pin "1" (uuid "%s")) (pin "2" (uuid "%s")) '
      '(instances (project "MIRA_AFE" %s)))' % (x, y, uid('R' + k), k, x, y - 3.81, x, y + 3.81, x, y, HIDE, x, y, HIDE, uid('R' + k + 'p1'), uid('R' + k + 'p2'), inst))
Y = 355.6
# buffer A (VCM_BUF)
cut(391.16, Y, 406.4, Y); cut(391.16, Y, 391.16, 375.92); cut(391.16, 375.92, 76.2, 375.92)
res('96', 394.97, Y); wire(398.78, Y, 401.32, Y); wire(401.32, Y, 406.4, Y); junction(398.78, Y)
wire(398.78, Y, 398.78, 375.92); wire(398.78, 375.92, 76.2, 375.92)
# buffer B (VX)
cut(464.82, Y, 474.98, Y); res('97', 468.63, Y); wire(472.44, Y, 474.98, Y)
out.append('(text "R#96, R#97: isolate the buffers from 100 nF" (exclude_from_sim no) (at 405.13 370.84 0) (effects (font (size 1 1)) (justify left bottom)) (uuid "%s"))' % uid('note'))
i = t.rindex('(embedded_fonts') if '(embedded_fonts' in t else t.rindex(')')
t = t[:i] + ' '.join(out) + ' ' + t[i:]; open(fn, 'w').write(t)
# link clock
fn = os.path.join(d, 'fpga.kicad_sch'); t = open(fn).read()
sw = {'LINK_CLK_P': 'RX0_P', 'LINK_CLK_N': 'RX0_N'}; sw.update({v: k for k, v in sw.items()})
t, n = re.subn(r'\((hierarchical_label|label) "(LINK_CLK_[PN]|RX0_[PN])"', lambda m: '(%s "%s"' % (m[1], sw[m[2]]), t)
assert n == 4, n
open(fn, 'w').write(t); print('ok')
