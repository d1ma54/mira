#!/usr/bin/env python3
"""lib_080.py : shared library for Power 0.8.0. New: symbol TPS259474L (limiter with overvoltage lockout, latches off after overload), footprint TI_RPW0010A_VQFN-HR-10_2x2mm (drawing 4225183, datasheet SLVSFC9C,
pages 72-74: land pattern and paste as drawn there), R_1206_3216Metric for the shunts. Only adds, run once."""
import os, re, shutil, uuid
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../hardware/libraries'); K = '/usr/share/kicad/'; n = [0]; NS = uuid.UUID('14432c64-3258-5471-95dc-97427ed1a8e6')
def uid(): n[0] += 1; return '"%s"' % uuid.uuid5(NS, 'rpw0010a-%d' % n[0])
# ---- shunt
t = open(K + 'footprints/Resistor_SMD.pretty/R_1206_3216Metric.kicad_mod').read(); t = re.sub(r'\$\{KICAD\d*_3DMODEL_DIR\}/Resistor_SMD\.3dshapes', '${KIPRJMOD}/../libraries/3d', t); open(L + '/MIRA.pretty/R_1206_3216Metric.kicad_mod', 'w').write(t)
# ---- package: pins 1-4 on the left from the top, 10-7 on the right, two long bars IN (5) and OUT (6)
N = 'TI_RPW0010A_VQFN-HR-10_2x2mm'; o = []
line = lambda a, b, l, w: o.append('(fp_line (start %g %g) (end %g %g) (stroke (width %g) (type solid)) (layer "%s") (uuid %s))' % (*a, *b, w, l, uid()))
def rect(x, y, l, w):
    c = [(-x, -y), (x, -y), (x, y), (-x, y)]; [line(c[i], c[(i + 1) % 4], l, w) for i in range(4)]
def pad(num, x, y, w, h, layers, r): o.append('(pad "%s" smd roundrect (at %g %g) (size %g %g) (layers %s) (roundrect_rratio %.4f) (uuid %s))' % (num, x, y, w, h, layers, min(.5, r / min(w, h)), uid()))
CM, PA = '"F.Cu" "F.Mask"', '"F.Paste"'
for num, sx, sy in ((1, -1, -1), (4, -1, 1), (7, 1, 1), (10, 1, -1)):                 # corner pins: 0.6 x 0.3 to the side and a leg 0.25 wide to the end
    g = [(-.3, -.15), (.3, -.15), (.3, .15), (-.3, .15)]; cx, cy = sx * .9, sy * .725; P = [(1.2, .575), (.6, .575), (.6, 1.2), (.85, 1.2), (.85, .875), (1.2, .875)]; Q = [(round(sx * x - cx, 4), round(sy * y - cy, 4)) for x, y in P]
    o.append('(pad "%d" smd custom (at %g %g) (size 0.25 0.25) (layers %s "F.Paste") (solder_paste_margin -0.01) (options (clearance outline) (anchor rect)) (primitives (gr_poly (pts %s) (width 0) (fill yes))) (uuid %s))' % (num, cx, cy, CM, ' '.join('(xy %g %g)' % q for q in Q), uid()))
for num, x, y in ((2, -.9, -.225), (3, -.9, .225), (8, .9, .225), (9, .9, -.225)): pad(num, x, y, .6, .25, CM + ' ' + PA, .05)
for num, x in ((5, -.25), (6, .25)):
    pad(num, x, 0, .3, 2.4, CM, .05); [pad('', x, sy * .63, .28, 1.06, PA, .05) for sy in (-1, 1)]
rect(1, 1, 'F.Fab', .1); rect(1.45, 1.45, 'F.CrtYd', .05); line((-1.0, -1.32), (1.0, -1.32), 'F.SilkS', .12); line((-1.0, 1.32), (1.0, 1.32), 'F.SilkS', .12); line((-1.32, -1.32), (-1.32, -1.05), 'F.SilkS', .12)
f = '(font (size 1 1) (thickness 0.15))'; model = os.environ.get('MODEL', '')
if model: shutil.copy(K + '3dmodels/Package_DFN_QFN.3dshapes/' + model, L + '/3d/')
t = '(footprint "%s" (version 20260206) (generator "pcbnew") (generator_version "10.0") (layer "F.Cu") (descr "Texas Instruments RPW0010A, VQFN-HR-10, 2x2x1mm, pitch 0.45/0.475mm, drawing 4225183, https://www.ti.com/lit/ds/symlink/tps25947.pdf") (tags "TI HotRod RPW")' % N
t += '(property "Reference" "REF**" (at 0 -2.2 0) (layer "F.SilkS") (uuid %s) (effects %s)) (property "Value" "%s" (at 0 2.4 0) (layer "F.Fab") (uuid %s) (effects %s))' % (uid(), f, N, uid(), f)
t += '(attr smd) ' + '\n\t'.join(o) + '(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (uuid %s) (effects (font (size 0.5 0.5) (thickness 0.08))))' % uid() + ('(model "${KIPRJMOD}/../libraries/3d/%s" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))' % model if model else '') + ')'
open(L + '/MIRA.pretty/' + N + '.kicad_mod', 'w').write(t)
# ---- symbol
S = L + '/MIRA.kicad_sym'; s = open(S).read(); assert '"TPS259474L"' not in s; h = '(effects (font (size 1.27 1.27)) (hide yes))'; q = '(effects (font (size 1.016 1.016)))'
pin = lambda kind, x, y, a, name, num: '(pin %s line (at %g %g %d) (length 2.54) (name "%s" %s) (number "%s" %s))' % (kind, x, y, a, name, q, num, q)
p = [pin('passive', -12.7, 7.62, 0, 'IN', 5), pin('input', -12.7, 2.54, 0, 'EN/UVLO', 1), pin('input', -12.7, -2.54, 0, 'OVLO', 2), pin('passive', 12.7, 7.62, 180, 'OUT', 6), pin('input', 12.7, 2.54, 180, 'PGTH', 4), pin('open_collector', 12.7, -2.54, 180, 'PG', 3),
     pin('passive', -7.62, -15.24, 90, 'ITIMER', 10), pin('passive', -2.54, -15.24, 90, 'ILM', 9), pin('passive', 2.54, -15.24, 90, 'DVDT', 7), pin('power_in', 7.62, -15.24, 90, 'GND', 8)]
P = [('Footprint', 'MIRA:' + N), ('Datasheet', 'https://www.ti.com/lit/ds/symlink/tps25947.pdf'), ('Description', 'Electronic fuse 2.7-23 V, 5.5 A, 28 mOhm, overvoltage lockout in 1.2 us, circuit breaker, latches off, power good'), ('MPN', 'TPS259474LRPWR'), ('Manufacturer', 'Texas Instruments'), ('LCSC', 'C2864845')]
t = '(symbol "TPS259474L" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "U" (at 0 0 0) (effects (font (size 1.27 1.27)))) (property "Value" "TPS259474L" (at 0 0 0) (effects (font (size 1.27 1.27)))) '
t += ' '.join('(property "%s" "%s" (at 0 0 0) %s)' % (k, v, h) for k, v in P) + ' (symbol "TPS259474L_1_1" (rectangle (start -10.16 10.16) (end 10.16 -12.7) (stroke (width 0.254) (type default)) (fill (type background))) ' + ' '.join(p) + '))'
i = s.rstrip().rindex(')'); open(S, 'w').write(s[:i].rstrip() + '\n' + t + '\n)\n'); print('library: TPS259474L,', N, ', R_1206')
