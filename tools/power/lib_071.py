#!/usr/bin/env python3
"""lib_071.py : shared library for Power 0.7.1. New: L_Vishay_IHLP-4040DZ (the pads of L_Changjiang_FXL1040, body of the Vishay drawing 34193), L_TaiTech_TMPC1265_Paste (paste 0.2 mm wider than the pads:
the maker wants 0.15 mm of paste, the stencil is 0.12), TI_DDA0008_SO-8-1EP_Paste and HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_Paste (paste over almost the whole pad for the heat, as in the examples of TI).
Only new files: footprints that are in the library already stay as they are, other boards may use them. Run once."""
import os, re, shutil
L = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../hardware/libraries'); P = L + '/MIRA.pretty/%s.kicad_mod'; rd = lambda n: open(P % n).read()
def put(n, t): open(P % n, 'w').write(t); print('written', n)
def one(t, a, b, n=1): assert t.count(a) == n, (a, t.count(a)); return t.replace(a, b)
# ---- choke 10.16 x 10.16 x 4.0 mm, terminals 2.0 x 3.0 mm, outer edges 10.8 mm apart: the pads 4.1 x 4.1 at +-4.75 reach 1.4 mm outside and 0.7 mm inside of them
t = rd('L_Changjiang_FXL1040'); t = t.replace('"L_Changjiang_FXL1040"', '"L_Vishay_IHLP-4040DZ"'); t = re.sub(r'\(descr "[^"]*"\)', '(descr "Inductor, Vishay IHLP-4040DZ-01, 10.16x10.16x4.0mm, https://www.vishay.com/docs/34193/ihlp-4040dz-01.pdf, pads as L_Changjiang_FXL1040")', t, count=1)
t = one(t, '(tags "power shielded cjiang fxl")', '(tags "power shielded vishay ihlp")'); t = one(t, 'L_Changjiang_FXL1040.step', 'L_Vishay_IHLP-4040.step'); t, n = re.subn(r'\(start -5\.475 -5\)(\s*)\(end 5\.475 5\)', r'(start -5.08 -5.08)\1(end 5.08 5.08)', t); assert n == 1; put('L_Vishay_IHLP-4040DZ', t)
shutil.copy('/usr/share/kicad/3dmodels/Inductor_SMD.3dshapes/L_Vishay_IHLP-4040.step', L + '/3d/')
# ---- choke of -18 V
t = rd('L_TaiTech_TMPC1265_13.5x12.5mm'); t = t.replace('"L_TaiTech_TMPC1265_13.5x12.5mm"', '"L_TaiTech_TMPC1265_Paste"'); t, n = re.subn(r'(\(layers "F\.Cu" "F\.Mask" "F\.Paste"\))', r'\1\n\t\t(solder_paste_margin 0.2)', t); assert n == 2; t = re.sub(r'\(uuid "[^"]*"\)\s*', '', t)
t = one(t, '13.5x12.5x6.2mm")', '13.5x12.5x6.2mm, paste 0.2 mm wider than the pads for a 0.12 mm stencil")'); put('L_TaiTech_TMPC1265_Paste', t)
# ---- heat pads: four windows with narrow bars between them instead of 65 % of the pad
for n, (w, h), g in (('TI_DDA0008_SO-8-1EP', (2.71, 3.40), .2), ('HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm', (1.57, 1.89), .15)):
    t = rd(n).replace('"%s"' % n, '"%s_Paste"' % n); a, b = round((w - g) / 2, 3), round((h - g) / 2, 3); x, y = round((a + g) / 2, 4), round((b + g) / 2, 4); k = [0]
    def win(m): k[0] += 1; return '(pad "" smd roundrect\n\t\t(at %s%g %s%g)\n\t\t(size %g %g)\n\t\t(layers "F.Paste")\n\t\t(roundrect_rratio %g)\n\t)' % (m[1], x, m[2], y, a, b, round(.1 / min(a, b), 4))
    t = re.sub(r'\(pad "" smd roundrect\s*\(at (-?)[\d.]+ (-?)[\d.]+\)\s*\(size [\d.]+ [\d.]+\)\s*\(layers "F\.Paste"\)\s*\(roundrect_rratio [\d.]+\)\s*\)', win, t); assert k[0] == 4, k; put(n + '_Paste', t); print('   windows %g x %g, paste on %.0f %% of the pad' % (a, b, 400 * a * b / w / h))
