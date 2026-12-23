#!/usr/bin/env python3
"""lcsc.py MAP.csv FILE.kicad_sch... : writes LCSC part numbers into the symbols. MAP lines: value,package,LCSC (package = start of the
footprint name after the library, or a reference such as C161 for a single part). Nothing else in the sheet changes."""
import re, sys, csv, collections
M = {(r[0], r[1]): r[2] for r in csv.reader(open(sys.argv[1])) if r and r[0][0] != '#'}; done = collections.Counter(); miss = collections.Counter()
def block(s, i):
    d = 0; q = False
    for k in range(i, len(s)):
        c = s[k]
        if c == '"' and s[k - 1] != '\\': q = not q
        if q: continue
        d += (c == '(') - (c == ')')
        if d == 0: return k + 1
for f in sys.argv[2:]:
    s = open(f).read(); out = []; p = 0
    for m in re.finditer(r'\(symbol\s+\(lib_id', s):
        e = block(s, m.start()); b = s[m.start():e]; g = lambda n: (re.search(r'\(property "%s" "([^"]*)"' % n, b) or [None, ''])[1]
        ref, val, fp = g('Reference'), g('Value'), g('Footprint').split(':')[-1]
        if not fp or ref.startswith('#'): continue
        code = M.get((val, ref)) or next((c for (v, k), c in M.items() if v == val and fp.startswith(k)), None)
        if not code:
            if g('LCSC') in ('', 'TBD', '~'): miss[(val, fp)] += 1
            continue
        if '(property "LCSC"' in b: n = re.sub(r'(\(property "LCSC" )"[^"]*"', r'\1"%s"' % code, b)
        else:
            a = re.search(r'\(at ([-\d. ]+)\)', b)[1].split(); i = b.index('(pin "') if '(pin "' in b else b.index('(instances')
            n = b[:i] + '(property "LCSC" "%s" (at %s %s 0) (effects (font (size 1.27 1.27)) (hide yes))) ' % (code, a[0], a[1]) + b[i:]
        if n != b: done[(val, fp[:20], code)] += 1
        out += [s[p:m.start()], n]; p = e
    out.append(s[p:]); open(f, 'w').write(''.join(out))
print('symbols changed', sum(done.values())); print('still without a number', dict(miss))
