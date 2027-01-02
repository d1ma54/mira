#!/usr/bin/env python3
"""sch_060.py : one-time edit of the Power sheets, 0.5.0 -> 0.6.0, after the first round of engineers (docs/worklog/power-redo.md).
Uses the helpers of sch_3112.py. Edits the files in place, does not regenerate them."""
import os, copy
H0 = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(H0, 'sch_3112.py')).read(); T = T[:T.index('# ---- slot, input')]
for a, b in (("'review3112-%d'", "'round1-%d'"), ('"2026-12-31"', '"2027-01-01"'), ('GN = [200]', 'GN = [400]'), ('n = [0]', 'UN = [0]'), ('def uid(): n[0] += 1;', 'def uid(): UN[0] += 1;'), ('% n[0])', '% UN[0])')):
    assert T.count(a) == 1, a; T = T.replace(a, b)
exec(T)
LIBS = {'MIRA': parse(open(H + '../libraries/MIRA.kicad_sym').read()), 'Device': parse(open('/usr/share/kicad/symbols/Device.kicad_sym').read())}
PWR = {}                                                     # one example of every supply symbol, from any sheet
for f in ('slot', 'digital', 'analog', 'supervisor'):
    for q in parse(open(H + f + '.kicad_sch').read()):
        if isinstance(q, list) and q[0] == 'symbol' and prop(q, 'Reference')[2].startswith('"#PWR'): n = get(q, 'lib_id')[1].strip('"').split(':')[1]; PWR.setdefault(n, q); PWR.setdefault((n, int(get(q, 'at')[3])), q); PWR.setdefault(('', int(get(q, 'at')[3])) if n != 'GND' else ('GND', -1), q)
class S(Sheet):
    def lib(s, i):
        ls = get(s.r, 'lib_symbols'); l, n = i.split(':'); old = next((q for q in ls[1:] if q[1] == E(i)), None); q = copy.deepcopy(next(q for q in LIBS[l] if isinstance(q, list) and q[0] == 'symbol' and q[1] == E(n))); q[1] = E(i)
        if old is not None: ls[ls.index(old)] = q
        else: ls.append(q)
        return q
    def path(s): return get(get(next(q for q in s.r if q[0] == 'symbol' and not prop(q, 'Reference')[2].startswith('"#')), 'instances')[1], 'path')[1]
    def new(s, i, ref, x, y, val=None, rot=0, mir=None, unit=1, lcsc=None, mpn=None, fp=None, R=None, V=None, dnp=False, bom=True, show=True):
        l = s.lib(i); P = {p[1].strip('"'): p[2].strip('"') for p in l if p[0] == 'property'}; val = val or P['Value']; fp = 'MIRA:' + fp if fp else P.get('Footprint', ''); ang = 90 if rot in (90, 270) else 0
        if lcsc is not None: P['LCSC'] = lcsc; P['MPN'] = mpn or ''; P['Manufacturer'] = ''
        pr = lambda k, v, p, h: '(property "%s" "%s" (at %s %s %d) (effects (font (size 1.27 1.27))%s%s))' % (k, v, F(x + p[0]), F(y + p[1]), ang if not h else 0, ' (justify %s)' % p[2] if len(p) > 2 and p[2] else '', ' (hide yes)' if h else '')
        R = R or (1.905, -1.27, 'left'); V = V or (1.905, 1.27, 'left')
        t = '(symbol (lib_id "%s") (at %s %s %d)%s (unit %d) (exclude_from_sim no) (in_bom %s) (on_board yes) (dnp %s) (uuid %s) ' % (i, F(x), F(y), rot, ' (mirror %s)' % mir if mir else '', unit, 'yes' if bom else 'no', 'yes' if dnp else 'no', uid())
        t += pr('Reference', ref, R, not show) + pr('Value', val, V, not show) + pr('Footprint', fp, (0, 0), 1) + pr('Datasheet', P.get('Datasheet', ''), (0, 0), 1)
        for k in ('MPN', 'Manufacturer', 'LCSC'):
            if P.get(k): t += pr(k, P[k], (0, 0), 1)
        pins = [get(p, 'number')[1] for u in l if isinstance(u, list) and u[0] == 'symbol' and u[1].rsplit('_', 2)[1] in ('0', str(unit)) for p in u if isinstance(p, list) and p[0] == 'pin']
        t += ' '.join('(pin %s (uuid %s))' % (n, uid()) for n in pins) + ' (instances (project "MIRA_Power" (path %s (reference "%s") (unit %d)))))' % (s.path(), ref, unit)
        q = parse(t); s.r.append(q); return q
    def relib(s, ref, i, lcsc_from_lib=True):
        l = s.lib(i); P = {p[1].strip('"'): p[2] for p in l if p[0] == 'property'}
        for q in [q for q in s.r if q[0] == 'symbol' and prop(q, 'Reference')[2] == E(ref)]:
            get(q, 'lib_id')[1] = E(i)
            for k in ('Value', 'Footprint', 'Datasheet', 'MPN', 'Manufacturer', 'LCSC'):
                if prop(q, k) is not None and k in P: prop(q, k)[2] = P[k]
    def drop(s, *refs):
        for r in refs:
            k = [q for q in s.r if q[0] == 'symbol' and prop(q, 'Reference')[2] == E(r)]; assert k, r
            for q in k: s.r.remove(q)
    def hl(s, name, shape, x, y, rot=0): s.r.append(parse('(hierarchical_label "%s" (shape %s) (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s))' % (name, shape, F(x), F(y), rot, 'left' if rot in (0, 90) else 'right', uid())))
    def nohl(s, name, x, y):
        q = next(q for q in s.r if q[0] == 'hierarchical_label' and q[1] == E(name) and [float(v) for v in get(q, 'at')[1:3]] == [x, y]); s.r.remove(q)
    def pw(s, name, x, y, rot=0):
        q = copy.deepcopy(PWR[name]); ls = get(s.r, 'lib_symbols'); i = get(q, 'lib_id')[1]
        if not any(z[1] == i for z in ls[1:]):
            for f in ('slot', 'digital', 'analog', 'supervisor'):
                z = next((z for z in get(parse(open(H + f + '.kicad_sch').read()), 'lib_symbols')[1:] if z[1] == i), None)
                if z: ls.append(z); break
        s.fresh(q); a = get(q, 'at'); a[1], a[2], a[3] = F(x), F(y), str(rot); m = PWR.get((name, rot)) or PWR.get(('', rot)); mb = [float(v) for v in get(m, 'at')[1:3]]
        for p in q:
            if p[0] != 'property': continue
            w = prop(m, p[1].strip('"')); b = get(p, 'at'); wb = get(w, 'at'); b[1], b[2], b[3] = F(x + float(wb[1]) - mb[0]), F(y + float(wb[2]) - mb[1]), wb[3]; e = get(p, 'effects'); e[:] = copy.deepcopy(get(w, 'effects'))
        GN[0] += 1; r = '"#PWR%d"' % GN[0]; prop(q, 'Reference')[2] = r; I = get(q, 'instances'); I[1:] = [parse('(project "MIRA_Power" (path %s (reference %s) (unit 1)))' % (s.path(), r))]; s.r.append(q)
    def rmpw(s, *at):
        for x, y in at:
            k = [q for q in s.r if q[0] == 'symbol' and prop(q, 'Reference')[2].startswith('"#') and [round(float(v), 3) for v in get(q, 'at')[1:3]] == [x, y]]; assert len(k) == 1, (x, y, len(k)); s.r.remove(k[0])
    def bom(s, ref, on, dnp=None):
        q = s.sym(ref); get(q, 'in_bom')[1] = 'yes' if on else 'no'
        if dnp is not None: get(q, 'dnp')[1] = 'yes' if dnp else 'no'
    def notext(s, *old):
        for o in old: q = next(q for q in s.r if q[0] == 'text' and q[1].startswith('"' + o)); s.r.remove(q)
    def textat(s, ref, rx, ry, vx, vy, just, unit=1): q = s.sym(ref, unit); s.text(q, 'Reference', rx, ry, just); s.text(q, 'Value', vx, vy, just)
    def tp(s, ref, x, y, name, rot=0, fp='TestPoint_Pad_D1.0mm'):
        up = rot == 0; s.new('MIRA:TestPoint', ref, x, y, name, rot=rot, fp=fp, R=(0, -7.62 if up else 7.62), V=(0, -5.08 if up else 5.08), bom=False); q = s.r[-1]
        for k in ('Reference', 'Value'): prop(q, k); get(prop(q, k), 'at')[3] = '0'
    def save(s):
        caps = [q for q in s.r if q[0] == 'symbol' and get(q, 'lib_id')[1] in ('"Device:C"', '"Device:C_Polarized"')]; P = lambda q: [float(v) for v in get(q, 'at')[1:4]]
        for q in caps:                                       # captions must not touch the plates (half width 2.03 mm)
            x, y, r = P(q); near = any(0 < abs(P(z)[0] - x) < 12 and abs(P(z)[1] - y) < 3 for z in caps)
            for k in ('Reference', 'Value'):
                a = get(prop(q, k), 'at'); d = [float(a[1]) - x, float(a[2]) - y]
                if r in (0, 180) and abs(abs(d[0]) - 1.905) < .02 and not near: a[1] = F(x + (2.54 if d[0] > 0 else -2.54))
                if r in (90, 270):
                    o = [float(get(prop(q, z), 'at')[2]) - y for z in ('Reference', 'Value')]
                    if o[0] < 0 < o[1] and abs(d[1]) < 3.1: a[2] = F(y + (3.302 if d[1] > 0 else -3.302))
            if r in (90, 270) and all(float(get(prop(q, z), 'at')[2]) < y for z in ('Reference', 'Value')) and y - float(get(prop(q, 'Value'), 'at')[2]) < 3:
                for z in ('Reference', 'Value'): a = get(prop(q, z), 'at'); a[2] = F(float(a[2]) - .762)
        Sheet.save(s)
    def hideval(s, q): p = prop(q, 'Value'); e = get(p, 'effects'); e[:] = [z for z in e if z[0] != 'hide'] + [['hide', 'yes']]
