#!/usr/bin/env python3
"""sch_3112.py : one-time edit of the Power sheets after the review of 31.12.2026 (0.2.0 -> 0.3.0). Edits the files in place, does not regenerate them."""
import re, sys, uuid, copy, os
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../hardware/Power/'); ROOT = '14432c64-3258-5471-95dc-97427ed1a8e6'
TK = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+'); NS = uuid.UUID(ROOT); n = [0]
def parse(t):
    st = [[]]
    for m in TK.finditer(t):
        k = m.group()
        if k == '(': st.append([])
        elif k == ')': x = st.pop(); st[-1].append(x)
        else: st[-1].append(k)
    return st[0][0]
def dump(x): return x if isinstance(x, str) else '(' + ' '.join(map(dump, x)) + ')'
def get(x, k): return next((q for q in x if isinstance(q, list) and q[0] == k), None)
def prop(s, k): return next((q for q in s if isinstance(q, list) and q[0] == 'property' and q[1] == '"%s"' % k), None)
def uid(): n[0] += 1; return '"%s"' % uuid.uuid5(NS, 'review3112-%d' % n[0])
E = lambda s: '"' + s + '"'
F = lambda v: ('%.4f' % v).rstrip('0').rstrip('.')
class Sheet:
    def __init__(s, f): s.f = H + f; s.r = parse(open(s.f).read())
    def sym(s, ref, unit=1): return next(q for q in s.r if q[0] == 'symbol' and prop(q, 'Reference')[2] == E(ref) and get(q, 'unit')[1] == str(unit))
    def fresh(s, q):
        for k in ('uuid',): get(q, k)[1] = uid()
        for p in q:
            if p[0] == 'pin': get(p, 'uuid')[1] = uid()
    def move(s, q, x, y, rot=None):
        a = get(q, 'at'); dx, dy = x - float(a[1]), y - float(a[2]); a[1], a[2] = F(x), F(y)
        if rot is not None: a[3] = str(rot)
        for p in q:
            if p[0] == 'property': b = get(p, 'at'); b[1], b[2] = F(float(b[1]) + dx), F(float(b[2]) + dy)
    def text(s, q, k, x, y, just): p = prop(q, k); a = get(p, 'at'); a[1], a[2], a[3] = F(x), F(y), '90' if get(q, 'at')[3] in ('90', '270') else '0'; e = get(p, 'effects'); e[:] = [z for z in e if z[0] != 'justify'] + ([['justify', just]] if just else [])
    def add(s, like, ref, val, x, y, fp=None, lcsc=None, mpn=None, rot=None, side='right', dnp=False):
        q = copy.deepcopy(s.sym(like)); s.fresh(q); s.move(q, x, y, rot); prop(q, 'Reference')[2] = E(ref); s.setv(q, val, lcsc, mpn, fp)
        for i in get(q, 'instances')[1:]: get(get(i, 'path'), 'reference')[1] = E(ref)
        if side == 'right': s.text(q, 'Reference', x + 1.905, y - 1.27, 'left'); s.text(q, 'Value', x + 1.905, y + 1.27, 'left')
        elif side == 'left': s.text(q, 'Reference', x - 1.905, y - 1.27, 'right'); s.text(q, 'Value', x - 1.905, y + 1.27, 'right')
        elif side == 'top': s.text(q, 'Reference', x, y - 5.08, None); s.text(q, 'Value', x, y - 2.54, None)
        if dnp: get(q, 'dnp')[1] = 'yes'
        s.r.append(q); return q
    def setv(s, q, val, lcsc=None, mpn=None, fp=None):
        prop(q, 'Value')[2] = E(val)
        if fp: prop(q, 'Footprint')[2] = E('MIRA:' + fp)
        if lcsc: prop(q, 'LCSC')[2] = E(lcsc)
        m = prop(q, 'MPN')
        if m is not None: m[2] = E(mpn or '')
        elif mpn: p = copy.deepcopy(prop(q, 'LCSC')); p[1], p[2] = E('MPN'), E(mpn); q.insert(q.index(prop(q, 'LCSC')) + 1, p)
    def val(s, ref, val, lcsc, mpn=None): s.setv(s.sym(ref), val, lcsc, mpn)
    def gnd(s, x, y, rot=0):
        q = copy.deepcopy(next(q for q in s.r if q[0] == 'symbol' and get(q, 'lib_id')[1] == '"power:GND"' and get(q, 'at')[3] == '0')); s.fresh(q); s.move(q, x, y, rot); GN[0] += 1; r = '"#PWR%d"' % GN[0]
        prop(q, 'Reference')[2] = r
        for i in get(q, 'instances')[1:]: get(get(i, 'path'), 'reference')[1] = r
        s.r.append(q)
    def wire(s, *p):
        for a, b in zip(p, p[1:]): s.r.append(parse('(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))' % (F(a[0]), F(a[1]), F(b[0]), F(b[1]), uid())))
    def junction(s, *p):
        for a in p: s.r.append(parse('(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid %s))' % (F(a[0]), F(a[1]), uid())))
    def nc(s, x, y): s.r.append(parse('(no_connect (at %s %s) (uuid %s))' % (F(x), F(y), uid())))
    def cut(s, kind, *p):
        for a in p:
            a = [round(float(v), 3) for v in a]
            for q in s.r:
                if q[0] != kind: continue
                w = [round(float(v), 3) for z in get(q, 'pts')[1:] for v in z[1:3]] if kind == 'wire' else [round(float(v), 3) for v in get(q, 'at')[1:3]]
                if w == a or kind == 'wire' and w[2:] + w[:2] == a: s.r.remove(q); break
            else: sys.exit('nothing to cut: %s %s %s' % (s.f, kind, a))
    def note(s, old, new):
        q = next(q for q in s.r if q[0] == 'text' and q[1].startswith('"' + old)); q[1] = E(new); return q
    def addnote(s, like, x, y, t): q = copy.deepcopy(next(q for q in s.r if q[0] == 'text' and q[1].startswith('"' + like))); get(q, 'at')[1:3] = [F(x), F(y)]; q[1] = E(t); get(q, 'uuid')[1] = uid(); s.r.append(q)
    def save(s):
        i = next((k for k, q in enumerate(s.r) if q[0] == 'sheet_instances'), None); t = get(s.r, 'title_block'); d = get(t, 'date'); d[1] = '"2026-12-31"'
        tail = [q for q in s.r if q[0] in ('sheet_instances', 'embedded_fonts')]; s.r = [q for q in s.r if q not in tail] + tail; open(s.f, 'w').write('(kicad_sch\n' + '\n'.join('\t' + dump(q) for q in s.r[1:]) + '\n)\n')
