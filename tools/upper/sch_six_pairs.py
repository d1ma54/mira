#!/usr/bin/env python3
"""sch_six_pairs.py hardware : schematic side of the six new slot pairs (25.12, AFE 1.0.0).
Eight pairs card -> Zynq (TX0..TX7) instead of two. Changes four places: the slot symbol AFE_Slot_DIMM288 (library and the copy on
the sheet), the slot sheet, the balls on the FPGA sheet, the sheet pins and wires of the root sheet.
CONTACT: contact of the P half, N is the next one. BALL: ball of every net that moves."""
import re, sys, uuid, os
HW = sys.argv[1]; NS = uuid.UUID('6ba7b811-9dad-11d1-80b4-00c04fd430c8'); uid = lambda k: str(uuid.uuid5(NS, 'mira-afe-six-pairs-' + k))
CONTACT = dict(LINK_CLK=250, TRIG=91, RX0=88, RX1=233, TX0=82, TX1=227, TX2=85, TX3=230, TX4=236, TX5=94, TX6=239, TX7=247)
GROUND = [84, 87, 90, 93, 96, 97, 98, 226, 229, 232, 235, 238, 241, 246, 249, 252]
BALL = dict(TX0_P='R14', TX0_N='P13', TX1_P='T13', TX1_N='R12', TX2_P='P14', TX2_N='N13', TX3_P='N11', TX3_N='M11', TX4_P='K5', TX4_N='K4', TX5_P='N4', TX5_N='P3',
            TX6_P='M6', TX6_N='N6', TX7_P='P4', TX7_N='R3', RX0_P='F5', RX0_N='F4', RX1_P='F3', RX1_N='E3', TRIG_P='C3', TRIG_N='D3', LINK_CLK_P='P6', LINK_CLK_N='P5',
            SA_DP4='N12', SA_DN4='M12', SB_DN3='N5', SB_DP3='M5', SLOT_ID2='D14', SRR_RCK='C5', SRR_SCK='D6', SRR_CLR_N='E5', PB_CS_N='G2', PB_CONVST='J1')
PAIRS = ['LINK_CLK', 'TRIG', 'RX0', 'RX1'] + ['TX%d' % i for i in range(8)]; ROWS = [p + s for p in PAIRS for s in ('_P', '_N')]; NEW = ROWS[12:]
GROW = 12 * 2.54
def items(s, lev=2):
    out = []; d = 0; i = 0; q = False; st = None
    while i < len(s):
        c = s[i]
        if q:
            if c == '\\': i += 1
            elif c == '"': q = False
        elif c == '"': q = True
        elif c == '(':
            d += 1
            if d == lev: st = i
        elif c == ')':
            if d == lev: out.append((st, i + 1))
            d -= 1
        i += 1
    return out
kind = lambda t: re.match(r'\((\w+)', t).group(1)
n = lambda v: '%g' % round(v, 4)
class Sheet:
    """top level items of a schematic as text pieces; the text between them stays as it is"""
    def __init__(s, fn): s.fn = fn; t = open(fn).read(); I = items(t); s.gap = [t[a:b] for a, b in zip([0] + [e for _, e in I], [a for a, _ in I] + [len(t)])]; s.it = [t[a:b] for a, b in I]
    def add(s, t): s.it.append(t); s.gap.insert(-1, '\n\t')
    def drop(s, i): s.it[i] = None
    def save(s):
        out = s.gap[0]
        for t, g in zip(s.it, s.gap[1:]): out += (t + g) if t is not None else ('' if not g.strip() else g)
        open(s.fn, 'w').write(out)
def shift(t, dy, dx=0, cond=lambda x, y: True):
    """move every absolute coordinate of an item"""
    def f(m):
        x, y = float(m[2]), float(m[3]); return '(%s %s %s' % (m[1], n(x + dx), n(y + dy)) if cond(x, y) else m[0]
    return re.sub(r'\((at|xy|start|end) ([-\d.]+) ([-\d.]+)', f, t)