TOP = dict(R=(0, -4.445), V=(0, -2.159)); ARR = dict(R=(0, -5.334), V=(0, -3.048)); ESD = dict(R=(-11.43, -5.08, 'left'), V=(-5.08, -5.08, 'left')); R6, C6, C4, R4 = 'R_0603_1608Metric', 'C_0603_1608Metric', 'C_0402_1005Metric', 'R_0402_1005Metric'
# ================================================================ slot, input, standby supply, fans
a = S('slot.kicad_sch'); a.val('Q101', 'IPD068N10N3G', 'C88066', 'IPD068N10N3GATMA1')
for r in ('Q102', 'Q105'): a.val(r, 'BSS138', 'C52895', 'BSS138')
a.val('R118', '63.4k 0.1%', 'C326723', 'RT0603BRD0763K4L'); a.val('R119', '20k 0.1%', 'C335084', 'ARG03BTC2002')
prop(a.sym('U101'), 'Footprint')[2] = '"MIRA:Texas_RGE0024H_VQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm"'
# fans: a protected high-side switch instead of the discrete one
for q in a.r:                                                # the card edge with one mask window over all fingers
    if q[0] == 'symbol' and prop(q, 'Footprint') and prop(q, 'Footprint')[2] == '"MIRA:DIMM288_CardEdge"': prop(q, 'Footprint')[2] = '"MIRA:DIMM288_CardEdge_OpenMask"'
a.drop('Q103', 'Q104', 'D103', 'R110', 'R111', 'C110'); a.rmpw((243.84, 208.28), (231.14, 213.36), (243.84, 243.84)); a.nohl('FAN_EN', 223.52, 203.2)
a.cut('wire', (190.5, 177.8, 238.76, 177.8), (185.42, 185.42, 185.42, 193.04), (185.42, 193.04, 226.06, 193.04), (220.98, 177.8, 220.98, 181.61), (220.98, 189.23, 220.98, 193.04), (203.2, 177.8, 203.2, 181.61), (203.2, 189.23, 203.2, 193.04), (226.06, 193.04, 231.14, 193.04), (238.76, 193.04, 243.84, 193.04),
    (243.84, 193.04, 243.84, 198.12), (223.52, 203.2, 236.22, 203.2), (231.14, 203.2, 231.14, 204.47), (231.14, 212.09, 231.14, 213.36), (175.26, 177.8, 175.26, 181.61), (175.26, 189.23, 175.26, 193.04), (175.26, 193.04, 185.42, 193.04))
