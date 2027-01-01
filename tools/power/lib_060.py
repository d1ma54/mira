#!/usr/bin/env python3
"""lib_060.py : adds to the shared library the symbols and footprints of Power 0.6.0 (at the end of the file, nothing else is touched). Run once."""
import os, re, shutil, sys
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../hardware/libraries'); F = L + '/MIRA.kicad_sym'; K = '/usr/share/kicad/footprints/'
t = open(F).read(); E1 = '(effects (font (size 1.016 1.016)))'; E = '(effects (font (size 1.27 1.27)))'; EH = '(effects (font (size 1.27 1.27)) (hide yes))'
def head(n, fp, ds, desc, mpn, man, lcsc, ref='U'):
    p = '(symbol "%s" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes) (property "Reference" "%s" (at 0 0 0) %s) (property "Value" "%s" (at 0 0 0) %s)' % (n, ref, E, n, E)
    for k, v in (('Footprint', 'MIRA:' + fp), ('Datasheet', ds), ('Description', desc), ('MPN', mpn), ('Manufacturer', man), ('LCSC', lcsc)): p += ' (property "%s" "%s" (at 0 0 0) %s)' % (k, v, EH)
    return p
def rect(x, y): return '(rectangle (start %g %g) (end %g %g) (stroke (width 0.254) (type default)) (fill (type background)))' % (-x, y, x, -y)
def pin(kind, x, y, r, name, num, hide=''): return '(pin %s line (at %g %g %d) (length 2.54) %s(name "%s" %s) (number "%s" %s))' % (kind, x, y, r, hide, name, E1, num, E1)
new = []
new.append(head('TPS1H200A', 'HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm', 'https://www.ti.com/lit/gpn/tps1h200a-q1', '40 V 200 mOhm high-side switch with adjustable current limit and fault output', 'TPS1H200AQDGNRQ1', 'Texas Instruments', 'C2653785')
    + ' (symbol "TPS1H200A_1_1" ' + rect(12.7, 7.62) + ' ' + ' '.join([pin('passive', -15.24, 5.08, 0, 'VS', 8), pin('input', -15.24, 0, 0, 'IN', 1), pin('input', -15.24, -2.54, 0, 'DIAG_EN', 2), pin('open_collector', -15.24, -5.08, 0, '~{FAULT}', 3),
        pin('passive', 15.24, 5.08, 180, 'OUT', 7), pin('passive', 15.24, -2.54, 180, 'DELAY', 5), pin('passive', 15.24, -5.08, 180, 'CL', 4), pin('power_in', 0, -10.16, 90, 'GND', 6), pin('passive', 0, -10.16, 90, 'EP', 9, '(hide yes) ')]) + ') )')
new.append(head('USBLC6-4SC6', 'SOT-23-6', 'https://www.st.com/resource/en/datasheet/usblc6-4.pdf', 'Four-line ESD clamp to ground and to VBUS', 'USBLC6-4SC6', 'STMicroelectronics', 'C111212')
    + ' (symbol "USBLC6-4SC6_1_1" ' + rect(11.43, 3.81) + ' ' + ' '.join([pin('passive', -7.62, -6.35, 90, 'IO1', 1), pin('passive', -2.54, -6.35, 90, 'IO2', 3), pin('passive', 2.54, -6.35, 90, 'IO3', 4), pin('passive', 7.62, -6.35, 90, 'IO4', 6),
        pin('passive', -13.97, 0, 0, 'VBUS', 5), pin('passive', 13.97, 0, 180, 'GND', 2)]) + ') )')
PW = lambda n, u, v, g: ' (symbol "%s_%d_1" ' % (n, u) + rect(5.08, 5.08) + ' ' + pin('power_in', 0, 7.62, 270, 'VCC', v) + ' ' + pin('power_in', 0, -7.62, 90, 'GND', g) + ')'
new.append(head('74LVC1G11', 'SOT-23-6', 'https://www.ti.com/lit/gpn/sn74lvc1g11', 'Three-input AND', 'SN74LVC1G11DBVR', 'Texas Instruments', 'C22046')
    + ' (symbol "74LVC1G11_1_1" ' + rect(7.62, 5.08) + ' ' + ' '.join([pin('input', -10.16, 2.54, 0, 'A', 1), pin('input', -10.16, 0, 0, 'B', 3), pin('input', -10.16, -2.54, 0, 'C', 6), pin('output', 10.16, 0, 180, 'Y', 4)]) + ')' + PW('74LVC1G11', 2, 5, 2) + ' )')
new.append(head('74LVC1G17', 'SOT-23-5', 'https://assets.nexperia.com/documents/data-sheet/74LVC1G17.pdf', 'Schmitt-trigger buffer', '74LVC1G17GV,125', 'Nexperia', 'C6076')
    + ' (symbol "74LVC1G17_1_1" ' + rect(5.08, 2.54) + ' ' + ' '.join([pin('input', -7.62, 0, 0, 'A', 2), pin('output', 7.62, 0, 180, 'Y', 4)]) + ')' + PW('74LVC1G17', 2, 5, 3)[:-1] + ' ' + pin('no_connect', -5.08, 0, 0, 'NC', 1, '(hide yes) ') + ') )')
def copy(old, name, **kw):
    s = next(l for l in t.split('\n') if l.startswith('(symbol "%s" ' % old)).replace('"%s' % old, '"%s' % name)
    for k, v in kw.items(): s, n = re.subn(r'\(property "%s" "[^"]*"' % k, lambda m: '(property "%s" "%s"' % (k, v), s, count=1); assert n == 1, k
    return s
