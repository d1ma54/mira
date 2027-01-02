#!/usr/bin/env python3
"""sch_080.py : one-time edit of the Power sheets, 0.7.1 -> 0.8.0: a limiter (TPS259474L) in series with +5V and +3V3, so that a shorted top transistor inside U201 or U203 cannot reach the slot.
Uses the helpers of sch_071.py. Edits the files in place, does not regenerate them."""
import os, json
H0 = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(H0, 'sch_071.py')).read(); T = T[:T.index('# ================================================================ slot: a capacitor')]
for a, b in (('round3-%d', 'limit080-%d'), ('GN = [800]', 'GN = [900]')): assert T.count(a) == 1, a; T = T.replace(a, b)
exec(T)
YA, TI, PS = 'Yageo', 'Texas Instruments', 'PSA'
PARTS.update({'C2864845': ['TPS259474LRPWR', TI], 'C4144857': ['PE1206DRM470R01L', YA], 'C136968': ['RT0603BRD0724K3L', YA], 'C705776': ['RT0603BRD0741K2L', YA], 'C190095': ['RT0402BRD0710KL', YA], 'C852723': ['RT0402BRD0732K4L', YA],
    'C2692975': ['PTFR0402B3K32N9', 'Resistor.Today'], 'C517755': ['TC0250B1742TCC', 'UniOhm'], 'C2692758': ['PTFR0402B2K49N9', 'Resistor.Today'], 'C25782': ['0402WGF3903TCE', 'UNI-ROYAL'], 'C52923': ['CL05A105KA5NQNC', 'Samsung Electro-Mechanics'],
    'C852927': ['RT0402BRD07825RL', YA], 'C852624': ['RT0402BRD071KL', YA], 'C61069': ['SMBJ5.0A-E3/52', 'Vishay'], 'C5439946': ['SMBJ3.3A', 'BORN'], 'C283866': ['SMF3.3A', 'MDD (Microdiode)'], 'C106861': ['CC0402KRX7R9BB222', YA]})