GN = [200]
# ---- slot, input, standby supply, fans
a = Sheet('slot.kicad_sch')
a.add('C106', 'C110', '22n 50V', 175.26, 185.42, lcsc='C21122', mpn='CL10B223KB8NNNC', side='left')
a.wire((175.26, 177.8), (175.26, 181.61)); a.wire((175.26, 189.23), (175.26, 193.04), (185.42, 193.04)); a.junction((175.26, 177.8), (185.42, 193.04))
a.val('R110', '22k', 'C31850'); a.val('R111', '47k', 'C25819')
a.note('PWM is open drain', 'C110 slows the gate: the inrush into the 20 uF of the mainboard stays near 0.3 A.'); a.addnote('C110 slows', 144.78, 166.878, 'PWM is open drain, the fan pulls it up by itself.')
a.add('C106', 'C111', '100n 100V', 220.98, 87.63, lcsc='C113803', mpn='CC0603KRX7R0BB104', side='left'); a.gnd(220.98, 83.82, 180); a.junction((220.98, 91.44)); q = a.sym('C102'); a.text(q, 'Reference', 208.905, 78.74, 'right'); a.text(q, 'Value', 208.905, 81.28, 'right')
q = a.sym('C107'); a.move(q, 299.72, 199.39); a.text(q, 'Reference', 297.815, 198.12, 'right'); a.text(q, 'Value', 297.815, 200.66, 'right')
g = next(q for q in a.r if q[0] == 'symbol' and get(q, 'at')[1:3] == ['304.8', '205.74']); a.move(g, 299.72, 205.74)
a.cut('wire', (304.8, 193.04, 304.8, 195.58), (304.8, 203.2, 304.8, 205.74)); a.cut('junction', (304.8, 193.04)); a.wire((299.72, 193.04), (299.72, 195.58)); a.wire((299.72, 203.2), (299.72, 205.74)); a.junction((299.72, 193.04), (314.96, 193.04))
a.add('C106', 'C112', '100n 100V', 314.96, 199.39, lcsc='C113803', mpn='CC0603KRX7R0BB104', side='left'); a.wire((314.96, 193.04), (314.96, 195.58)); a.wire((314.96, 203.2), (314.96, 205.74)); a.gnd(314.96, 205.74)
a.val('L101', '22uH 1.8A', 'C83454', 'SWPA6045S220MT'); a.save()
# ---- +5 V and +3.3 V
d = Sheet('digital.kicad_sch')
d.val('R202', '100k 0.1%', 'C855559', 'AT0603BRD07100KL'); d.val('R208', '100k 0.1%', 'C855559', 'AT0603BRD07100KL'); d.val('R203', '24.9k 0.1%', 'C861775', 'RT0603BRE0724K9L'); d.val('R209', '42.2k 0.1%', 'C861398', 'RT0603BRD0742K2L')
for c in ('C207', 'C221'): d.val(c, '47p', 'C105622', 'CC0603JRNPO9BN470')
d.note('1.006 V x (1 + 100k / 24.9k)', '1.006 V x (1 + 100k / 24.9k) = 5.05 V, 4.94 to 5.11 V with 0.1% resistors, 5 A. Budget: 2.4 A typical, 3.6 A maximum.')
d.note('1.006 V x (1 + 100k / 43.2k)', '1.006 V x (1 + 100k / 42.2k) = 3.39 V, 3.32 to 3.43 V with 0.1% resistors: the chips on the AFE cards still get 3.19 V. Budget: 1.0 A typical, 1.7 A maximum, required 2.5 A.'); d.save()
# ---- +18 V and -18 V
c = Sheet('analog.kicad_sch')
c.cut('wire', (96.52, 83.82, 96.52, 48.26), (101.6, 83.82, 101.6, 68.58)); c.wire((96.52, 83.82), (96.52, 80.01)); c.wire((96.52, 72.39), (96.52, 48.26)); c.wire((101.6, 83.82), (101.6, 80.01)); c.wire((101.6, 72.39), (101.6, 68.58))
c.add('R307', 'R325', '2.2', 96.52, 76.2, fp='R_0402_1005Metric', lcsc='C25101', side='left'); c.add('R307', 'R326', '1', 101.6, 76.2, fp='R_0402_1005Metric', lcsc='C25086', side='right')
c.wire((114.3, 58.42), (86.36, 58.42)); c.add('R307', 'R327', '2.2 DNP', 86.36, 62.23, fp='R_0603_1608Metric', lcsc='', side='left', dnp=True); c.add('C306', 'C334', '470p DNP', 86.36, 69.85, fp='C_0603_1608Metric', lcsc='', side='left', dnp=True); c.gnd(86.36, 73.66)
q = c.sym('R304'); c.text(q, 'Reference', 193.675, 102.87, 'right'); c.text(q, 'Value', 193.675, 105.41, 'right')
c.add('C333', 'C335', '100n 50V', 200.66, 102.87, lcsc='C307331', mpn='CL05B104KB54PNC'); c.wire((200.66, 106.68), (213.36, 106.68)); c.junction((200.66, 99.06), (213.36, 106.68))
q = c.add('C333', 'C336', '100n 50V', 205.74, 86.36, lcsc='C307331', mpn='CL05B104KB54PNC', rot=90, side='top'); c.wire((201.93, 86.36), (201.93, 91.44)); c.wire((209.55, 86.36), (209.55, 93.98)); c.junction((201.93, 91.44), (209.55, 93.98))
c.add('D303', 'D304', 'SS34', 391.16, 102.87); c.gnd(391.16, 106.68); c.wire((386.08, 99.06), (391.16, 99.06)); c.junction((386.08, 99.06))
c.val('L301', '6.8uH 8.5A', 'C167231', 'FXL1040-6R8-M'); c.val('D302', 'SSL310', 'C41410773', 'SSL310'); c.val('R317', '62k 1%', 'C23221')
c.note('External buck-leg', 'External buck-leg transistors: 60 V, 77 mOhm at 4.5 V. R325, R326 slow them; R327, C334 are a spare damper of SW1 (limit 40 V).')
c.note('Good between', 'Good between -16.0 V and -20.1 V.')
for q in c.r:
    if q[0] == 'hierarchical_label' and q[1] in ('"EN_P18"', '"EN_N18"'): q[1] = '"EN_18"'