a.cut('junction', (231.14, 203.2), (220.98, 177.8), (203.2, 193.04), (220.98, 193.04), (203.2, 177.8), (175.26, 177.8), (185.42, 193.04))
a.new('MIRA:TPS1H200A', 'U104', 195.58, 182.88, mir='y', R=(0, -11.43), V=(0, -8.89)); a.gnd(195.58, 193.04)
a.wire((210.82, 177.8), (223.52, 177.8), (238.76, 177.8)); a.new('Device:C', 'C113', 223.52, 172.72, '100n', fp=C6, lcsc='C14663'); a.wire((223.52, 176.53), (223.52, 177.8)); a.gnd(223.52, 168.91, 180); a.junction((223.52, 177.8))
a.wire((180.34, 185.42), (170.18, 185.42), (170.18, 186.69)); a.new('Device:C', 'C114', 170.18, 190.5, '470n', fp=C6, lcsc='C1623', R=(-1.905, -1.27, 'right'), V=(-1.905, 1.27, 'right')); a.gnd(170.18, 194.31)
a.wire((180.34, 187.96), (180.34, 189.23)); a.new('Device:R', 'R121', 180.34, 193.04, '2k 1%', fp=R4, lcsc='C4109', mpn='0402WGF2001TCE', R=(-1.905, -1.27, 'right'), V=(-1.905, 1.27, 'right')); a.gnd(180.34, 196.85)
a.wire((210.82, 182.88), (215.9, 182.88), (215.9, 185.42)); a.wire((210.82, 185.42), (215.9, 185.42), (218.44, 185.42)); a.junction((215.9, 185.42)); a.new('Device:R', 'R122', 222.25, 185.42, '10k', rot=90, fp=R6, lcsc='C25804', **TOP)
a.wire((226.06, 185.42), (238.76, 185.42), (254, 185.42)); a.hl('FAN_EN', 'input', 254, 185.42); a.junction((238.76, 185.42)); r = a.sym('R112'); a.move(r, 238.76, 190.5); a.wire((238.76, 185.42), (238.76, 186.69)); a.gnd(238.76, 194.31)
a.wire((210.82, 187.96), (213.36, 187.96), (213.36, 208.28), (223.52, 208.28), (254, 208.28)); a.hl('FAN_FLT_N', 'output', 254, 208.28); a.junction((223.52, 208.28)); a.new('Device:R', 'R123', 223.52, 203.2, '10k', fp=R6, lcsc='C25804'); a.wire((223.52, 207.01), (223.52, 208.28)); a.pw('+3V3_AON', 223.52, 199.39)
for o, y, n in (('High-side switch', 202.692, 'U104: protected high-side switch. R121 sets the limit to 1.0 A'), ('C110 slows', 204.851, '(budget 0.4 A). A shorted fan cable: the current stays at the limit,'), ('PWM is open drain', 207.01, 'C114 switches off after 0.15 s, the next FAN_EN edge restarts.')): z = a.note(o, n); get(z, 'at')[1:3] = ['142.24', F(y)]
a.addnote('U104: protected', 142.24, 209.169, 'RN101 and U105 keep 24 V on a TACH line away from the MCU.'); a.addnote('U104: protected', 142.24, 211.328, 'PWM is open drain: the fan pulls it up by itself.')
# PWM gate, TACH lines
a.cut('wire', (172.72, 233.68, 254, 233.68)); a.new('Device:R', 'R124', 190.5, 233.68, '10k', rot=90, fp=R6, lcsc='C25804', **TOP); a.wire((172.72, 233.68), (186.69, 233.68)); a.wire((194.31, 233.68), (243.84, 233.68), (254, 233.68)); a.gnd(243.84, 242.57); a.cut('wire', (243.84, 242.57, 243.84, 243.84))
a.cut('wire', (121.92, 256.54, 254, 256.54), (119.38, 261.62, 254, 261.62), (116.84, 266.7, 254, 266.7), (114.3, 271.78, 254, 271.78), (193.04, 248.92, 193.04, 256.54), (205.74, 248.92, 205.74, 261.62), (218.44, 248.92, 218.44, 266.7), (231.14, 248.92, 231.14, 271.78), (193.04, 241.3, 231.14, 241.3))
a.cut('junction', (193.04, 256.54), (205.74, 261.62), (218.44, 266.7), (231.14, 271.78), (218.44, 241.3), (205.74, 241.3)); a.rmpw((193.04, 241.3)); TX = (147.32, 157.48, 167.64, 177.8); TY = (256.54, 261.62, 266.7, 271.78); VX = (121.92, 119.38, 116.84, 114.3)
for i, r in enumerate(('R114', 'R115', 'R116', 'R117')): a.move(a.sym(r), TX[i], 245.11); a.wire((TX[i], 248.92), (TX[i], TY[i])); a.junction((TX[i], TY[i]))
a.wire((147.32, 241.3), (157.48, 241.3), (167.64, 241.3), (177.8, 241.3)); a.junction((157.48, 241.3), (167.64, 241.3)); a.pw('+3V3_AON', 147.32, 241.3, 0); UX = (213.36, 228.6, 223.52, 218.44); RNT = (1, 2, 3, 4)      # U105: 1 = TACH1, 6 = TACH2, 4 = TACH3, 3 = TACH4, the order of the lines on the board
for i in range(4): a.wire((VX[i], TY[i]), (TX[i], TY[i]), (190.5, TY[i])); a.wire((198.12, TY[i]), (UX[i], TY[i]), (254, TY[i])); a.junction((UX[i], TY[i])); a.wire((UX[i], 251.46), (UX[i], TY[i])); a.new('Device:R_Pack04_Split', 'RN101', 194.31, TY[i], '4x 10k', rot=90, unit=RNT[i], fp='R_Array_Convex_4x0402_Pad0.3mm', lcsc='C25725', mpn='4D02WGJ0103TCE', show=i == 0, **ARR)
u = [q for q in LIBS['MIRA'] if isinstance(q, list) and q[0] == 'symbol' and q[1] == '"USBLC6-4SC6"'][0]
a.new('MIRA:USBLC6-4SC6', 'U105', 220.98, 245.11, **ESD); a.pw('+3V3_AON', 207.01, 245.11, 90); a.gnd(234.95, 245.11, 90)
# front panel lines: clamp at the contact, then 100 Ohm
for y, n in ((124.46, 'IND_SDA'), (127, 'IND_SCL'), (129.54, 'IND_INT_N')): a.nohl(n, 93.98, y); a.cut('wire', (91.44, y, 93.98, y))
IY = {'IND_SDA': (124.46, 113.03, 215.9), 'IND_SCL': (127, 110.49, 220.98), 'IND_INT_N': (129.54, 107.95, 226.06)}; IU = (97.79, 92.71, 87.63); SH = {'IND_SDA': 'bidirectional', 'IND_SCL': 'input', 'IND_INT_N': 'output'}; RNI = (1, 2, 3)
for i, n in enumerate(('IND_SDA', 'IND_SCL', 'IND_INT_N')):
    y0, x0, y1 = IY[n]; a.wire((91.44, y0), (x0, y0), (x0, y1), (IU[i], y1), (69.85, y1)); a.junction((IU[i], y1)); a.wire((IU[i], 210.82), (IU[i], y1))
    a.new('Device:R_Pack04_Split', 'RN102', 66.04, y1, '4x 100', rot=270, unit=RNI[i], fp='R_Array_Convex_4x0402_Pad0.3mm', lcsc='C48442', mpn='4D02WGJ0101TCE', show=i == 0, **ARR); a.wire((62.23, y1), (50.8, y1)); a.hl(n, SH[n], 50.8, y1, 180)
a.new('Device:R_Pack04_Split', 'RN102', 66.04, 231.14, '4x 100', rot=270, unit=4, fp='R_Array_Convex_4x0402_Pad0.3mm', lcsc='C48442', mpn='4D02WGJ0101TCE', show=False); a.nc(62.23, 231.14); a.nc(69.85, 231.14)
a.new('MIRA:USBLC6-4SC6', 'U106', 90.17, 204.47, **ESD); a.nc(82.55, 210.82); a.pw('+3V3_AON', 76.2, 204.47, 90); a.gnd(104.14, 204.47, 90)
# clamps of the low rails, test points
for x, r, v, n, l, m in ((25.4, 'D106', 'SMBJ5.0A', '+5V', 'C61069', 'SMBJ5.0A-E3/52'), (43.18, 'D107', 'SMBJ3.3A', '+3V3', 'C5439946', 'SMBJ3.3A'), (60.96, 'D108', 'SMBJ3.3A', '+3V3_AON', 'C5439946', 'SMBJ3.3A')):
    a.new('Device:D_Zener', r, x, 243.84, v, rot=270, fp='D_SMB', lcsc=l, mpn=m); a.pw(n, x, 240.03); a.gnd(x, 247.65)
