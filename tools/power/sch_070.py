#!/usr/bin/env python3
"""sch_070.py : one-time edit of the Power sheets, 0.6.0 -> 0.7.0, after the second round of engineers (docs/worklog/power-redo.md).
Uses the helpers of sch_060.py. Edits the files in place, does not regenerate them."""
import os
H0 = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(H0, 'sch_060.py')).read(); T = T[:T.index('# ================================================================ slot, input')]
T = T.replace("T = T[:T.index('# ---- slot, input')]", "T = T[:T.index('# ---- slot, input')]")
for a, b in (("\"'round1-%d'\"", "\"'round2-%d'\""), ("'GN = [400]'", "'GN = [600]'")): assert T.count(a) == 1, a; T = T.replace(a, b)
exec(T)
SOFT = ('10u 50V', 'C437431', 'GCJ32EC71H106KA01L')          # soft ends: the ceramics stand 1 mm from the upper edge, where a hand pushes the card into the slot
# ================================================================ slot, input, standby supply
a = S('slot.kicad_sch'); a.val('C105', *SOFT)
a.cut('wire', (284.48, 144.78, 284.48, 193.04)); a.wire((284.48, 144.78), (284.48, 173.99)); a.wire((284.48, 181.61), (284.48, 193.04)); a.new('Device:Fuse', 'F101', 284.48, 177.8, '1A 63V', fp='Fuse_1206_3216Metric', lcsc='C151135', mpn='0466001.NRHF', R=(2.54, -1.27, 'left'), V=(2.54, 1.27, 'left'))
a.note('The series diode', 'F101 opens when this branch is shorted. D104 blocks a reversed input. The converter'); a.note('65 V, the TVS', 'withstands 65 V, the TVS clamps at 53 V. Load budget 0.1 A.')
for o, n in (('Clamps at the slot', 'Clamps at the slot contacts take short'), ('top switch of a', 'spikes only. Against a failed converter'), ('shorted they hold', 'the guards U205 and U206 switch the'), ('monitor pulls', '24 V bus off.')): a.note(o, n)
a.note('The over-voltage alerts', 'The guards U205 (+5V) and U206 (+3V3) pull the same line low without firmware. The alerts of U102, U202, U204 do it too, once the firmware has written their limits.')
for r, x0, x1 in (('TP110', 104.14, 107.95), ('TP109', 96.52, 100.33)): a.move(a.sym(r), x1, 265.43); a.rmpw((x0, 265.43)); a.gnd(x1, 265.43)
a.tp('TP112', 92.71, 265.43, 'GND'); a.gnd(92.71, 265.43); q = a.sym('TP112'); a.hideval(q); get(prop(q, 'Reference'), 'at')[2] = F(265.43 - 5.08); a.save()
# ================================================================ +5 V, +3.3 V: a guard of its own on every rail, a diode at every EN pin
d = S('digital.kicad_sch')
for r in ('C201', 'C202', 'C215', 'C216'): d.val(r, *SOFT)
for dy, en, rp, rs, dd, u, kind, rf, c in ((0, 'EN_5V', 'R201', 'R213', 'D203', 'U205', 'TPS3702CX50', 'R217', 'C231'), (111.76, 'EN_3V3', 'R207', 'R214', 'D204', 'U206', 'TPS3702CX33', 'R218', 'C232')):
    y = lambda v: round(v + dy, 2)
    # the enable line: pull-down, 22k, then the pin with the diode
    d.cut('wire', (68.58, y(60.96), 73.66, y(60.96)), (73.66, y(60.96), 78.74, y(60.96)), (86.36, y(60.96), 93.98, y(60.96)), (73.66, y(60.96), 73.66, y(62.23)), (73.66, y(69.85), 73.66, y(71.12))); d.cut('junction', (73.66, y(60.96))); d.rmpw((73.66, y(71.12))); d.nohl(en, 68.58, y(60.96))
    d.hl(en, 'input', 60.96, y(60.96), 180); d.wire((60.96, y(60.96)), (63.5, y(60.96)), (68.58, y(60.96))); d.junction((63.5, y(60.96))); d.move(d.sym(rp), 63.5, y(66.04)); d.wire((63.5, y(60.96)), (63.5, y(62.23))); d.wire((63.5, y(69.85)), (63.5, y(71.12))); d.gnd(63.5, y(71.12))
    d.move(d.sym(rs), 72.39, y(60.96)); d.val(rs, '22k', 'C31850', '0603WAF2202T5E'); d.wire((76.2, y(60.96)), (77.47, y(60.96)), (93.98, y(60.96))); d.junction((77.47, y(60.96))); d.wire((77.47, y(60.96)), (77.47, y(76.2)), (74.93, y(76.2)))
    d.new('Device:D', dd, 71.12, y(76.2), '1N4148WS', fp='D_SOD-323', lcsc='C2128', mpn='1N4148WS', **TOP); d.wire((67.31, y(76.2)), (63.5, y(76.2)), (63.5, y(99.06)))
    # the guard: looks at the rail before the shunt, pulls the common line low
    d.new('MIRA:' + kind, u, 243.84, y(96.52), mir='y', R=(-10.16, 7.62), V=(-10.16, 10.16)); d.cut('wire', (274.32, y(63.5), 289.56, y(63.5))); d.wire((274.32, y(63.5)), (287.02, y(63.5)), (289.56, y(63.5))); d.junction((287.02, y(63.5)))
    d.new('Device:R', rf, 264.16, y(93.98), '1k', rot=90, fp=R4, lcsc='C11702', mpn='0402WGF1001TCE', **TOP); d.wire((287.02, y(63.5)), (287.02, y(93.98)), (267.97, y(93.98))); d.wire((260.35, y(93.98)), (256.54, y(93.98))); d.gnd(256.54, y(99.06), 90); d.nc(231.14, y(93.98))
    d.wire((243.84, y(88.9)), (243.84, y(83.82)), (226.06, y(83.82))); d.pw('+3V3_AON', 243.84, y(83.82)); d.junction((243.84, y(83.82))); d.new('Device:C', c, 226.06, y(87.63), '100n', fp=C4, lcsc='C307331', mpn='CL05B104KB54PNC'); d.gnd(226.06, y(91.44)); d.gnd(243.84, y(104.14))
    d.wire((231.14, y(99.06)), (63.5, y(99.06)), (55.88, y(99.06))); d.junction((63.5, y(99.06))); d.hl('EFUSE_SHDN_N', 'bidirectional', 55.88, y(99.06), 180)