c.save()
# ---- supervisor
p = Sheet('supervisor.kicad_sch')
p.val('R413', '1k', 'C21190'); p.val('R418', '1k', 'C21190'); p.val('R420', '1k', 'C21190')
p.cut('no_connect', (162.56, 48.26)); p.wire((162.56, 48.26), (165.1, 48.26), (165.1, 53.34))
p.add('C410', 'C412', '100n', 68.58, 72.39, side='left'); p.wire((68.58, 68.58), (73.66, 68.58)); p.junction((73.66, 68.58)); p.gnd(68.58, 76.2)
p.cut('no_connect', (350.52, 231.14)); p.cut('wire', (330.2, 227.33, 327.66, 227.33), (327.66, 227.33, 327.66, 242.57), (330.2, 229.87, 327.66, 229.87), (330.2, 232.41, 327.66, 232.41), (330.2, 234.95, 327.66, 234.95), (154.94, 152.4, 157.48, 152.4), (154.94, 154.94, 157.48, 154.94))
p.cut('junction', (327.66, 229.87), (327.66, 232.41), (327.66, 234.95)); p.r.remove(next(q for q in p.r if q[0] == 'symbol' and get(q, 'at')[1:3] == ['327.66', '242.57']))
for q in [q for q in p.r if q[0] == 'hierarchical_label' and q[1] in ('"EN_P18"', '"EN_N18"')]:
    if q[1] == '"EN_N18"': p.r.remove(q)
    else: q[1] = '"EN_18"'; get(q, 'at')[1:3] = ['358.14', '185.42']
