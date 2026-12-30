"""r015_sch.py POWER_SHEET : R123 and R133, 0.22 ohm between the +-15 V regulators and the ceramics of the channels (30.12.2026). Runs once on the sheet of 73f8e6f/0e349f9.
On the regulator side stay the sense resistor, 100 nF and, at +15 V, the damper and the clamp diode; the rail symbols and the big ceramics move behind the new resistors."""
import re, sys, uuid
F = sys.argv[1]; s = open(F).read(); assert 'R123' not in s; NS = uuid.UUID('6f7f0f36-3012-4f15-8d15-000000000015'); U = lambda k: str(uuid.uuid5(NS, k))
def block(i):
    d, q, j = 0, False, i
    while True:
        c = s[j]
        if c == '"' and s[j - 1] != '\\': q = not q
        elif not q: d += (c == '(') - (c == ')')
        j += 1
        if d == 0: return i, j
def sym(ref=None, at=None, lib=None):
    for m in re.finditer(r'\(symbol \(lib_id "([^"]+)"\) \(at ([\d.]+) ([\d.]+)', s):
        i, j = block(m.start()); t = s[i:j]
        if ref and f'"Reference" "{ref}"' in t or at and m[1] == lib and (float(m[2]), float(m[3])) == at: return i, j
    raise SystemExit(f'no {ref or at}')
fmt = lambda v: ('%.4f' % v).rstrip('0').rstrip('.')
def moved(t, dx, dy=0): return re.sub(r'\(at ([\d.]+) ([\d.]+)', lambda m: f'(at {fmt(float(m[1]) + dx)} {fmt(float(m[2]) + dy)}', t)
def move(dx, **k):
    global s
    i, j = sym(**k); s = s[:i] + moved(s[i:j], dx) + s[j:]
def copy(key, dx, dy, refs, sub=(), **k):
    """a copy with fresh ids"""
    global s
    i, j = sym(**k); n = [0]
    def u(m): n[0] += 1; return f'(uuid "{U(key + str(n[0]))}")'
    t = re.sub(r'\(uuid "[^"]+"\)', u, moved(s[i:j], dx, dy)).replace(*refs)
    for a, c in sub: assert a in t, a; t = t.replace(a, c)
    s = s[:j] + ' ' + t + s[j:]
def cut(kind, *pts):
    global s
    p = r'\s+'.join(rf'\(xy {fmt(x)} {fmt(y)}\)' for x, y in pts) if kind == 'wire' else rf'\(at {fmt(pts[0][0])} {fmt(pts[0][1])}\)'
    m = [m for m in re.finditer(rf'\({kind} (?:\(pts )?{p}', s)]; assert len(m) == 1, (kind, pts, len(m)); i, j = block(m[0].start()); s = s[:i] + s[j:].lstrip(' ')
def add(t): 
    global s
    i = s.index('(junction '); s = s[:i] + t + ' ' + s[i:]
wire = lambda a, c: add(f'(wire (pts (xy {fmt(a[0])} {fmt(a[1])}) (xy {fmt(c[0])} {fmt(c[1])})) (stroke (width 0) (type default)) (uuid "{U("w%s%s" % (a, c))}"))')
dot = lambda x, y: add(f'(junction (at {fmt(x)} {fmt(y)}) (diameter 0) (color 0 0 0 0) (uuid "{U("j%s,%s" % (x, y))}"))')
G = 'power:GND'
for y, g in ((48.26, 55.88), (73.66, 81.28)):
    cut('wire', (299.72, y), (373.38, y)); cut('wire', (330.2, g), (340.36, g)); cut('junction', (335.28, g))
# +15 V: R120, C154, R122 + C155, D105 | R123 | C153
copy('g153', 38.1, 0, ('#PWR0017', '#PWR0243'), at=(335.28, 55.88), lib=G); move(-5.08, at=(335.28, 55.88), lib=G)
move(-10.16, ref='C154'); move(43.18, ref='C153'); move(-10.16, ref='R122'); move(-10.16, ref='C155'); move(-10.16, at=(350.52, 63.5), lib=G); move(-10.16, ref='D105'); move(-10.16, at=(360.68, 55.88), lib=G)
wire((299.72, 48.26), (359.41, 48.26)); wire((367.03, 48.26), (391.16, 48.26)); cut('junction', (360.68, 48.26)); dot(373.38, 48.26); move(17.78, at=(373.38, 48.26), lib='power:+15V')
# -15 V: R130, C164 | R133 | C163, R132 + C165, D106
i, j = sym(at=(335.28, 81.28), lib=G); ref = re.search(r'#PWR\d+', s[i:j])[0]
copy('g163', 15.24, 0, (ref, '#PWR0244'), at=(335.28, 81.28), lib=G); move(-5.08, at=(335.28, 81.28), lib=G)
move(-10.16, ref='C164'); move(20.32, ref='C163')
for r in ('D106', 'R132', 'C165'): move(12.7, ref=r)
move(12.7, at=(360.68, 81.28), lib=G); move(12.7, at=(350.52, 88.9), lib=G)
wire((299.72, 73.66), (336.55, 73.66)); wire((344.17, 73.66), (391.16, 73.66)); cut('junction', (340.36, 73.66)); cut('junction', (360.68, 73.66)); dot(363.22, 73.66); dot(373.38, 73.66); move(17.78, at=(373.38, 73.66), lib='power:-15V')
# the resistors, lying in the rail
for r, x, y in (('R123', 363.22, 48.26), ('R133', 340.36, 73.66)):
    i, j = sym(ref='R122'); X, Y = map(float, re.search(r'\(at ([\d.]+) ([\d.]+)', s[i:j]).groups())
    copy(r, x - X, y - Y, ('"R122"', f'"{r}"'), [('"Value" "1R"', '"Value" "0.22R 1%"'), ('"C22936"', '"C705470"'), ('R_0603_1608Metric', 'R_0402_1005Metric')], ref='R122'); i, j = sym(ref=r); t = s[i:j]
    t = t.replace(f'(at {fmt(x)} {fmt(y)} 0) (unit', f'(at {fmt(x)} {fmt(y)} 90) (unit', 1)
    t = re.sub(r'("Reference" "\w+" )\(at [^)]+\) \(effects \(font \(size 1.27 1.27\)\) \(justify left\)\)', rf'\1(at {fmt(x)} {fmt(y - 4.445)} 90) (effects (font (size 1.27 1.27)))', t)
    t = re.sub(r'("Value" "[^"]+" )\(at [^)]+\) \(effects \(font \(size 1.27 1.27\)\) \(justify left\)\)', rf'\1(at {fmt(x)} {fmt(y - 2.54)} 90) (effects (font (size 1.27 1.27)))', t); s = s[:i] + t + s[j:]
# the rails are now driven through resistors
i, j = sym(at=(86.36, 218.44), lib='power:PWR_FLAG')
for k, y in ((101, 48.26), (102, 73.66)): copy(f'f{k}', 381 - 86.36, y - 218.44, ('#FLG0004', f'#FLG0{k}'), at=(86.36, 218.44), lib='power:PWR_FLAG'); dot(381, y)
old = '1 Ω + 10 µF: output ESR for LM337 with ceramics.'; assert s.count(old) == 1
s = s.replace(old, '0.22 Ω (R123, R133) keeps the channel ceramics off the regulators; without it the −15 V loop has less than 15° of phase margin.')
open(F, 'w').write(s)
