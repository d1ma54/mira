#!/usr/bin/env python3
"""lvds_lengths.py board : total copper length of every LVDS / ADC clock net (FPGA ball -> ADC pin or coupling cap), pair skew."""
import sys,re,collections,pcbnew
mm=pcbnew.ToMM
b=pcbnew.LoadBoard(sys.argv[1])
rx=re.compile(r'/(S[AB])_(D[PN]\d|DCO_[PN]|FCO_[PN]|CLK_[PN])$')
L=collections.defaultdict(float); V=collections.Counter()
for t in b.GetTracks():
    m=rx.search(t.GetNetname())
    if not m: continue
    if t.Type()==pcbnew.PCB_VIA_T: V[m.group(1)+'_'+m.group(2)]+=1
    else: L[m.group(1)+'_'+m.group(2)]+=mm(t.GetLength())
def partner(n):
    a,s=n.split('_',1)
    if s.startswith('DP'): return a+'_DN'+s[2:]
    if s.endswith('_P'): return a+'_'+s[:-2]+'_N'
rows=[]
for n in sorted(L):
    p=partner(n)
    if p: rows.append((n,p,L[n],L[p],L[n]-L[p],V[n],V[p]))
for n,p,a,c,d,va,vc in rows: print('%-10s %6.2f  %-10s %6.2f  P-N %+5.2f  vias %d/%d'%(n,a,p,c,d,va,vc))
print('max |skew| %.2f mm'%max(abs(r[4]) for r in rows))
