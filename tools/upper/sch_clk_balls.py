#!/usr/bin/env python3
"""sch_clk_balls.py fpga.kicad_sch : DAC clocks move to the balls at the west and east edges of the FPGA (rows B..G,
columns 15/16 and 1/2) and the clocks are re-paired inside the arrays RN209..RN212 so that the lines run to the channels
in lane order without crossing. SRL_SER and PA_RESET give up G15 / G16 and take C15 / D14."""
import re, sys, uuid
fn = sys.argv[1]; t = open(fn).read(); U = lambda: str(uuid.uuid4())
BALL = {'G16': 0, 'G15': 8, 'F16': 1, 'F15': 9, 'E16': 2, 'E15': 10, 'D16': 3, 'C16': 11,
        'F1': 15, 'F2': 7, 'E1': 14, 'E2': 6, 'D1': 13, 'C1': 5, 'C2': 12, 'B1': 4}
MOVE = {'SRL_SER': 'C15', 'PA_RESET': 'D14'}
ARR = {8: 2, 9: 10, 10: 3, 11: 11, 0: 0, 1: 8, 2: 1, 3: 9, 12: 4, 13: 12, 14: 5, 15: 13, 4: 6, 5: 14, 6: 7, 7: 15}
def block(s, start):
    d = 0
    for i in range(start, len(s)):
        if s[i] == '(': d += 1
        elif s[i] == ')':
            d -= 1
            if d == 0: return i + 1
# 1. clocks inside the arrays (section 10)
def ren(m):
    x, y = float(m.group(3)), float(m.group(4))
    if not (523.24 < x < 779.78 and 177.8 < y < 269.24): return m.group(0)
    return '(label "DAC_CLK%d%s" (at %s %s' % (ARR[int(m.group(1))], m.group(2) or '', m.group(3), m.group(4))
t, n = re.subn(r'\(label "DAC_CLK(\d+)(_F)?" \(at ([-\d.]+) ([-\d.]+)', ren, t)
# 2. pins of the FPGA
i = t.find('(symbol "MIRA:LFE5U-25F-BG256"'); lib = t[i:block(t, i)]; pins = {}
for um in re.finditer(r'\(symbol "LFE5U-25F-BG256_(\d+)_(\d+)"', lib):
    a = um.start()
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s*\(length ([\d.]+)\).*?\(number "(\w+)"', lib[a:block(lib, a)], re.S):
        pins[m.group(5)] = (int(um.group(1)), float(m.group(1)), float(m.group(2)), int(m.group(3)))
units = {int(m.group(4)): (float(m.group(1)), float(m.group(2))) for m in
         re.finditer(r'\(symbol \(lib_id "MIRA:LFE5U-25F-BG256"\) \(at ([-\d.]+) ([-\d.]+) (\d+)\) \(unit (\d+)\)', t)}
def pos(b):
    u, px, py, a = pins[b]; return round(units[u][0] + px, 2), round(units[u][1] - py, 2), (-1 if a == 0 else 1)
def detach(b):
    """remove what hangs on the ball; return the removed label / hierarchical label text (or None)"""
    global t
    x, y, d = pos(b)
    m = re.search(r'\(no_connect \(at %g %g\) \(uuid "[^"]+"\)\) ?' % (x, y), t)
    if m: t = t.replace(m.group(0), '', 1); return None
    for w in re.finditer(r'\(wire \(pts \(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)\) \(stroke \(width 0\) \(type default\)\) \(uuid "[^"]+"\)\) ?', t):
        g = [float(v) for v in w.groups()]
        if abs(g[1] - y) > 1e-3 or abs(g[3] - y) > 1e-3 or not (abs(g[0] - x) < 1e-3 or abs(g[2] - x) < 1e-3): continue
        ox = g[2] if abs(g[0] - x) < 1e-3 else g[0]
        k = re.search(r'\((label|hierarchical_label) "[^"]+"(?: \(shape \w+\))? \(at %g %g \d+\)' % (ox, y), t)
        lab = t[k.start():block(t, k.start())]
        t = t.replace(lab, '', 1).replace(w.group(0), '', 1); return lab
    raise SystemExit('nothing on ' + b)
def attach(b, name=None, hl=None):
    global t
    x, y, d = pos(b); k = t.find('(symbol (lib_id "MIRA:LFE5U-25F-BG256")')
    if name is None and hl is None: add = '(no_connect (at %g %g) (uuid "%s")) ' % (x, y, U())
    else:
        L = 10.16 if hl else 7.62; ang, just = (180, 'right') if d < 0 else (0, 'left')
        add = '(wire (pts (xy %g %g) (xy %g %g)) (stroke (width 0) (type default)) (uuid "%s")) ' % (x, y, x + d * L, y, U())
        if hl:
            h = re.sub(r'\(at [-\d.]+ [-\d.]+ \d+\)', '(at %g %g %d)' % (x + d * L, y, ang), hl, 1)
            h = re.sub(r'\(justify \w+\)', '(justify %s)' % just, h, 1); h = re.sub(r'\(uuid "[^"]+"\)', '(uuid "%s")' % U(), h)
            add += h + ' '
        else:
            add += '(label "%s" (at %g %g %d) (effects (font (size 1.27 1.27)) (justify %s bottom)) (uuid "%s")) ' % (name, x + d * L, y, ang, just, U())
    t = t[:k] + add + t[k:]
old = {}
for m in re.finditer(r'\(label "(DAC_CLK\d+_F)" \(at ([-\d.]+) ([-\d.]+)', t):
    if not (523.24 < float(m.group(2)) < 779.78 and 177.8 < float(m.group(3)) < 269.24): old[m.group(1)] = (float(m.group(2)), float(m.group(3)))
balls = set(BALL) | set(MOVE.values())
for b in pins:                                   # the balls that carry a clock now
    x, y, d = pos(b)
    if any(abs(p[0] - (x + d * 7.62)) < 1e-3 and abs(p[1] - y) < 1e-3 for p in old.values()): balls.add(b)
kept = {}
for b in sorted(balls):
    lab = detach(b)
    if lab:
        nm = re.match(r'\((?:label|hierarchical_label) "([^"]+)"', lab).group(1)
        if nm in MOVE: kept[nm] = lab
assert set(kept) == set(MOVE), kept.keys()
for b in sorted(balls):
    if b in BALL: attach(b, name='DAC_CLK%d_F' % BALL[b])
    elif b in MOVE.values():
        nm = [k for k, v in MOVE.items() if v == b][0]
        if kept[nm].startswith('(hierarchical_label'): attach(b, hl=kept[nm])
        else: attach(b, name=nm)
    else: attach(b)
open(fn, 'w').write(t); print('array labels', n, 'balls touched', len(balls))