for i, l in enumerate(('Clamps at the slot contacts. If the', 'top switch of a converter fails', 'shorted they hold the rail until its', 'monitor pulls EFUSE_SHDN_N low.')): a.addnote('24V_IN uses contacts', 75.565, 240.03 + 2.159 * i, l)
a.note('PWR_EN = output', 'PWR_EN = output, high when all rails are good: the Zynq module may drive its outputs.')
for i, (r, n) in enumerate((('TP103', '+24V'), ('TP104', '+5V'), ('TP105', '+3V3'), ('TP106', '+18V'), ('TP107', '-18V'), ('TP108', '+3V3_AON'))): x = 20.32 + 12.7 * i; a.tp(r, x, 265.43, n.replace('+3V3_AON', 'AON'), fp='TestPoint_Pad_D1.%dmm' % (0 if r == 'TP104' else 5)); a.pw(n, x, 265.43, 180)
for i, r in enumerate(('TP109', 'TP110')): x = 96.52 + 7.62 * i; a.tp(r, x, 265.43, 'GND', fp='TestPoint_Pad_D1.5mm'); a.gnd(x, 265.43)
for q in [q for q in a.r if q[0] == 'symbol' and prop(q, 'Reference')[2].startswith('"TP')]: e = get(prop(q, 'Value'), 'effects'); e.append(['hide', 'yes']); get(prop(q, 'Reference'), 'at')[2] = F(265.43 - 5.08)
for t in ('Contacts per rail', '24V_IN 8,'): pass
# 24 V wire pads for the bench, bus LED, shutdown line
a.cut('wire', (149.86, 76.2, 149.86, 78.74)); a.wire((149.86, 76.2), (149.86, 78.74)); a.tp('TP101', 157.48, 76.2, '24V IN', fp='TestPoint_THTPad_D2.0mm_Drill1.0mm'); a.junction((157.48, 76.2)); a.tp('TP102', 137.16, 88.9, 'GND', fp='TestPoint_THTPad_D2.0mm_Drill1.0mm') if 0 else None
a.tp('TP102', 160.02, 99.06, 'GND', fp='TestPoint_THTPad_D2.0mm_Drill1.0mm'); a.gnd(160.02, 99.06)
a.new('Device:R', 'R126', 330.2, 82.55, '15k', fp=R6, lcsc='C22809', mpn='0603WAF1502T5E'); a.wire((330.2, 76.2), (330.2, 78.74)); a.junction((330.2, 76.2)); a.new('Device:LED', 'D109', 330.2, 91.44, 'green', rot=90, fp='LED_0603_1608Metric', lcsc='C2986030', mpn='19-217/G7C-AN1P2/6T', R=(2.54, -1.27, 'right'), V=(2.54, 1.27, 'right')); a.wire((330.2, 86.36), (330.2, 87.63)); a.gnd(330.2, 95.25)
a.cut('wire', (232.41, 127, 182.88, 127)); a.wire((232.41, 127), (194.31, 127), (185.42, 127), (182.88, 127)); a.junction((194.31, 127), (185.42, 127)); a.nohl('EFUSE_SHDN_N', 182.88, 127); a.hl('EFUSE_SHDN_N', 'bidirectional', 182.88, 127, 180)
a.new('Device:R', 'R125', 185.42, 121.92, '10k', fp=R6, lcsc='C25804', R=(-1.905, -1.27, 'right'), V=(-1.905, 1.27, 'right')); a.wire((185.42, 125.73), (185.42, 127)); a.pw('+3V3_AON', 185.42, 118.11)
a.new('Device:C', 'C115', 194.31, 121.92, '1n', fp=C4, lcsc='C106205', mpn='CC0402KRX7R9BB102', R=(-1.905, -1.27, 'right'), V=(-1.905, 1.27, 'right')); a.wire((194.31, 125.73), (194.31, 127)); a.gnd(194.31, 118.11, 180)
a.cut('no_connect', (365.76, 132.08)); a.wire((365.76, 132.08), (370.84, 132.08)); a.hl('EFUSE_SHDN_N', 'bidirectional', 370.84, 132.08)
a.note('EFUSE_SHDN_N low', 'EFUSE_SHDN_N low resets a latched fault. Monitor address 0x40, shunt 10 mOhm.'); a.addnote('EFUSE_SHDN_N low', 147.32, 139.827, 'The over-voltage alerts of U102, U202 and U204 pull the same line low. The firmware writes their limits at every power-up; from then on they act alone, within 3 ms.')
a.tp('TP111', 294.64, 106.68, 'PG_IN'); a.junction((294.64, 106.68))
for q in a.r:                                                # the standby supply reached over its frame and the 24 V wire crossed its title
    if q[0] == 'rectangle' and q[2][1] == '403.86': q[2][1] = '406.4'
get(a.note('4  Standby', '4  Standby 3.3 V (always on)'), 'at')[1] = '287.02'; a.save()
# ================================================================ +5 V and +3.3 V
d = S('digital.kicad_sch')
for i, (dy, en, vn) in enumerate(((0, 'EN_5V', '+5V'), (111.76, 'EN_3V3', '+3V3'))):
    Y = lambda v: round(v + dy, 3); g = lambda *w: tuple(round(v + (dy if k % 2 else 0), 3) for k, v in enumerate(w))
    d.cut('wire', g(68.58, 60.96, 93.98, 60.96)); d.wire((68.58, Y(60.96)), (73.66, Y(60.96)), (78.74, Y(60.96))); d.new('Device:R', ('R213', 'R214')[i], 82.55, Y(60.96), '10k', rot=90, fp=R6, lcsc='C25804', **TOP); d.wire((86.36, Y(60.96)), (93.98, Y(60.96)))
    # BIAS: filter 2.2 Ohm x 1 uF
    d.cut('wire', g(134.62, 68.58, 177.8, 68.58)); c = d.sym(('C229', 'C230')[i]); d.move(c, 157.48, Y(57.15)); d.rmpw((177.8, Y(55.88))); d.gnd(157.48, Y(53.34), 180)
    for k, (x, y) in {'Reference': (159.385, 55.88), 'Value': (159.385, 58.42)}.items(): d.text(c, k, x, Y(y), 'left')
    d.wire((134.62, Y(68.58)), (157.48, Y(68.58)), (167.64, Y(68.58))); d.wire((157.48, Y(60.96)), (157.48, Y(68.58))); d.junction((157.48, Y(68.58))); d.new('Device:R', ('R215', 'R216')[i], 171.45, Y(68.58), '2.2', rot=90, fp=R4, lcsc='C25101', R=(-2.286, 2.54), V=(3.302, 2.54)); d.wire((175.26, Y(68.58)), (177.8, Y(68.58)))
    # FB and the feed-forward capacitor take the rail after the shunt
    d.cut('wire', g(193.04, 63.5, 193.04, 64.77), g(203.2, 63.5, 203.2, 64.77)); d.cut('junction', g(193.04, 63.5), g(203.2, 63.5)); d.wire((193.04, Y(64.77)), (193.04, Y(55.88)), (203.2, Y(55.88)), (307.34, Y(55.88)), (307.34, Y(63.5))); d.wire((203.2, Y(55.88)), (203.2, Y(64.77))); d.junction((203.2, Y(55.88)), (307.34, Y(63.5)))
    d.cut('no_connect', g(314.96, 114.3)); d.wire((314.96, Y(114.3)), (320.04, Y(114.3))); d.hl('EFUSE_SHDN_N', 'bidirectional', 320.04, Y(114.3)); d.tp(('TP201', 'TP202')[i], 147.32, Y(78.74), ('PG_5V', 'PG_3V3')[i], rot=180); d.junction((147.32, Y(78.74)))