d = M('digital.kicad_sch'); R4 = 'R_0402_1005Metric'; LE, RI = dict(R=(-1.905, -1.27, 'right'), V=(-1.905, 1.27, 'right')), dict(R=(1.905, -1.27, 'left'), V=(1.905, 1.27, 'left')); CL, CR = dict(R=(-2.54, -1.27, 'right'), V=(-2.54, 1.27, 'right')), dict(R=(2.54, -1.27, 'left'), V=(2.54, 1.27, 'left'))
def res(ref, x, y, val, c, **k): d.new('Device:R', ref, x, y, val, fp=R4, lcsc=c, mpn=PARTS[c][0], **(k or RI))
def cap(ref, x, y, val, c, **k): d.new('Device:C', ref, x, y, val, fp=C4, lcsc=c, mpn=PARTS[c][0], **(k or CR))
def gsym(x, y): return next(q for q in d.r if q[0] == 'symbol' and prop(q, 'Reference')[2].startswith('"#') and [round(float(v), 2) for v in get(q, 'at')[1:3]] == [round(x, 2), round(y, 2)])
for Y, rail, pg, u, shunt, bulk, led, fb, cs, rs in (
    (63.5, '+5V', 'PG_5V', 'U207', 'R205', 'C213', ('R206', 'D201'), ('R203', 'C136968', '24.3k 0.1%'), ('C233', 'C234', 'C235', 'C236'), (('R219', '32.4k 0.1%', 'C852723'), ('R220', '3.32k 0.1%', 'C2692975'), ('R221', '10k 0.1%', 'C190095'), ('R222', '825', 'C852927'), ('R223', '390k', 'C25782'))),
    (175.26, '+3V3', 'PG_3V3', 'U208', 'R211', 'C227', ('R212', 'D202'), ('R209', 'C705776', '41.2k 0.1%'), ('C237', 'C238', 'C239', 'C240'), (('R224', '17.4k 0.1%', 'C517755'), ('R225', '2.49k 0.1%', 'C2692758'), ('R226', '10k 0.1%', 'C190095'), ('R227', '1k', 'C852624'), ('R228', '390k', 'C25782')))):
    d.order(shunt, 'C4144857', '10m 0.5%', 'R_1206_3216Metric'); d.order(*fb)
    # the lamp goes to the left, the monitor reads the voltage behind the limiter
    d.cut('wire', (307.34, Y, 381.0, Y), (320.04, Y, 320.04, Y + 30.48), (320.04, Y + 30.48, 307.34, Y + 30.48), *[(358.14, Y + a, 358.14, Y + b) for a, b in ((0, 1.27), (8.89, 10.16), (11.43, 10.16), (20.32, 19.05))]); d.cut('junction', (358.14, Y), (337.82, Y), (320.04, Y))
    d.pw(rail, 307.34, Y + 30.48)
    d.move(gsym(337.82, Y + 7.62), 335.28, Y + 7.62); q = d.sym(bulk); d.move(q, 335.28, Y + 3.81); d.text(q, 'Reference', 335.28, Y - 5.715, None); d.text(q, 'Value', 335.28, Y - 3.175, None); z = 320.04; d.move(gsym(358.14, Y + 20.32), z, Y + 20.32)
    for w in led: q = d.sym(w); y = float(get(q, 'at')[2]); d.move(q, z, y); d.text(q, 'Reference', z - 1.905, y - 1.27, 'right'); d.text(q, 'Value', z - 1.905, y + 1.27, 'right')
    for w in led[1:]: q = d.sym(w); d.text(q, 'Reference', z - 2.54, float(get(q, 'at')[2]) - 1.27, 'left'); d.text(q, 'Value', z - 2.54, float(get(q, 'at')[2]) + 1.27, 'left')
    d.move(gsym(381.0, Y), 393.7, Y); d.wire((z, Y), (z, Y + 1.27)); d.wire((z, Y + 8.89), (z, Y + 11.43)); d.wire((z, Y + 19.05), (z, Y + 20.32))
    X = 370.84; l, m, g = 353.06, 355.6, 358.14; d.new('MIRA:TPS259474L', u, X, Y + 7.62, R=(0, -14.605, ''), V=(0, -12.065, ''))
    d.wire((307.34, Y), (z, Y), (327.66, Y), (335.28, Y), (l, Y), (g, Y)); d.junction((z, Y), (327.66, Y), (335.28, Y), (l, Y)); d.wire((383.54, Y), (388.62, Y), (393.7, Y), (398.78, Y)); d.junction((388.62, Y), (393.7, Y))
    cap(cs[0], 327.66, Y + 3.81, '100n', 'C307331', R=(0, -9.525, ''), V=(0, -6.985, '')); d.gnd(327.66, Y + 7.62)
    cap(cs[3], 398.78, Y + 3.81, '1u', 'C52923', R=(0, 10.16, ''), V=(0, 12.7, '')); d.gnd(398.78, Y + 7.62)
    # the clamp in front of the limiter: with a shorted top transistor the rail would rise to 23 ... 28 V, above what the pins of the limiter, of the guard and the 10 V capacitors bear
    dz, zv, zc = ('D205', 'SMBJ5.0A', 'C61069') if rail == '+5V' else ('D206', 'SMBJ3.3A', 'C5439946')
    d.wire((287.02, Y + 12.7), (279.4, Y + 12.7)); d.junction((287.02, Y + 12.7)); d.new('Device:D_Zener', dz, 279.4, Y + 16.51, zv, 270, fp='D_SMB', lcsc=zc, mpn=PARTS[zc][0], R=(-1.905, -1.27, 'right'), V=(-1.905, 1.27, 'right')); d.gnd(279.4, Y + 20.32)
    a, b, c, lim, e = rs
    res(a[0], l, Y + 3.81, a[1], a[2], **LE); res(b[0], l, Y + 11.43, b[1], b[2], **LE); res(c[0], l, Y + 19.05, c[1], c[2], **LE); d.gnd(l, Y + 22.86)
    d.wire((l, Y + 7.62), (m, Y + 7.62), (m, Y + 5.08), (g, Y + 5.08)); d.wire((l, Y + 15.24), (m, Y + 15.24), (m, Y + 10.16), (g, Y + 10.16)); d.junction((l, Y + 7.62), (l, Y + 15.24))
    yb = Y + 22.86; cap(cs[1], X - 7.62, yb + 3.81, '2.2n', 'C106861', R=(-2.54, -1.27, 'right'), V=(-2.54, 1.27, 'right')); res(lim[0], X - 2.54, yb + 3.81, lim[1], lim[2], R=(0, 9.525, ''), V=(0, 12.065, '')); cap(cs[2], X + 2.54, yb + 3.81, '2.2n', 'C106861', R=(2.54, .635, 'left'), V=(2.54, 3.175, 'left'))
    for x in (-7.62, -2.54, 2.54): d.gnd(X + x, yb + 7.62)
    d.gnd(X + 7.62, yb)
    res(e[0], 388.62, Y + 3.81, e[1], e[2]); d.wire((383.54, Y + 5.08), (386.08, Y + 5.08), (386.08, Y + 7.62), (388.62, Y + 7.62))
    d.wire((383.54, Y + 10.16), (384.81, Y + 10.16), (384.81, Y + 22.86), (386.08, Y + 22.86)); d.hl(pg, 'output', 386.08, Y + 22.86)