p.nc(154.94, 154.94); p.move(p.sym('U405', 2), 340.36, 185.42)
p.wire((154.94, 152.4), (175.26, 152.4), (175.26, 157.48), (320.04, 157.48), (320.04, 163.83), (320.04, 181.61), (330.2, 181.61)); p.wire((320.04, 163.83), (312.42, 163.83)); p.junction((320.04, 163.83))
p.add('R417', 'R423', '100k', 312.42, 167.64, side='left'); p.gnd(312.42, 171.45)
p.wire((289.56, 171.45), (289.56, 184.15), (330.2, 184.15)); p.junction((289.56, 171.45)); p.wire((294.64, 189.23), (327.66, 189.23), (330.2, 189.23)); p.wire((327.66, 189.23), (327.66, 186.69), (330.2, 186.69)); p.junction((294.64, 189.23), (327.66, 189.23)); p.wire((350.52, 185.42), (358.14, 185.42))
p.note('3  STOP loops', '3  STOP in hardware'); p.note('4  Logic supplies', '4  Logic supplies and the spare flip-flop')
for i, (o, t) in enumerate((('An open loop', 'An open loop, a short to ground and an unplugged cable all read as STOP. Filter 1k x 100n = 0.1 ms, contact current 3.3 mA.'),
        ('cable all read', 'STOP clears the permit and also switches off +18 V and -18 V without firmware: U405B passes the request'), ('4.7k gives', 'of the supervisor (PA6) only while both loops are closed.'))): q = p.note(o, t); get(q, 'at')[1:3] = ['269.24', F(198.12 + 2.159 * i)]
p.note('Rails turn on', 'Rails turn on in this order: +5V, +3V3, then +18V and -18V together (one request, PA6). A supervisor reset'); p.save()
# ---- root
r = Sheet('MIRA_Power.kicad_sch'); r.cut('wire', (172.72, 101.6, 218.44, 101.6))
for q in r.r:
    if q[0] != 'sheet': continue
    for z in [z for z in q if isinstance(z, list) and z[0] == 'pin']:
        if z[1] == '"EN_N18"': q.remove(z)
        elif z[1] == '"EN_P18"': z[1] = '"EN_18"'
r.note('ARM_OK is cleared', 'ARM_OK is cleared by any rail fault, FAULT_N, STOP, or a stopped watchdog. STOP also switches off +18 V and -18 V.'); r.save()
f = H + 'MIRA_Power.kicad_pro'; t = open(f).read(); assert '"VERSION": "0.2.0"' in t; open(f, 'w').write(t.replace('"VERSION": "0.2.0"', '"VERSION": "0.3.0"'))