for n in list(range(208, 214)) + list(range(222, 228)): d.val('C%d' % n, '47u 10V', 'C432922', 'C3216X6S1A476MTJ00E')
d.setv(d.sym('C228'), '100n', 'C307331', 'CL05B104KB54PNC', 'C_0402_1005Metric')      # small: between the clamp of 5 V and the measuring place of 3.3 V
d.note('Inductor ripple', 'Inductor ripple 1.5 A at 30 V input. Soft start 22 nF, about 11 ms. EN is held low by 100k until the supervisor drives it. All 47u are X6S (105 C).'); d.note('Monitor address 0x41', 'Monitor address 0x41, shunt 10 mOhm (50 mV at 5 A). FB takes the rail after the shunt. U202 watches the rail: above 5.6 V its ALERT switches the 24 V bus off.')
d.note('Monitor address 0x42', 'Monitor address 0x42, shunt 10 mOhm. U204 watches the rail: above 3.8 V its ALERT switches the 24 V bus off.'); d.save()
# ================================================================ +18 V and -18 V
c = S('analog.kicad_sch'); c.relib('U303', 'MIRA:TPS54360B'); c.relib('U305', 'MIRA:LM2903B'); c.val('R316', '39k', 'C23153'); c.val('C324', '22n', 'C21122'); c.val('C325', '150p', 'C107038', 'CC0603JRNPO9BN151'); c.val('D302', 'VSSAF5M10', 'C5241914', 'VSSAF5M10-M3/H')
c.val('R318', '10k 0.1%', 'C95204', 'RT0603BRD0710KL'); c.val('R319', '75k 0.1%', 'C723587', 'RT0603BRD0775KL'); c.setv(c.sym('C307'), '10u 10V X7R', 'C1952580', 'CC0805KKX7R6BB106', 'C_0805_2012Metric')
c.val('R327', '2.2 DNP', 'C22939'); c.val('C334', '220p DNP', 'C106210'); c.bom('R327', False, True); c.bom('C334', False, True)
# the monitors switch both rails off
c.cut('no_connect', (294.64, 139.7), (63.5, 233.68)); c.wire((294.64, 139.7), (304.8, 139.7), (307.34, 139.7)); c.hl('ALERT_18_N', 'output', 307.34, 139.7); c.junction((304.8, 139.7)); c.new('Device:R', 'R330', 304.8, 144.78, '10k', fp=R6, lcsc='C25804'); c.wire((304.8, 139.7), (304.8, 140.97)); c.pw('+3V3_AON', 304.8, 148.59, 180)
c.wire((63.5, 233.68), (68.58, 233.68)); c.hl('ALERT_18_N', 'output', 68.58, 233.68); c.rmpw((69.85, 236.22), (86.36, 246.38)); c.pw('+3V3_AON', 69.85, 238.76, 180)
c.cut('wire', (69.85, 236.22, 74.93, 236.22), (82.55, 236.22, 86.36, 236.22), (86.36, 220.98, 86.36, 236.22), (86.36, 236.22, 86.36, 237.49), (86.36, 245.11, 86.36, 246.38)); c.cut('junction', (86.36, 236.22)); c.move(c.sym('R323'), 78.74, 238.76); c.move(c.sym('R324'), 86.36, 243.84)
c.wire((69.85, 238.76), (74.93, 238.76)); c.wire((82.55, 238.76), (86.36, 238.76)); c.wire((86.36, 220.98), (86.36, 238.76), (86.36, 240.03)); c.junction((86.36, 238.76)); c.gnd(86.36, 247.65); c.text(c.sym('Q301', 2), 'Reference', 107.95, 66.04, 'right')
c.cut('wire', (55.88, 190.5, 55.88, 213.36), (55.88, 213.36, 55.88, 215.9)); c.cut('junction', (55.88, 190.5)); c.wire((55.88, 215.9), (55.88, 210.82)); c.hl('VMON_N18', 'input', 55.88, 210.82, 90)
c.new('Device:C', 'C339', 361.95, 226.06, '10n', fp=C4, lcsc='C60133', mpn='CC0402KRX7R9BB103'); c.wire((361.95, 220.98), (361.95, 222.25)); c.junction((361.95, 220.98)); c.gnd(361.95, 229.87)
# spare damper of the switch node, LED of the -18 V rail
c.new('Device:R', 'R328', 223.52, 203.2, '10 DNP', fp='R_0805_2012Metric', lcsc='C17415', dnp=True, bom=False); c.new('Device:C', 'C338', 223.52, 212.09, '100p 100V DNP', fp=C6, lcsc='C107033', mpn='CC0603JRNPO0BN101', dnp=True, bom=False)
c.wire((220.98, 195.58), (223.52, 195.58), (223.52, 199.39)); c.junction((220.98, 195.58)); c.wire((223.52, 207.01), (223.52, 208.28)); c.wire((223.52, 215.9), (223.52, 246.38)); c.junction((223.52, 246.38))
c.cut('wire', (318.77, 246.38, 318.77, 226.06)); c.wire((318.77, 246.38), (318.77, 228.6), (318.77, 226.06)); c.junction((318.77, 228.6)); c.wire((318.77, 228.6), (314.96, 228.6)); c.new('Device:R', 'R329', 311.15, 228.6, '4.7k', rot=90, fp=R6, lcsc='C23162', **TOP)
c.new('Device:LED', 'D305', 302.26, 228.6, 'green', rot=180, fp='LED_0603_1608Metric', lcsc='C2986030', mpn='19-217/G7C-AN1P2/6T', R=(0, -5.588), V=(0, -3.302)); c.wire((306.07, 228.6), (307.34, 228.6)); c.gnd(298.45, 228.6, 270)
c.tp('TP301', 177.8, 152.4, 'PG_P18'); c.junction((177.8, 152.4)); c.tp('TP302', 388.62, 210.82, 'PG_N18', rot=180); c.junction((388.62, 210.82))
c.note('External buck-leg', 'External buck-leg transistors: 60 V, 77 mOhm at 4.5 V. R325, R326 slow them; R327, C334 are an empty place for a damper of SW1 (limit 40 V).')
c.note('The monitor measures', 'U304 (0x45) measures the input current; its VBUS reads VMON_N18.'); z = get(c.note('U304 (0x45)', 'U304 (0x45) measures the input current; its VBUS reads VMON_N18.'), 'at'); c.addnote('U304 (0x45)', float(z[1]), float(z[2]) + 2.159, 'R328, C338: empty place for a damper of the switch node.')
c.note('Good between', 'Good between -15.9 V and -20.0 V.'); c.note('VMON_N18 =', 'VMON_N18 = 0.99 x (3.34 V - (3.34 V + |V|) x 10k / 85k).'); c.note('At 18 V input: duty', 'At 18 V input: duty 0.51, inductor 2.6 A average, 3.0 A peak; U303 limits at 4.5 to 6.8 A.')
c.addnote('25 mOhm sets', 182.88, 53.975, 'U302 and U304 pull ALERT_18_N low when a rail leaves its limits: +18 V and -18 V switch off together. The firmware writes the limits after both rails are up; from then on this works alone.'); c.save()
# ================================================================ supervisor
m = open(H + '../libraries/MIRA.kicad_sym').read(); L = LIBS['MIRA']; u = next(q for q in L if isinstance(q, list) and q[0] == 'symbol' and q[1] == '"STM32G0B1RBT6"'); pins = next(q for q in u if isinstance(q, list) and q[0] == 'symbol')
NAME = {1: 'PC11', 2: 'PC12', 3: 'PC13', 4: 'PC14', 5: 'PC15', 10: 'PF0', 11: 'PF1', 13: 'PC0', 14: 'PC1', 15: 'PC2', 16: 'PC3', 19: 'PA2/ADC2', 20: 'PA3', 23: 'PA6', 24: 'PA7', 25: 'PC4', 26: 'PC5', 27: 'PB0', 28: 'PB1', 29: 'PB2', 32: 'PB12', 33: 'PB13', 34: 'PB14', 35: 'PB15', 40: 'PD8', 41: 'PD9', 43: 'PA11', 44: 'PA12', 47: 'PA15',
    50: 'PD0', 51: 'PD1', 52: 'PD2', 53: 'PD3', 54: 'PD4', 55: 'PD5', 56: 'PD6', 57: 'PB3', 58: 'PB4', 59: 'PB5', 62: 'PB8', 63: 'PB9', 64: 'PC10'}
