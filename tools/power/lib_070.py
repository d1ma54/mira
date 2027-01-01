#!/usr/bin/env python3
"""lib_070.py : adds to the shared library the symbols and footprints of Power 0.7.0 (at the end of the file, nothing else is touched). Run once.
TPS3702CX50 / CX33: over-voltage guards of +5 V and +3.3 V; D_SOD-323, Fuse_1206: the package drawings of KiCad; TI_DDA0008_SO-8-1EP: the pads of the TI drawing for U303."""
import os, re, shutil
H0 = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(H0, 'lib_060.py')).read(); exec(T[:T.index('new = []')].replace('__file__', repr(os.path.join(H0, 'lib_060.py'))))
new = []
for v, lc in (('50', 'C2068033'), ('33', 'C2068031')):
    n = 'TPS3702CX' + v
    new.append(head(n, 'SOT-23-6', 'https://www.ti.com/lit/gpn/tps3702', 'Window voltage monitor %s V, 0.9 %%, open-drain outputs; SET to ground: +-9 %%' % {'50': '5.0', '33': '3.3'}[v], n + 'DDCR', 'Texas Instruments', lc)
        + ' (symbol "%s_1_1" ' % n + rect(10.16, 5.08) + ' ' + ' '.join([pin('input', -12.7, 2.54, 0, 'SENSE', 3), pin('input', -12.7, -2.54, 0, 'SET', 4), pin('open_collector', 12.7, 2.54, 180, '~{UV}', 1), pin('open_collector', 12.7, -2.54, 180, '~{OV}', 6),
            pin('power_in', 0, 7.62, 270, 'VDD', 5), pin('power_in', 0, -7.62, 90, 'GND', 2)]) + ') )')
for s in new:
    n = re.match(r'\(symbol "([^"]*)"', s).group(1); assert '(symbol "%s" ' % n not in t and '(symbol "%s"\n' % n not in t, n
t = t.rstrip()[:-1].rstrip('\n') + '\n' + '\n'.join(new) + '\n)\n'; a, b = ('SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.95x4.9mm_Mask2.71x3.4mm', 'TI_DDA0008_SO-8-1EP')
i = t.index('(symbol "STM32G0B1RBT6"'); j = t.index('\n', i); q = t[i:j]      # the lamp on pin 15 (PC2), the kicks for U402 on pin 14 (PC1): on the board their lines do not cross any more
for v, w in (('"PC1"', '"14"'), ('"PC2"', '"15"')): assert len(re.findall(r'\(name %s \(effects[^\n]{1,60}\(number %s ' % (v, w), q)) == 1, v
q = re.sub(r'\(name "(PC1|PC2)" (\(effects[^\n]{1,60}\(number) "(14|15)" ', lambda m: '(name "%s" %s "%s" ' % (('PC2', m[2], '15') if m[1] == 'PC1' else ('PC1', m[2], '14')), q); t = t[:i] + q + t[j:]
i = t.index('(symbol "TPS54360B"'); j = t.index('"MIRA:%s"' % a, i); assert j - i < 1200; t = t[:j] + '"MIRA:%s"' % b + t[j + len(a) + 7:]; open(F, 'w').write(t)
def fp(src, name, model):
    s = open(src).read(); s = re.sub(r'\(footprint "[^"]*"', '(footprint "%s"' % name, s, count=1)
    if model is not None: s = re.sub(r'\(model "[^"]*"', '(model "%s"' % model, s)
    open('%s/MIRA.pretty/%s.kicad_mod' % (L, name), 'w').write(s)
D = '${KIPRJMOD}/../libraries/3d/'; K3 = '/usr/share/kicad/3dmodels/'
for lib, n in (('Diode_SMD', 'D_SOD-323'), ('Fuse', 'Fuse_1206_3216Metric')): fp(K + '%s.pretty/%s.kicad_mod' % (lib, n), n, D + n + '.step'); shutil.copy(K3 + '%s.3dshapes/%s.step' % (lib, n), L + '/3d/')
fp('%s/MIRA.pretty/%s.kicad_mod' % (L, a), b, None); q = '%s/MIRA.pretty/%s.kicad_mod' % (L, b); s = open(q).read()      # eight pads 1.55 x 0.60 at +-2.70 (TI DDA0008, land pattern): 0.45 mm to the thermal pad instead of 0.20
s, n1 = re.subn(r'\(at (-?)2\.5625 ', lambda m: '(at %s2.7 ' % m.group(1), s); s, n2 = re.subn(r'\(size 1\.775 0\.6\)', '(size 1.55 0.6)', s); print('pads of U303', n1, n2); open(q, 'w').write(s)
print('added', [re.match(r'\(symbol "([^"]*)"', s).group(1) for s in new])