d.note('Two identical', 'Two identical synchronous bucks from the protected 24 V bus, 400 kHz, forced PWM (constant frequency). Each rail has its own enable, power-good, power monitor and a limiter in series before the slot.')
d.note('They do not help', 'They do not help when the top transistor inside U201 or U203 is shorted: the charge of the 24 V bus lifts the rail for 0.5 ms. Then U207, U208 open, D205, D206 clamp.')
d.note('1.006 V x (1 + 100k / 24.9k)', '1.006 V x (1 + 100k / 24.3k) = 5.15 V, 5.04 to 5.21 V with 0.1% resistors: 0.1 V more than needed, U207 takes it. Limit 3 A: heat of U201 on 35 um copper. Budget: 2.3 A typical, 3.0 A maximum.')
d.note('1.006 V x (1 + 100k / 42.2k)', '1.006 V x (1 + 100k / 41.2k) = 3.45 V, 3.38 to 3.49 V with 0.1% resistors: the chips on the AFE cards still get 3.15 V behind U208. Budget: 1.0 A typical, 2.1 A maximum, required 2.5 A.')
d.note('Monitor address 0x41', 'Monitor address 0x41, shunt 10 mOhm (30 mV at 3 A). The voltage is read at the slot, behind the limiter. FB: between shunt and limiter.')
L5 = ['Limiter U207, 28 to 45 mOhm: 85 mV at 3 A, 135 mV when hot.', 'Opens above 5.49 V (5.41 to 5.60) in 1.2 us: with a shorted top transistor', 'the slot stays below 5.8 V, the AFE cards bear 6 V. Lets through from 4.1 V.', 'Above 4.0 A (+-10%) for 1.8 ms, or 8 A at once: off.',
      'It stays off: EN_5V low for 10 s (C208 to C213 empty slowly), then on again.', 'PG joins PG_5V. 390k: PGTH is rated for 5 V. 2.2 nF: rises in 3 to 16 ms.', 'D205 holds its input below 11 V then: EN and OVLO bear only 6.5 V.']
L3 = ['Limiter U208: 70 mV at 2.5 A, 110 mV when hot.', 'Opens above 3.59 V (3.54 to 3.66) in 1.2 us: with a shorted top transistor', 'a fast rise is cut below 3.62 V; the FPGA on AFE bears 3.63 V.', 'Above 3.3 A (+-10%) for 1.8 ms, or 6.7 A at once: off.',
      'It stays off: EN_3V3 low for 10 s, then on again.', 'PG joins PG_3V3: no permits while the slot is dead.']
for Y, L in ((63.5, L5), (175.26, L3)):
    for i, t in enumerate(L): d.addnote('Monitor address 0x41', 325.12, Y + 59.69 + 2.1717 * i, t)
d.save()
a = M('slot.kicad_sch'); a.order('D107', 'C283866', 'SMF3.3A', 'D_SOD-123'); prop(a.sym('TP105'), 'Footprint')[2] = prop(a.sym('TP104'), 'Footprint')[2]; a.save()
r = Sheet('MIRA_Power.kicad_sch'); r.note('Over-voltage of +5V', 'Over-voltage of +5V (5.45 V) or +3V3 (3.60 V) switches the 24 V bus off and stops both converters at once; U207 and U208 cut the slot off in 1.2 us.'); r.save()
f = H + 'MIRA_Power.kicad_pro'; t = open(f).read(); assert '"VERSION": "0.7.1"' in t; open(f, 'w').write(t.replace('"VERSION": "0.7.1"', '"VERSION": "0.8.0"')); print('without a maker or a number:', sorted(set(empty)))