new.append(copy('TPS54560', 'TPS54360B', Datasheet='https://www.ti.com/lit/gpn/tps54360b', Description='4.5-60 V 3.5 A buck, used as inverting buck-boost; GND pins sit on -18 V', MPN='TPS54360BDDAR', LCSC='C524806'))
new.append(copy('LM393', 'LM2903B', Datasheet='https://www.ti.com/lit/gpn/lm2903b', Description='Dual comparator, open collector, -40 to 125 C', MPN='LM2903BIDR', LCSC='C2869804'))
m = open(os.path.expanduser('~/Projects/mira/hardware/libraries/MIRA.kicad_sym')).read(); i = m.index('(symbol "TestPoint"'); d = 0                 # the same symbol as on the mainboard, to the byte
for j in range(i, len(m)):
    d += (m[j] == '(') - (m[j] == ')')
    if not d: break
new.append(m[i:j + 1])
for s in new:
    n = re.match(r'\(symbol "([^"]*)"', s).group(1); assert '(symbol "%s" ' % n not in t and '(symbol "%s"\n' % n not in t, n
assert t.rstrip().endswith(')'); t = t.rstrip()[:-1].rstrip('\n') + '\n' + '\n'.join(new) + '\n)\n'
a = '(name "NC" (effects (font (size 1.016 1.016)))) (number "6"'; i = t.index('(symbol "SWD_1x6"'); assert t[i:].count(a) >= 1; k = t.index(a, i); t = t[:k] + a.replace('NC', 'WD_OFF') + t[k + len(a):]
open(F, 'w').write(t)
def fp(src, name, model):
    s = open(src).read(); s = re.sub(r'\(footprint "[^"]*"', '(footprint "%s"' % name, s, count=1)
    if model is not None: s = re.sub(r'\(model "[^"]*"', '(model "%s"' % model, s)
    open('%s/MIRA.pretty/%s.kicad_mod' % (L, name), 'w').write(s)
D = '${KIPRJMOD}/../libraries/3d/'
n = 'Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm'; fp(K + 'Package_DFN_QFN.pretty/%s.kicad_mod' % n, n, D + n + '.step')
n = 'HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm'; fp(K + 'Package_SO.pretty/%s.kicad_mod' % n, n, D + 'VSSOP-8_3x3mm_P0.65mm.step')
for n in ('TestPoint_Pad_D1.0mm', 'TestPoint_THTPad_D2.0mm_Drill1.0mm'): fp(K + 'TestPoint.pretty/%s.kicad_mod' % n, n, None)
fp(K + 'Fiducial.pretty/Fiducial_1mm_Mask2mm.kicad_mod', 'Fiducial_1mm_Mask2mm', None)
shutil.copy(os.path.expanduser('~/Projects/mira/hardware/libraries/MIRA.pretty/TestPoint_Pad_D1.5mm.kicad_mod'), L + '/MIRA.pretty/')
print('added', [re.match(r'\(symbol "([^"]*)"', s).group(1) for s in new])
# U402, U403 (watchdogs, microwatts): the library footprint had four 0.2 mm vias in the thermal pad; no via stands in a pad on this card, the pad is ground copper on its own side and a via stands beside it
q = L + '/MIRA.pretty/Texas_DRB0008A.kicad_mod'; s = open(q).read(); out, i = '', 0
for m in re.finditer(r'\n\t\(pad ', s):
    j, d = m.start() + 2, 0
    for k in range(j, len(s)):
        d += {'(': 1, ')': -1}.get(s[k], 0)
        if d == 0: break
    if 'thru_hole' in s[j:k] or re.search(r'\(layers "B.Cu"\)', s[j:k]): out += s[i:m.start()]; i = k + 1
if i: open(q, 'w').write(out + s[i:]); print('Texas_DRB0008A: vias out of the pad')
# gaps on this card are not under 0.2 mm: pads of the HVSSOP 0.45 wide (TI land pattern DGN0008), of the resistor arrays 0.3 (the library one has 0.4 at the ends, 0.15 between them)
q = L + '/MIRA.pretty/HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm.kicad_mod'; s = open(q).read(); n = s.count('(size 1.45 0.5)'); assert n == 8, n; open(q, 'w').write(s.replace('(size 1.45 0.5)', '(size 1.45 0.45)'))
n = 'R_Array_Convex_4x0402_Pad0.3mm'; fp(L + '/MIRA.pretty/R_Array_Convex_4x0402.kicad_mod', n, None); q = '%s/MIRA.pretty/%s.kicad_mod' % (L, n); s = open(q).read(); assert s.count('(size 0.5 0.4)') == 4; open(q, 'w').write(s.replace('(size 0.5 0.4)', '(size 0.5 0.3)'))
# card edge with one mask window over all fingers, open to the edge (the library one has a window at every finger and 0.25 mm strips of mask between them); only the Power card uses it, AFE keeps the old one
n = 'DIMM288_CardEdge_OpenMask'; fp(L + '/MIRA.pretty/DIMM288_CardEdge.kicad_mod', n, None); q = '%s/MIRA.pretty/%s.kicad_mod' % (L, n); s = open(q).read(); assert s.count('(attr smd)') == 1 and s.rstrip().endswith(')')
s = s.replace('(attr smd)', '(attr smd allow_soldermask_bridges)').rstrip()[:-1].rstrip() + ''.join('\n\t(fp_rect (start 2.9 -4.05) (end 130.45 0.3) (stroke (width 0) (type solid)) (fill yes) (layer "%s") (uuid "6d61736b-0600-4000-8000-00000000000%d"))' % (l, i) for i, l in enumerate(('F.Mask', 'B.Mask'))) + '\n)\n'; open(q, 'w').write(s)