G = ('Over-voltage guard without firmware: above 5.45 V (+-1%) U205 pulls EFUSE_SHDN_N low. The 24 V bus goes off,', 'D203 and D204 stop both converters at once: otherwise the charge of the bus would go on lifting the rail.', 'U205 looks at the rail before the shunt, so an open shunt is seen too. The alert of U202 (limit 5.5 V, written by the firmware) is the second line.')
for i, t in enumerate(G): d.addnote('Inductor ripple', 78.74, 109.22 + 2.159 * i, t)
for i, t in enumerate(('The same guard for +3V3: U206 pulls EFUSE_SHDN_N low above 3.60 V (+-1%).', 'The second line is U204 with the limit 3.6 V written by the firmware.')): d.addnote('Inductor ripple', 78.74, 220.98 + 2.159 * i, t)
d.note('Monitor address 0x41', 'Monitor address 0x41, shunt 10 mOhm (50 mV at 5 A). FB takes the rail after the shunt.'); d.note('Monitor address 0x42', 'Monitor address 0x42, shunt 10 mOhm.')
d.note('1.006 V x (1 + 100k / 42.2k)', '1.006 V x (1 + 100k / 42.2k) = 3.39 V, 3.32 to 3.43 V with 0.1% resistors: the chips on the AFE cards still get 3.19 V. Budget: 1.0 A typical, 2.1 A maximum, required 2.5 A.'); d.save()
# ================================================================ +18 V, -18 V: calmer switching, damper fitted
n = S('analog.kicad_sch')
for r in ('C319', 'C320', 'C321'): n.val(r, *SOFT)
n.val('R325', '10', 'C138066', 'RC0402FR-0710RL'); n.val('R326', '2.2', 'C25101', '0402WGF220KTCE'); n.val('R327', '5.1 0.25W', 'C2073896', 'ESR03EZPJ5R1'); n.val('C334', '220p', 'C106210', 'CC0603JRNPO9BN221'); n.val('D304', 'SS34', 'C8678', 'SS34')
n.relib('U303', 'MIRA:TPS54360B')
for r in ('R327', 'C334'): n.bom(r, True, False)
n.note('External buck-leg', 'External buck-leg transistors: 60 V, 77 mOhm at 4.5 V. R325, R326 slow them, R327 and C334 damp SW1: about 31 V at 30 V input (limit 40 V).')
n.note('U302 and U304 pull', 'U302 (+18 V above 19.5 V) and U304 (-18 V beyond -20.5 V) pull ALERT_18_N low: both rails switch off together. The firmware writes the limits before it turns the rails on; from then on this works alone. A weak -18 V is seen by PG_N18.'); n.save()
# ================================================================ supervisor: resistors where a wrong pin setting could defeat the hardware, STOP with a bigger capacitor, test pads
p = S('supervisor.kicad_sch'); p.lib('MIRA:STM32G0B1RBT6')     # PC1 and PC2 changed places in the symbol: the lamp on PC2, the kicks for the watchdog on PC1
p.cut('wire', (154.94, 180.34, 157.48, 180.34)); p.nohl('EFUSE_SHDN_N', 157.48, 180.34); p.wire((154.94, 180.34), (157.48, 180.34)); p.new('Device:R', 'R429', 161.29, 180.34, '470', rot=90, fp=R4, lcsc='C25117', mpn='0402WGF4700TCE', R=(-2.54, -2.413), V=(2.54, -2.413)); p.hl('EFUSE_SHDN_N', 'bidirectional', 165.1, 180.34)
p.cut('wire', (48.26, 63.5, 71.12, 63.5)); p.wire((48.26, 63.5), (53.34, 63.5)); p.wire((60.96, 63.5), (71.12, 63.5)); p.new('Device:R', 'R430', 57.15, 63.5, '10k', rot=90, fp=R4, lcsc='C25744', mpn='0402WGF1002TCE', R=(0, 2.54), V=(0, 4.826))
for r in ('C404', 'C405'): p.val(r, '470n', 'C1623', 'CL10B474KA8NNNC')
for r, y in (('TP404', 171.45), ('TP405', 189.23)): p.tp(r, 226.06, y, 'STOP_A' if r == 'TP404' else 'STOP_B'); p.junction((226.06, y))
p.cut('wire', (195.58, 55.88, 205.74, 55.88)); p.wire((195.58, 55.88), (200.66, 55.88), (205.74, 55.88)); p.tp('TP406', 200.66, 55.88, 'WDOG', rot=180); p.junction((200.66, 55.88))
for r, n_, y, k in (('TP407', 'UART_TX', 182.88, 'output'), ('TP408', 'UART_RX', 187.96, 'input')):
    p.cut('wire', (88.9, y, 83.82, y)); p.nohl(n_, 83.82, y); p.wire((88.9, y), (66.04, y), (60.96, y)); p.hl(n_, k, 60.96, y, 180); p.tp(r, 66.04, y, n_, rot=0 if r == 'TP407' else 180); p.junction((66.04, y)); q = p.sym(r); p.hideval(q); get(prop(q, 'Reference'), 'at')[2] = F(y + (-5.08 if r == 'TP407' else 5.08))
p.note('EFUSE_SHDN_N is driven', 'EFUSE_SHDN_N is driven as open drain only: U102, U202, U204, U205, U206 pull the same line. R429 lets them win against a wrongly set pin.')
p.note('Supervisor watchdog', 'Supervisor watchdog: 1.6 s. Pin 6 of J401 to ground stops it while debugging; the firmware sees that on PF1 and cannot stop it itself (R430).')
p.note('An open loop', 'An open loop, a short to ground and an unplugged cable all read as STOP, after about 1 ms: 470n also takes the static of the button cable. Contact current 3.3 mA.'); p.save()
# ================================================================ root
r = Sheet('MIRA_Power.kicad_sch'); r.note('Over-voltage of +5V', 'Over-voltage of +5V (5.45 V) or +3V3 (3.60 V) switches the 24 V bus off and stops both converters at once.'); r.save()
f = H + 'MIRA_Power.kicad_pro'; t = open(f).read(); assert '"VERSION": "0.6.0"' in t; open(f, 'w').write(t.replace('"VERSION": "0.6.0"', '"VERSION": "0.7.0"'))
