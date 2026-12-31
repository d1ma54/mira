#!/usr/bin/env python3
"""hops.py RESULT OUT NAME[@x]... : lists short dives to the other side (both ends vias, under 3 mm); for the named units the dive is drawn on the layer it came from."""
import sys
src, dst, names = sys.argv[1], sys.argv[2], sys.argv[3:]; out = []; name = ''; gone = []
for l in open(src).read().split('\n'):
    f = l.split()
    if f[:1] == ['net']: name = f[2]; gone = []
    if f[:1] == ['path']:
        v = f[2:]; p = [(int(v[i]), float(v[i + 1]), float(v[i + 2])) for i in range(0, len(v), 3)]; i = 1
        while i < len(p):
            if p[i][0] != p[i - 1][0]:
                j = next((k for k in range(i + 1, len(p)) if p[k][0] != p[k - 1][0]), None)
                if j and p[j][0] == p[i - 1][0]:
                    n = sum(abs(p[k][1] - p[k - 1][1]) + abs(p[k][2] - p[k - 1][2]) for k in range(i + 1, j))
                    if n < 3:
                        print('%-16s layer %d, %.2f mm at %.2f %.2f' % (name, p[i][0], n, *p[i][1:]))
                        if name in names: gone += [p[i][1:], p[j][1:]]; p[i:j] = [(p[j][0], *q[1:]) for q in p[i:j]]; q = []; [q.append(z) for z in p if not q or q[-1] != z]; p = q; continue
            i += 1
        l = 'path %d ' % len(p) + ' '.join('%d %.3f %.3f' % q for q in p)
    if f[:1] == ['via'] and (float(f[1]), float(f[2])) in gone: continue
    out.append(l)
open(dst, 'w').write('\n'.join(out))