RIGHT = {55.88: (59, 'input'), 53.34: (58, 'input'), 50.8: (57, 'input'), 48.26: (56, 'input'), 40.64: (53, 'input'), 38.1: (62, 'input'), 35.56: (54, 'input'), 33.02: (63, 'output'), 22.86: (52, 'input'), 20.32: (51, 'input'), 10.16: (50, 'input'), 5.08: (55, 'output'), 0: (21, 'output'), -2.54: (22, 'output'), -5.08: (2, 'output'),
    -12.7: (25, 'output'), -15.24: (36, 'output'), -17.78: (24, 'input'), -33.02: (4, 'bidirectional'), -35.56: (1, 'input'), -45.72: (14, 'output'), -55.88: (16, 'output')}
LEFT = {38.1: (11, 'input'), 35.56: (15, 'output'), -27.94: (29, 'input'), -45.72: (28, 'input'), -50.8: (27, 'input'), -55.88: (40, 'output')}; PO = {36: 'PA8/TIM1_CH1', 21: 'PA4', 22: 'PA5'}; BOT = [3, 5, 10, 13, 20, 23, 26, 32, 33, 34, 35, 41, 43, 44, 47, 64]
old = {int(get(p, 'number')[1].strip('"')): p for p in pins if isinstance(p, list) and p[0] == 'pin'}; taken = {n for n, _ in RIGHT.values()} | {n for n, _ in LEFT.values()} | set(BOT) | {19}
keep = [p for n, p in old.items() if n not in taken]; body = [p for p in pins if not (isinstance(p, list) and p[0] == 'pin')]
mk = lambda n, k, x, y, r: parse('(pin %s line (at %s %s %d) (length 2.54) (name "%s" (effects (font (size 1.016 1.016)))) (number "%d" (effects (font (size 1.016 1.016)))))' % (k, F(x), F(y), r, PO.get(n, NAME.get(n)), n))
for z in keep:                                               # VREF+ goes to the top, beside VDD
    if get(z, 'number')[1] == '"7"': get(z, 'at')[1:] = ['10.16', '63.5', '270']
new = [mk(n, k, 33.02, y, 180) for y, (n, k) in RIGHT.items()] + [mk(n, k, -33.02, y, 0) for y, (n, k) in LEFT.items()] + [mk(n, 'bidirectional', -17.78 + 2.54 * i, -63.5, 90) for i, n in enumerate(BOT)] + [mk(19, 'input', 25.4, -63.5, 90)]
pins[:] = body + keep + new; assert sorted(int(get(p, 'number')[1].strip('"')) for p in pins if isinstance(p, list) and p[0] == 'pin') == sorted(old), 'pins lost'
at = {}
for p in pins:
    if isinstance(p, list) and p[0] == 'pin': k = tuple(get(p, 'at')[1:3]); assert k not in at, (k, p[1]); at[k] = p
i = m.index('(symbol "STM32G0B1RBT6"'); j = m.index('\n', i); open(H + '../libraries/MIRA.kicad_sym', 'w').write(m[:i] + dump(u) + m[j:])
p = S('supervisor.kicad_sch'); p.lib('MIRA:STM32G0B1RBT6'); p.lib('MIRA:SWD_1x6')
q = p.sym('U401'); have = {z[1].strip('"') for z in q if isinstance(z, list) and z[0] == 'pin'}; assert len(have) == 64
p.r = [q for q in p.r if not (q[0] == 'no_connect' and get(q, 'at')[2] == '210.82')]
for i in range(len(BOT)): p.nc(104.14 + 2.54 * i, 210.82)
p.cut('no_connect', (154.94, 154.94), (45.72, 63.5)); p.wire((154.94, 165.1), (157.48, 165.1)); p.hl('FAN_FLT_N', 'input', 157.48, 165.1)
q = p.sym('R401'); p.text(q, 'Reference', 64.135, 89.535, 'right'); p.text(q, 'Value', 64.135, 91.821, 'right')
p.rmpw((88.9, 91.44)); p.wire((127, 81.28), (132.08, 81.28), (132.08, 83.82)); p.junction((127, 81.28))
# the programmer stops the watchdog: pin 6 of J401
p.drop('JP401'); p.rmpw((22.86, 116.84)); p.cut('wire', (22.86, 101.6, 22.86, 104.14), (22.86, 114.3, 22.86, 116.84)); p.wire((45.72, 63.5), (48.26, 63.5), (48.26, 76.2), (17.78, 76.2), (17.78, 101.6), (22.86, 101.6)); p.wire((48.26, 63.5), (71.12, 63.5), (71.12, 109.22), (88.9, 109.22)); p.junction((48.26, 63.5))
q = p.sym('C412'); p.move(q, 63.5, 72.39); p.cut('wire', (68.58, 68.58, 73.66, 68.58)); p.wire((63.5, 68.58), (73.66, 68.58)); p.rmpw((68.58, 76.2)); p.gnd(63.5, 76.2)
p.new('Device:R', 'R427', 66.04, 116.84, '100k', fp=R6, lcsc='C25803'); p.wire((66.04, 111.76), (66.04, 113.03)); p.junction((66.04, 111.76)); p.gnd(66.04, 120.65)
# temperature: two sensors
q = p.sym('R403'); p.move(q, 20.32, 120.65); p.rmpw((60.96, 115.57), (22.86, 138.43)); p.pw('+3V3_AON', 20.32, 116.84); p.move(p.sym('TH401'), 20.32, 133.35); p.cut('wire', (22.86, 127, 22.86, 128.27), (22.86, 128.27, 22.86, 129.54), (22.86, 137.16, 22.86, 138.43)); p.wire((20.32, 127), (20.32, 129.54)); p.gnd(20.32, 137.16); p.cut('wire', (60.96, 123.19, 60.96, 127)); p.cut('junction', (60.96, 127)); p.wire((20.32, 124.46), (20.32, 127)); p.junction((20.32, 127))
p.cut('wire', (88.9, 127, 22.86, 127)); p.wire((88.9, 127), (38.1, 127), (20.32, 127)); p.new('Device:C', 'C413', 38.1, 132.08, '10n', fp=C4, lcsc='C60133', mpn='CC0402KRX7R9BB103'); p.wire((38.1, 127), (38.1, 128.27)); p.junction((38.1, 127)); p.gnd(38.1, 135.89)
p.wire((147.32, 210.82), (147.32, 223.52), (157.48, 223.52), (165.1, 223.52), (172.72, 223.52), (172.72, 226.06)); p.junction((157.48, 223.52), (165.1, 223.52)); p.new('Device:R', 'R426', 157.48, 218.44, '10k 1%', fp=R6, lcsc='C25804'); p.wire((157.48, 222.25), (157.48, 223.52)); p.pw('+3V3_AON', 157.48, 214.63)
p.new('Device:C', 'C414', 165.1, 228.6, '10n', fp=C4, lcsc='C60133', mpn='CC0402KRX7R9BB103', R=(-1.905, -1.27, 'right'), V=(-1.905, 1.27, 'right')); p.wire((165.1, 223.52), (165.1, 224.79)); p.gnd(165.1, 232.41); p.new('Device:Thermistor_NTC', 'TH402', 172.72, 229.87, '10k NTC', fp=R4, lcsc='C77131', mpn='NCP15XH103F03RC', R=(3.175, -1.27, 'left'), V=(3.175, 1.27, 'left')); p.gnd(172.72, 233.68)
# PWR_EN has its own pull-down
p.nohl('PWR_EN', 83.82, 203.2); p.cut('wire', (88.9, 203.2, 83.82, 203.2)); p.wire((88.9, 203.2), (78.74, 203.2), (73.66, 203.2)); p.hl('PWR_EN', 'output', 73.66, 203.2, 180); p.junction((78.74, 203.2)); p.new('Device:R', 'R428', 78.74, 208.28, '100k', fp=R6, lcsc='C25803'); p.wire((78.74, 203.2), (78.74, 204.47)); p.gnd(78.74, 212.09)
# 10k in series with every permit node
RA = dict(rot=270, fp='R_Array_Convex_4x0402_Pad0.3mm', lcsc='C25725', mpn='4D02WGJ0103TCE', **ARR)
for y, k, xs in ((91.44, 1, (172.72, 208.28)), (93.98, 2, (177.8, 208.28)), (96.52, 3, (182.88, 208.28)), (99.06, 4, (187.96, 208.28))):
    p.cut('wire', (154.94, y, 208.28, y)); p.wire((154.94, y), (160.02, y)); p.wire((167.64, y), *[(x, y) for x in xs]); p.new('Device:R_Pack04_Split', 'RN401', 163.83, y, '4x 10k', unit=k, show=k == 1, **RA)