xy = lambda t: [(float(a), float(b)) for a, b in re.findall(r'\((?:at|xy|start|end) ([-\d.]+) ([-\d.]+)', t)]
wire = lambda x1, y1, x2, y2: '(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid "%s"))' % (n(x1), n(y1), n(x2), n(y2), uid('w%s,%s,%s,%s' % (n(x1), n(y1), n(x2), n(y2))))
hier = lambda name, shape, x, y, right: '(hierarchical_label "%s" (shape %s) (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))' % (name, shape, n(x), n(y), 0 if right else 180, 'left' if right else 'right', uid('h' + name + n(x)))
label = lambda name, x, y, right: '(label "%s" (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid "%s"))' % (name, n(x), n(y), 0 if right else 180, 'left' if right else 'right', uid('l' + name + n(x)))
shape_in = lambda net: 'output' if net.startswith('TX') or net in ('PB_CS_N', 'PB_CONVST') else 'input'          # seen from the FPGA
# ================================================================ 1. slot symbol
def symbol(t):
    head = t[:t.index('(symbol "AFE_Slot_DIMM288_1_1"')]; body = t[len(head):]; pins = {}; P = items(body); rect = [body[a:b] for a, b in P if kind(body[a:b]) == 'rectangle'][0]
    for a, b in P:
        q = body[a:b]
        if kind(q) != 'pin': continue
        nm = re.search(r'\(name "([^"]*)"', q)[1]; num = re.search(r'\(number "(\w+)"', q)[1]; pins[num] = nm
    assert len(pins) == 288
    for k, v in list(pins.items()):
        if re.match(r'(TX|RX|TRIG|LINK_CLK)', v): pins[k] = 'GND'
    for p, c in CONTACT.items(): pins[str(c)] = p + '_P'; pins[str(c + 1)] = p + '_N'
    for c in GROUND: assert pins[str(c)] in ('GND', 'RSVD'), (c, pins[str(c)]); pins[str(c)] = 'GND'
    pos = {'LINE%d' % i: (-12.7, 19.05 - 2.54 * i, 0) for i in range(16)}; pos.update({r: (12.7, 24.13 - 2.54 * i, 180) for i, r in enumerate(ROWS)})
    pos.update({r: (12.7, -8.89 - GROW - 2.54 * i, 180) for i, r in enumerate(['I2C_SDA', 'I2C_SCL', 'SLOT_ID0', 'SLOT_ID1', 'SLOT_ID2', 'RESET_N', 'PRESENT_N', 'ARM_OK', 'FAULT_N'])})
    pos.update({'+18V': (-3.81, 30.48, 270), '-18V': (-1.27, 30.48, 270), '+5V': (1.27, 30.48, 270), '+3V3': (3.81, 30.48, 270), 'GND': (-2.54, -35.56 - GROW, 90), 'RSVD': (2.54, -35.56 - GROW, 90)})
    out = []; seen = set(); F = '(effects (font (size 1.016 1.016)))'; order = list(pos)
    for num in sorted(pins, key=lambda k: (order.index(pins[k]), int(k))):
        nm = pins[num]; x, y, a = pos[nm]
        out.append('(pin %s line (at %s %s %d) (length 2.54)%s (name "%s" %s) (number "%s" %s))' % ('no_connect' if nm == 'RSVD' else 'passive', n(x), n(y), a, ' (hide yes)' if nm in seen else '', nm, F, num, F)); seen.add(nm)
    cnt = {k: sum(v == k for v in pins.values()) for k in ('GND', 'RSVD')}
    head = head.replace('(property "Value" "AFE_Slot_DIMM288" (at -10.16 -34.29 0)', '(property "Value" "AFE_Slot_DIMM288" (at -10.16 %s 0)' % n(-34.29 - GROW)); head, k = re.subn(r'GND \d+, RSVD \d+', 'GND %d, RSVD %d' % (cnt['GND'], cnt['RSVD']), head); assert k == 1
    rect = rect.replace('(end 10.16 -33.02)', '(end 10.16 %s)' % n(-33.02 - GROW)); assert n(-33.02 - GROW) in rect
    return head + '(symbol "AFE_Slot_DIMM288_1_1" ' + rect + ' ' + ' '.join(out) + '))', cnt
