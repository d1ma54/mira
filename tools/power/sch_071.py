#!/usr/bin/env python3
"""sch_071.py : one-time edit of the Power sheets, 0.7.0 -> 0.7.1, after the third round of engineers (docs/worklog/power-redo.md).
Uses the helpers of sch_060.py. Edits the files in place, does not regenerate them. parts_071.json: maker and maker's number for every LCSC number, from the seller's records of 02.01.2027."""
import os, json
H0 = os.path.dirname(os.path.abspath(__file__)); T = open(os.path.join(H0, 'sch_060.py')).read(); T = T[:T.index('# ================================================================ slot, input')]
T = T.replace("T = T[:T.index('# ---- slot, input')]", "T = T[:T.index('# ---- slot, input')]")
for a, b in (("\"'round1-%d'\"", "\"'round3-%d'\""), ("'GN = [400]'", "'GN = [800]'"), ("'\"2027-01-01\"'", "'\"2027-01-02\"'")): assert T.count(a) == 1, a; T = T.replace(a, b)
exec(T)
PARTS = json.load(open(os.path.join(H0, 'parts_071.json'))); empty = []
def field(q, k, v):                                             # a hidden field beside the order number
    p = prop(q, k)
    if p is None: p = copy.deepcopy(prop(q, 'LCSC')); p[1] = E(k); q.insert(q.index(prop(q, 'LCSC')) + 1, p)
    p[2] = E(v)
class M(S):
    def order(s, ref, lcsc, val=None, fp=None):                 # another part at the same place, in all units
        for q in [q for q in s.r if q[0] == 'symbol' and prop(q, 'Reference')[2] == E(ref)]:
            prop(q, 'LCSC')[2] = E(lcsc); field(q, 'Manufacturer', PARTS[lcsc][1]); field(q, 'MPN', PARTS[lcsc][0])
            if val: prop(q, 'Value')[2] = E(val)
            if fp: prop(q, 'Footprint')[2] = E('MIRA:' + fp)
    def save(s):
        for q in s.r:
            if q[0] != 'symbol' or prop(q, 'Reference')[2].startswith('"#'): continue
            c = prop(q, 'LCSC')
            if c is None or c[2] == '""':
                if get(q, 'in_bom')[1] == 'yes': empty.append(prop(q, 'Reference')[2])
                continue
            m = PARTS.get(c[2].strip('"'))
            if not m: empty.append(prop(q, 'Reference')[2]); continue
            for k, v in (('Manufacturer', m[1]), ('MPN', m[0])):
                if prop(q, k) is None or prop(q, k)[2] in ('""', '"~"'): field(q, k, v)
        S.save(s)
C100N = dict(fp=C4, lcsc='C307331', mpn='CL05B104KB54PNC'); CHOKE = ('C845080', '6.8uH 8A', 'L_Vishay_IHLP-4040DZ')      # 75 V; the FXL1040 before it was good for 30 V only, and the input goes up to 30 V
# ================================================================ slot: a capacitor of its own at the supply pin of both line clamps
a = M('slot.kicad_sch')
a.rmpw((207.01, 245.11)); a.wire((207.01, 245.11), (199.39, 245.11), (190.5, 245.11)); a.junction((199.39, 245.11)); a.pw('+3V3_AON', 190.5, 245.11); a.new('Device:C', 'C116', 199.39, 241.3, '100n', rot=180, R=(2.54, -1.27, 'right'), V=(2.54, 1.27, 'right'), **C100N); a.gnd(199.39, 237.49, 180)
a.rmpw((76.2, 204.47)); a.wire((76.2, 204.47), (58.42, 204.47), (50.8, 204.47)); a.junction((58.42, 204.47)); a.pw('+3V3_AON', 50.8, 204.47); a.new('Device:C', 'C117', 58.42, 208.28, '100n', R=(-2.54, -1.27, 'right'), V=(-2.54, 1.27, 'right'), **C100N); a.gnd(58.42, 212.09)
for o, n in (('Clamps at the slot', 'D106, D107 at the slot contacts and'), ('spikes only', 'D108 at U103 take short spikes only.'), ('the guards U205 and U206 switch', 'Against a failed converter the guards'), ('24 V bus off', 'U205, U206 switch the 24 V bus off.')): a.note(o, n)
a.order('U104', 'C2653785', fp='HVSSOP-8-1EP_3x3mm_P0.65mm_EP1.57x1.89mm_Paste')      # more paste under the heat pad
a.save()
# ================================================================ +5 V, +3.3 V: chokes for 75 V, diodes with a low drop, pull-downs that hold the pin also when these diodes are hot
d = M('digital.kicad_sch')
for r in ('L201', 'L202'): d.order(r, *CHOKE)
for r in ('D203', 'D204'): d.relib(r, 'Device:D_Schottky'); d.order(r, 'C124205', 'BAT54WS', 'D_SOD-323')
for r in ('R201', 'R207', 'R213', 'R214'): d.order(r, 'C25804', '10k')
for r in ('C204', 'C218'): d.order(r, 'C100082')
for r in ('C229', 'C230'): d.order(r, 'C29936')
d.note('Inductor ripple', 'Inductor ripple 1.5 A at 30 V input. Soft start 22 nF, about 11 ms. EN is held low by 10k until the supervisor drives it: the leak of D203 when it is hot must not lift it. All 47u are X6S (105 C).')
d.addnote('Inductor ripple', 78.74, 115.697, 'They do not help when the top transistor inside U201 or U203 is shorted: the charge of the 24 V bus then lifts +5V to about 8 V or +3V3 to about 6 V for 0.5 ms.'); d.save()
# ================================================================ +18 V, -18 V
n = M('analog.kicad_sch'); n.order('L301', *CHOKE); n.order('L303', 'C2880059', fp='L_TaiTech_TMPC1265_Paste'); n.order('U303', 'C524806', fp='TI_DDA0008_SO-8-1EP_Paste')
n.note('U302 (+18 V above', 'U302 (+18 V above 19.5 V) and U304 (-18 V beyond -20.5 V) pull ALERT_18_N low: both rails switch off together.'); n.addnote('U302 (+18 V above', 182.88, 56.134, 'The firmware writes the limits before it turns the rails on; from then on this works alone. A weak -18 V is seen by PG_N18.'); n.save()
# ================================================================ supervisor
p = M('supervisor.kicad_sch'); p.order('U406', 'C5951')
p.note('Conditions: 24 V bus', 'Conditions: 24 V bus, +5V, +3V3, +18V and -18V in range; Zynq alive: U403 clears U406B when WDOG has no falling edge for 170 to 230 ms,')
q = p.note('An open loop', 'An open loop and an unplugged cable read as STOP after about 1 ms: 470n also takes the static of the button cable.'); get(q, 'at')[2] = F(195.961)
p.addnote('An open loop', 269.24, 198.12, 'Contact current 3.3 mA. A loop shorted to ground pulls +3V3_AON down with it: the supervisor goes out and every rail is off.'); p.save()
# ================================================================ root
r = Sheet('MIRA_Power.kicad_sch'); r.note('Over-voltage of +5V', 'Over-voltage of +5V (5.45 V) or +3V3 (3.60 V) switches the 24 V bus off and stops both converters at once (not enough against a shorted top transistor).'); r.save()
f = H + 'MIRA_Power.kicad_pro'; t = open(f).read(); assert '"VERSION": "0.7.0"' in t; open(f, 'w').write(t.replace('"VERSION": "0.7.0"', '"VERSION": "0.7.1"')); print('without a maker or a number:', sorted(set(empty)))
