#!/usr/bin/env python3
"""scope_out.py board.kicad_pcb [--dry] [--half L|R] [--max N] : outputs of the scope drivers (step 6.5.3-6.5.4).
Each of the 32 nets: lane end of the channel (In1 / In6, y 44.6) + input pin of the AD9637 + capacitor at the pin + clamp diode.
Nets are laid nearest to their ADC first. Prints per net: joined or not, length, vias; the last line is the score used to
compare placements: nets joined, total length, through vias."""
import sys, re, time
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import pcbnew
from gridroute import *
import gridroute
from netjoin import Joiner
gridroute.M = 0.004
fn = sys.argv[1]; DRY = '--dry' in sys.argv
half = sys.argv[sys.argv.index('--half') + 1] if '--half' in sys.argv else None
nmax = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 99
b = pcbnew.LoadBoard(fn); it = Items(b); J = Joiner(b, it, log=lambda *a: print(*a, flush=True))
nets = {}
for p in b.GetPads():
    n = p.GetNetname(); m = re.search(r'Net-\(D([45])\d\d-K1', n)
    if not m: continue
    d = nets.setdefault(n, {'half': 'L' if m.group(1) == '4' else 'R'})
    r = p.GetParentFootprint().GetReference()
    if r in ('U401', 'U501'): d['adc'] = (mm(p.GetPosition().x), mm(p.GetPosition().y))
    if r[0] == 'R': d['lane'] = mm(p.GetPosition().x)
order = sorted((n for n in nets if (not half or nets[n]['half'] == half) and 'adc' in nets[n]), key=lambda n: abs(nets[n].get('lane', nets[n]['adc'][0]) - nets[n]['adc'][0]))[:nmax]
ok = 0; LT = 0.0; VT = 0; MT = 0; t0 = time.time(); bad = []
for n in order:
    r = J.join(n, margin=3.0, first=lambda p: any(q[1] > 46 for q in p[1]) or any(max(s[1], s[3]) > 46 for s in p[0]))
    print('%-8s lane x %6.2f  %s  %.1f mm, %d through, %d micro  (%.0f s)' % (n.split('(')[1][:4], nets[n].get('lane', 0), 'ok  ' if r[0] else 'FAIL', r[1], r[2], r[3], time.time() - t0), flush=True)
    if r[0]: ok += 1
    else: bad.append(n.split('(')[1][:4])
    LT += r[1]; VT += r[2]; MT += r[3]
print('SCORE joined %d of %d | length %.0f mm | through vias %d | microvias %d | failed %s' % (ok, len(order), LT, VT, MT, bad))
if not DRY: J.write(fn)
