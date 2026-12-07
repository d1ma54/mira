#!/usr/bin/env python3
"""net_islands.py board.kicad_pcb regex : for every net whose short name matches, the groups of pads that are joined by copper.
A fully routed net is one group."""
import sys, re, collections, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; pat = re.compile(sys.argv[2])
by = collections.defaultdict(lambda: {'p': [], 't': []})
for p in b.GetPads():
    if pat.search(p.GetNetname().split('/')[-1]): by[p.GetNetname()]['p'].append(p)
for t in b.GetTracks():
    if t.GetNetname() in by: by[t.GetNetname()]['t'].append(t)
for net, d in sorted(by.items()):
    items = d['p'] + d['t']; par = list(range(len(items)))
    def f(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            la, lc = items[i].GetLayerSet(), items[j].GetLayerSet()
            cm = [l for l in la.CuStack() if lc.Contains(l)]
            if cm and items[i].GetEffectiveShape(cm[0]).Collide(items[j].GetEffectiveShape(cm[0]), 0): par[f(i)] = f(j)
    g = collections.defaultdict(list)
    for i, it in enumerate(items): g[f(i)].append(it)
    groups = [v for v in g.values() if any(isinstance(x, pcbnew.PAD) for x in v)]
    loose = [v for v in g.values() if not any(isinstance(x, pcbnew.PAD) for x in v)]
    print('%s: %d pads, %d groups%s' % (net.split('/')[-1], len(d['p']), len(groups), ', loose copper %d' % len(loose) if loose else ''))
    if len(groups) > 1 or '-v' in sys.argv:
        for v in groups:
            pads = sorted(('%s.%s' % (x.GetParentFootprint().GetReference(), x.GetNumber()), round(mm(x.GetPosition().x), 1), round(mm(x.GetPosition().y), 1)) for x in v if isinstance(x, pcbnew.PAD))
            tr = [x for x in v if not isinstance(x, pcbnew.PAD)]
            xs = [mm(q.x) for x in tr for q in (x.GetStart(), x.GetEnd())] or [0]; ys = [mm(q.y) for x in tr for q in (x.GetStart(), x.GetEnd())] or [0]
            print('   ', ' '.join('%s(%.1f,%.1f)' % p for p in pads), '| copper x %.1f-%.1f y %.1f-%.1f' % (min(xs), max(xs), min(ys), max(ys)) if tr else '| no copper')
