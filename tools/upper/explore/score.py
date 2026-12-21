#!/usr/bin/env python3
"""score.py <variant dir> : one line of numbers for a finished pipeline run + score.json.
Lower is better for every number except 'joined'."""
import sys, re, json, os, statistics
D = sys.argv[1]; rd = lambda n: open(os.path.join(D, n)).read() if os.path.exists(os.path.join(D, n)) else ''
s = {'name': os.path.basename(D.rstrip('/'))}
m = re.search(r'taps done .*failed (\d+)', rd('ref.log')); s['ref_failed'] = int(m.group(1)) if m else None
s['sr_failed'] = sum(len(re.findall(r"'SR", x)) for x in re.findall(r'^failed: (\[.*?\])', rd('srrow.log') + rd('srfpg.log'), re.M))
m = re.search(r'SCORE joined (\d+) of (\d+) \| length (\d+) mm \| through vias (\d+) \| microvias (\d+) \| failed (\[.*\])', rd('scope.log'))
if m: s.update(scope_joined=int(m.group(1)), scope_total=int(m.group(2)), scope_len=int(m.group(3)), scope_thr=int(m.group(4)), scope_micro=int(m.group(5)), scope_failed=m.group(6))
L = {}
for d, ok, ln in re.findall(r'^(D\d+)\s+lane x\s+[\d.]+\s+(ok|FAIL)\s+([\d.]+) mm', rd('scope.log'), re.M):
    if ok == 'ok': L[d] = float(ln)
if L:
    s['scope_len_max'] = max(L.values()); s['scope_len_spread'] = round(max(L.values()) - min(L.values()), 1)
    pairs = [abs(L[k] - L['D5' + k[2:]]) for k in L if k.startswith('D4') and 'D5' + k[2:] in L]      # same channel number on the two halves
    s['mirror_diff_mean'] = round(statistics.mean(pairs), 1) if pairs else None
try:
    v = json.load(open(os.path.join(D, 'drc.json')))['violations']; s['drc_errors'] = sum(1 for x in v if x['severity'] == 'error')
except Exception: s['drc_errors'] = None
m = re.search(r'open lane ends (\d+) can leave north (\d+) blocked (\d+)', rd('lanes.log')); s['lanes_blocked'] = int(m.group(3)) if m else None
json.dump(s, open(os.path.join(D, 'score.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(s, ensure_ascii=False))
