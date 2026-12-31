"""necks.py NET SOURCE_PAD BOARD : lists pads that hang on a copper neck narrower than about .25 mm (DRC does not see it)"""
import sys
import os; T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'irdrop_power.py'); s=open(T).read(); head=s[:s.index('def run(k)')].replace("os.path.abspath(__file__)",repr(T)); net,srcp,brd=sys.argv[1:4]; sys.argv=['x',brd]
g={'__name__':'q'}; exec(head,g); S=g['S']; a="    n = len(idx); src"
S=S.replace(a,"""    par = list(range(len(idx)))
    def f(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for x, y, _, _ in ed: par[f(x)] = f(y)
    z = f(idx[('p', R['src'])]); L = [k[1] for k in idx if k[0] == 'p']; print(name, 'pads', len(L), 'off the main piece', [k for k in L if f(idx[('p', k)]) != z]); raise SystemExit
"""+a); h={'__name__':'x'}
try: exec(S,h); h['solve'](net,{'src':srcp,'nets':[net],'load':{},'links':[],'v':5,'lo':0,'note':''})
except SystemExit: pass