def swap_symbol(text, name):
    i = text.index('(symbol "%s"' % name); a, b = items(text[i:], 1)[0]; new, cnt = symbol(text[i:i + b]); return text[:i] + new + text[i + b:], cnt
fn = os.path.join(HW, 'libraries/MIRA.kicad_sym'); t = open(fn).read(); assert '"TX7_P"' not in t; t, CNT = swap_symbol(t, 'AFE_Slot_DIMM288'); open(fn, 'w').write(t); print('symbol', CNT)
# ================================================================ 2. slot sheet
S = Sheet(os.path.join(HW, 'AFE/power.kicad_sch')); X0, Y0 = 101.6, 157.48
for i, t in enumerate(S.it):
    k = kind(t); p = xy(t) if k != 'lib_symbols' else []
    if k == 'lib_symbols': S.it[i], _ = swap_symbol(t, 'MIRA:AFE_Slot_DIMM288'); continue
    if k == 'text':
        if 'Repeated pins are stacked' in t: t = re.sub(r'GND ×\d+, RSVD ×\d+', 'GND ×%d, RSVD ×%d' % (CNT['GND'], CNT['RSVD']), t)
        if 'TX = card' in t: t = t.replace('TX = card → mainboard, RX = mainboard → card.', 'TX0–TX7 = card → Zynq (8 × 700 Mbit/s), RX0, RX1 = Zynq → card.'); assert '8 × 700' in t
        t = t.replace('AVCC of the precise ADCs (AD7606B);', 'AVCC (AD7606B);')
        if p[0][0] == 22.86 and p[0][1] > 200: t = shift(t, -149.86 if p[0][1] < 220 else -147.32)      # notes above the connector, where the frame is empty
        if '16 line pins' in t: t = shift(t, 2.54)
        S.it[i] = t; continue
    if k == 'symbol' and '"J101"' in t: continue
    if not p or min(q[0] for q in p) > 160 or p[0][1] < 128: continue
    x, y = p[0]
    if k in ('wire', 'hierarchical_label') and x >= 114.3 and y < 162:                                   # the old pairs
        S.drop(i); continue
    if k in ('wire', 'hierarchical_label', 'symbol') and x >= 114.3 or y > 180 and x > 80 and k in ('wire', 'symbol', 'no_connect'): S.it[i] = shift(t, GROW)
for i, r in enumerate(ROWS):
    y = Y0 - (24.13 - 2.54 * i); S.add(wire(X0 + 12.7, y, 134.62, y)); S.add(hier(r, 'input' if r.startswith('TX') else 'output', 134.62, y, True))