for y, k, xs in ((111.76, 1, (198.12, 203.2, 208.28)), (106.68, 2, (193.04, 208.28)), (124.46, 3, (241.3, 248.92)), (127, 4, (243.84, 248.92))):
    p.cut('wire', (154.94, y, xs[-1], y)); p.wire((154.94, y), (160.02, y)); p.wire((167.64, y), *[(x, y) for x in xs]); p.new('Device:R_Pack04_Split', 'RN402', 163.83, y, '4x 10k', unit=k, show=k in (2, 3), **RA)
p.cut('wire', (154.94, 109.22, 208.28, 109.22)); p.wire((154.94, 109.22), (173.99, 109.22)); p.wire((181.61, 109.22), (200.66, 109.22), (208.28, 109.22)); p.new('Device:R', 'R424', 177.8, 109.22, '10k', rot=90, fp=R6, lcsc='C25804', R=(3.302, -1.27, 'right'), V=(9.144, -1.27, 'right'))
q = p.sym('R415'); p.text(q, 'Reference', 180.975, 147.32, 'right'); p.text(q, 'Value', 180.975, 149.86, 'right')
p.cut('wire', (330.2, 109.22, 330.2, 137.16), (330.2, 137.16, 154.94, 137.16)); p.cut('junction', (330.2, 109.22)); p.wire((154.94, 137.16), (160.02, 137.16)); p.new('Device:R', 'R425', 163.83, 137.16, '10k', rot=90, fp=R6, lcsc='C25804', **TOP); p.wire((167.64, 137.16), (347.98, 137.16), (347.98, 109.22)); p.junction((347.98, 109.22))
# the Zynq watchdog: a latch that only a live Zynq sets again
f = p.sym('U406', 2); p.move(f, 218.44, 53.34); p.textat('U406', 228.6, 43.18, 228.6, 45.72, 'left', 2); p.rmpw((381, 220.98), (381, 241.3), (365.76, 242.57)); p.cut('wire', (368.3, 228.6, 365.76, 228.6), (365.76, 228.6, 365.76, 242.57), (368.3, 233.68, 365.76, 233.68), (165.1, 53.34, 165.1, 109.22)); p.cut('junction', (365.76, 233.68), (165.1, 109.22)); p.cut('no_connect', (393.7, 233.68), (393.7, 228.6))
p.pw('+3V3_AON', 205.74, 50.8, 90); p.pw('+3V3_AON', 218.44, 43.18); p.nc(231.14, 55.88); p.val('R422', '10k', 'C25804'); p.nohl('WDOG', 167.64, 58.42); p.wire((167.64, 58.42), (180.34, 58.42), (195.58, 58.42), (195.58, 55.88), (205.74, 55.88)); p.hl('WDOG', 'input', 180.34, 58.42, 270); p.junction((167.64, 58.42))
p.wire((177.8, 53.34), (185.42, 53.34), (185.42, 66.04), (218.44, 66.04), (218.44, 63.5)); p.junction((177.8, 53.34)); p.wire((231.14, 50.8), (236.22, 50.8), (236.22, 82.55), (200.66, 82.55), (200.66, 109.22)); p.junction((200.66, 109.22))
q = p.sym('R413'); p.move(q, 228.6, 73.66); p.rmpw((205.74, 68.58)); p.cut('wire', (205.74, 68.58, 205.74, 69.85), (205.74, 77.47, 205.74, 78.74), (205.74, 78.74, 203.2, 78.74)); p.pw('+3V3_AON', 228.6, 68.58); p.wire((228.6, 68.58), (228.6, 69.85)); p.wire((228.6, 77.47), (228.6, 78.74), (203.2, 78.74))
for q in p.r:
    if q[0] == 'text' and get(q, 'at')[1] == '228.6' and float(get(q, 'at')[2]) < 60: get(q, 'at')[1] = '241.3'
p.tp('TP401', 359.41, 109.22, 'ARM_OK'); p.junction((359.41, 109.22)); p.tp('TP403', 294.64, 127, 'PERMIT'); p.junction((294.64, 127))
# STOP: one buffer per loop, a gate of its own for +18 V and -18 V
p.drop('U407'); W = 'MIRA:74LVC1G17'; BT = dict(R=(0, -7.112), V=(0, -4.572)); PT = dict(R=(-5.715, -1.27, 'right'), V=(0, 0)); p.new(W, 'U407', 274.32, 171.45, **BT); p.new(W, 'U409', 274.32, 189.23, **BT); p.new(W, 'U407', 299.72, 231.14, unit=2, **PT); p.new(W, 'U409', 360.68, 231.14, unit=2, **PT)
p.cut('wire', (320.04, 163.83, 320.04, 181.61), (320.04, 181.61, 330.2, 181.61), (289.56, 171.45, 289.56, 184.15), (289.56, 184.15, 330.2, 184.15), (294.64, 189.23, 327.66, 189.23), (327.66, 189.23, 330.2, 189.23), (327.66, 189.23, 327.66, 186.69), (327.66, 186.69, 330.2, 186.69), (350.52, 185.42, 358.14, 185.42)); p.cut('junction', (327.66, 189.23)); p.nohl('EN_18', 358.14, 185.42)
p.move(p.sym('U405', 2), 347.98, 172.72); p.wire((320.04, 163.83), (320.04, 168.91), (337.82, 168.91))
for y, n in ((171.45, 'ALERT_18_N'), (173.99, 'PG_5V'), (176.53, 'PG_3V3')): p.wire((337.82, y), (335.28, y)); p.hl(n, 'input', 335.28, y, 180)
p.new('MIRA:74LVC1G11', 'U408', 378.46, 185.42, mir='x', R=(0, -9.652), V=(0, -7.112)); p.new('MIRA:74LVC1G11', 'U408', 330.2, 231.14, unit=2, **PT); p.wire((358.14, 172.72), (363.22, 172.72), (363.22, 182.88), (368.3, 182.88)); p.wire((289.56, 171.45), (289.56, 185.42), (368.3, 185.42)); p.wire((294.64, 189.23), (365.76, 189.23), (365.76, 187.96), (368.3, 187.96))
p.wire((388.62, 185.42), (391.16, 185.42)); p.hl('EN_18', 'output', 391.16, 185.42); p.tp('TP402', 389.89, 185.42, 'EN_18'); p.junction((389.89, 185.42))
# logic supplies: every capacitor beside its own chip
for r, x in (('C407', 218.44), ('C408', 248.92), ('C406', 279.4)): p.move(p.sym(r), x, 231.14)
for y in (223.52, 238.76): p.wire((309.88, y), (330.2, y), (340.36, y), (360.68, y), (370.84, y)); p.junction((309.88, y), (330.2, y), (340.36, y), (360.68, y))
for r in ('U407', 'U408', 'U409'): p.hideval(p.sym(r, 2))
for r, x in (('C415', 340.36), ('C416', 370.84)): p.new('Device:C', r, x, 231.14, '100n', fp=C4, lcsc='C307331', mpn='CL05B104KB54PNC'); p.wire((x, 223.52), (x, 227.33)); p.wire((x, 234.95), (x, 238.76))
p.note('4  Logic supplies', '4  Logic supplies')
p.note('Rails turn on', 'Rails turn on in this order: +5V, +3V3, then +18V and -18V together (one request, PC12). A supervisor reset'); p.note('Supervisor watchdog', 'Supervisor watchdog: 1.6 s. Pin 6 of J401 to ground stops it while debugging; the firmware sees that on PF1.')
p.note('EFUSE_SHDN_N is driven', 'EFUSE_SHDN_N is driven as open drain only: the monitors U102, U202, U204 pull the same line.'); p.note('Reset can leave', 'RN401, RN402, R424, R425: 10k between the MCU and every permit node, so a damaged or wrongly set pin'); p.note('UCPD1_STROBE', 'cannot hold the permit. ROM bootloader: it drives none of PB9, PC12, PC14, PD5 (permit, +-18 V, 24 V bus).')
p.note('Conditions: 24 V', 'Conditions: 24 V bus, +5V, +3V3, +18V and -18V in range; Zynq alive: U403 clears U406B when WDOG has no falling edge for 150 ms,'); p.note('no FAULT_N', 'only the next WDOG edge sets it again; no FAULT_N from any card; supervisor running (SUP_OK, PB9); both STOP loops closed.')
p.note('The supervisor sets', 'The supervisor sets the latch with a rising edge on ARM_REQ (PD5). While any condition is false the edge has no effect.')
for q in p.r:                                                # TACH1 comes to PC9 and TACH4 to PC6 (TIM3 channels 4 to 1): the four lines do not cross on the board
    if q[0] == 'hierarchical_label' and q[1] in ('"TACH1"', '"TACH2"', '"TACH3"', '"TACH4"'): q[1] = '"TACH%d"' % (5 - int(q[1][5]))
p.note('STOP clears', 'STOP clears the permit (U405A) and by a separate gate (U408) switches off +18 V and -18 V, without firmware. One buffer per loop.'); p.note('of the supervisor', 'U405B: request of the supervisor (PC12), no alert from the monitors of +18 V and -18 V, +5V and +3V3 good.'); p.save()
# ================================================================ root
r = Sheet('MIRA_Power.kicad_sch'); sh = {prop(q, 'Sheetfile')[2].strip('"'): q for q in r.r if q[0] == 'sheet'}
def spin(f, n, k, x, y, rot): q = sh[f]; q.append(parse('(pin "%s" %s (at %s %s %d) (uuid %s) (effects (font (size 1.27 1.27)) (justify %s)))' % (n, k, F(x), F(y), rot, uid(), 'right' if rot == 0 else 'left')))
spin('slot.kicad_sch', 'FAN_FLT_N', 'output', 81.28, 121.92, 0); spin('supervisor.kicad_sch', 'FAN_FLT_N', 'input', 111.76, 121.92, 180); r.wire((81.28, 121.92), (111.76, 121.92))
spin('analog.kicad_sch', 'ALERT_18_N', 'output', 218.44, 101.6, 180); spin('supervisor.kicad_sch', 'ALERT_18_N', 'input', 172.72, 101.6, 0); r.wire((172.72, 101.6), (218.44, 101.6))
spin('digital.kicad_sch', 'EFUSE_SHDN_N', 'bidirectional', 218.44, 71.12, 180); r.cut('wire', (81.28, 129.54, 111.76, 129.54)); r.wire((81.28, 129.54), (99.06, 129.54), (111.76, 129.54)); r.wire((99.06, 129.54), (99.06, 152.4), (208.28, 152.4), (208.28, 71.12), (218.44, 71.12)); r.junction((99.06, 129.54))
for f in ('slot.kicad_sch', 'supervisor.kicad_sch'):
    for z in sh[f]:
        if isinstance(z, list) and z[0] == 'pin' and z[1] == '"EFUSE_SHDN_N"' and f == 'slot.kicad_sch': z[2] = 'bidirectional'
r.note('    +24V -> TPS552882', '    +24V -> TPS552882 (buck-boost) -> +18V, 1.2 A          +24V -> TPS54360B (inverting) -> -18V, 1.2 A'); r.note('    +24V -> P-channel', '    +24V -> TPS1H200A (limit 1 A) -> FAN_24V')
r.note('Input: reverse', 'Input: reverse polarity, over-voltage, under-voltage, overload (latched).'); r.addnote('ARM_OK is cleared', 17.78, 195.707, 'Over-voltage of +5V or +3V3 switches the 24 V bus off. The firmware writes the limits once after power-up.'); r.note('ARM_OK is cleared', 'ARM_OK is cleared by any rail fault, FAULT_N, STOP, or a stopped watchdog. STOP also switches off +18 V and -18 V.'); r.save()
f = H + 'MIRA_Power.kicad_pro'; t = open(f).read(); assert '"VERSION": "0.5.0"' in t; open(f, 'w').write(t.replace('"VERSION": "0.5.0"', '"VERSION": "0.6.0"'))