S.save()
# ================================================================ 3. FPGA sheet
S = Sheet(os.path.join(HW, 'AFE/fpga.kicad_sch')); lib = [t for t in S.it if kind(t) == 'lib_symbols'][0]; i = lib.index('(symbol "MIRA:LFE5U-25F-BG256"'); lib = lib[i:]; lib = lib[:items(lib, 1)[0][1]]; pins = {}
for a, b in items(lib):
    u = re.match(r'\(symbol "LFE5U-25F-BG256_(\d+)_(\d+)"', lib[a:b])
    if u:
        for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(number "(\w+)"', lib[a:b], re.S): pins[m[4]] = (int(u[1]), float(m[1]), float(m[2]), int(m[3]))
units = {}
for t in S.it:
    m = re.match(r'\(symbol \(lib_id "MIRA:LFE5U-25F-BG256"\) \(at ([-\d.]+) ([-\d.]+) \d+\) \(unit (\d+)\)', t or '')
    if m: units[int(m[3])] = (float(m[1]), float(m[2]))
def pos(b): u, px, py, a = pins[b]; return round(units[u][0] + px, 2), round(units[u][1] - py, 2), a != 0        # x, y, pin on the right side
eq = lambda p, x, y: abs(p[0] - x) < 1e-3 and abs(p[1] - y) < 1e-3
def detach(b):
    """take off what hangs on the ball: no-connect or wire with its label; returns the name"""
    x, y, _ = pos(b)
    for i, t in enumerate(S.it):
        if t and kind(t) == 'no_connect' and eq(xy(t)[0], x, y): S.drop(i); return None
    for i, t in enumerate(S.it):
        if t and kind(t) == 'wire':
            p = xy(t)
            if not (eq(p[0], x, y) or eq(p[1], x, y)): continue
            o = p[1] if eq(p[0], x, y) else p[0]
            for j, q in enumerate(S.it):
                if q and kind(q) in ('label', 'hierarchical_label') and eq(xy(q)[0], *o): S.drop(i); S.drop(j); return re.match(r'\(\w+ "([^"]+)"', q)[1]
    raise SystemExit('nothing on ' + b)
def attach(b, net):
    x, y, right = pos(b); d = 1 if right else -1
    if net is None: S.add('(no_connect (at %s %s) (uuid "%s"))' % (n(x), n(y), uid('nc' + b))); return
    port = re.match(r'(TX|RX|TRIG|LINK|PB_|SLOT)', net); L = 10.16 if port else 7.62; S.add(wire(x, y, x + d * L, y)); S.add(hier(net, shape_in(net), x + d * L, y, right) if port else label(net, x + d * L, y, right))
byball = {v: k for k, v in BALL.items()}; at = {}
for b in pins:                                                     # where the moving nets sit now
    x, y, right = pos(b)
    for t in S.it:
        if t and kind(t) in ('label', 'hierarchical_label'):
            m = re.match(r'\(\w+ "([^"]+)"', t)[1]
            if m in BALL and abs(xy(t)[0][1] - y) < 1e-3 and 5 < abs(xy(t)[0][0] - x) < 11: at[b] = m
touch = sorted(set(byball) | set(at)); print('balls', len(touch), {b: (at.get(b), byball.get(b)) for b in touch if at.get(b) != byball.get(b)})
for b in touch:
    if at.get(b) == byball.get(b): continue
    detach(b); attach(b, byball.get(b))
TEXT = {'1  Bank 7 (east, 3.3 V): right half - precise ADC B, registers, scope B SPI, controls; 25 MHz clock': '1  Bank 7 (east, 3.3 V): precise ADC B, scope B SPI, DAC clocks; slot RX0, RX1, TRIG; 25 MHz clock',
        'DAC data bus A (back-side channels), right-half controls; range registers of the left half': 'DAC data bus A (back-side channels), register controls of the right half; range registers of the left half',
        'scope ADC B (DCO on PCLKT6_1; bank 3: PCLKT3_1), RX1, TX0, TX1': 'scope ADC B (DCO on PCLKT6_1), slot TX4-TX7, LINK_CLK', 'scope ADC A, link in': 'scope ADC A, slot TX0-TX3',
        'LVDS inputs use the on-die 100 Ω (DIFFRESISTOR=100).': 'LVDS inputs use the on-die 100 Ω (DIFFRESISTOR=100); RX0, RX1, TRIG are LVDS inputs of the 3.3 V bank 7 (inputs do not depend on VCCIO).',
        'Unused balls: no-connect.': 'Slot link: 8 pairs out (TX0-TX7) at 700 Mbit/s = 5.6 Gbit/s, ODDRX2; LINK_CLK 125 MHz feeds both lower PLLs (one per side of the chip), the 25 MHz clock runs the slow logic. Unused balls: no-connect.'}
for a, c in TEXT.items():
    k = [i for i, t in enumerate(S.it) if t and kind(t) == 'text' and a in t]; assert len(k) == 1, a; S.it[k[0]] = S.it[k[0]].replace(a, c)
S.save()
# ================================================================ 4. root sheet
S = Sheet(os.path.join(HW, 'AFE/MIRA_AFE.kicad_sch')); low = lambda x, y: y > 84 and x < 180
def pinrow(name, x, y, a, shape): return '(pin "%s" %s (at %s %s %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid "%s"))' % (name, shape, n(x), n(y), a, 'left' if a == 180 else 'right', uid('sp' + name + n(x)))
for i, t in enumerate(S.it):
    k = kind(t)
    if k == 'sheet':
        nm = re.search(r'"Sheetname" "([^"]+)"', t)[1]
        if nm.startswith('Scope'): S.it[i] = shift(t, GROW)
        elif nm.startswith(('FPGA', 'Slot')):
            t = shift(t, GROW, cond=low); h = float(re.search(r'\(size [-\d.]+ ([-\d.]+)\)', t)[1]); t = re.sub(r'\(size ([-\d.]+) [-\d.]+\)', lambda m: '(size %s %s)' % (m[1], n(h + GROW)), t, 1)
            x, a = (132.08, 180) if nm.startswith('FPGA') else (71.12, 0); old = [t[p:q] for p, q in items(t) if kind(t[p:q]) == 'pin']; like = [p for p in old if '"TX1_N"' in p][0]
            if nm.startswith('FPGA'):                              # arrows of the slot signals pointed the wrong way
                for q in ('LINK_CLK_P', 'LINK_CLK_N', 'TRIG_P', 'TRIG_N', 'RX0_P', 'RX0_N', 'RX1_P', 'RX1_N', 'RESET_N', 'SLOT_ID0', 'SLOT_ID1', 'SLOT_ID2'): t = t.replace('(pin "%s" output' % q, '(pin "%s" input' % q)
                for q in ('TX0_P', 'TX0_N', 'TX1_P', 'TX1_N'): t = t.replace('(pin "%s" input' % q, '(pin "%s" output' % q)
                like = [t[p:q] for p, q in items(t) if kind(t[p:q]) == 'pin' and '"TX1_N"' in t[p:q]][0]
            add = ''
            for j, q in enumerate(NEW): add += ' ' + re.sub(r'\(uuid "[^"]+"\)', '(uuid "%s")' % uid('sp' + q + n(x)), re.sub(r'\(at [-\d. ]+\)', '(at %s %s %d)' % (n(x), n(85.09 + 2.54 * j), a), like).replace('"TX1_N"', '"%s"' % q))
            S.it[i] = t.replace(like, like + add, 1)
    elif k in ('wire', 'bus', 'label'):
        p = xy(t)
        if k == 'wire' and p[0][0] > 180: continue
        if k == 'bus' and p[0] in ((317.5, 95.25), (330.2, 95.25)) or k == 'bus' and (330.2, 95.25) in p: continue
        S.it[i] = shift(t, GROW, cond=lambda x, y: y > 84)
    elif k == 'text':
        x, y = xy(t)[0]
        if t.startswith('(text "FPGA ECP5-25'): S.it[i] = shift(t, 235.585 - y)
        elif t.startswith('(text "scope LVDS'): S.it[i] = shift(t, 237.49 - y).replace('link to the Zynq (LVDS).', 'link to the Zynq (8 LVDS pairs out, 5.6 Gbit/s; 2 in, clock, trigger).')
        elif y > 200: S.it[i] = shift(t, GROW - 3.81 if y > 226 else GROW)
    elif k == 'rectangle': a, c = xy(t); S.it[i] = t.replace('(start 20.32 226.06) (end 294.64 259.08)', '(start 20.32 %s) (end 294.64 %s)' % (n(226.06 + GROW - 3.81), n(250.19 + GROW - 3.81)))
for j, q in enumerate(NEW): S.add(wire(71.12, 85.09 + 2.54 * j, 132.08, 85.09 + 2.54 * j))
S.save()
# ================================================================ 5. net class of the new pairs
fn = os.path.join(HW, 'AFE/MIRA_AFE.kicad_pro'); t = open(fn).read()
if '*/TX2_*' not in t:
    m = re.search(r'\{\s*"netclass": "LVDS",\s*"pattern": "\*/TX1_\*"\s*\}', t); assert m
    t = t[:m.end()] + ''.join(',\n      ' + re.sub('TX1', 'TX%d' % k, m[0]) for k in range(2, 8)) + t[m.end():]; open(fn, 'w').write(t)
print('done')
