#!/usr/bin/env python3
"""placer.py : first stage of the variant funnel - thousands of placements of the scope clamp diodes, scored without routing.

  placer.py extract board.kicad_pcb data.json [--side F|B]   geometry of the task (once per base board)
  placer.py run data.json out.jsonl --n N [--seed S] [--jobs J] N annealing runs with random weights, one line per result
  placer.py top out.jsonl K [--diverse D]                     the K best by score, at least D mm (mean) apart from each other
  placer.py apply board.kicad_pcb out.jsonl SEED out.kicad_pcb --data data.json   writes a placement into a board
  placer.py remember data.json out.jsonl SEED [joined length through]   keeps a placement (and how it routed) in library.jsonl;
                                                              later runs start a third of their searches from the remembered ones

Each net: lane end of the channel (x, 44.6) -> node pad of its diode -> input pin of the ADC ("fly-by": the line passes the
diode on its way). Proxy score of a placement (mm, lower is better):
  length    sum of |lane - node| + |node - pin|
  crossings number of crossings between these two-segment paths of different nets (each costs a layer change)
  spread    max - min of the path lengths inside one ADC
  crowd     diodes closer than 0.6 mm outline to outline (routing channels closed)
  rules     placement rules from rules.json (how far a part may sit from its anchor)
Annealing moves one diode to another free site / rotation, or swaps two diodes; outlines never overlap."""
import sys, json, math, random, re, os

def extract(fn, out, side):
    import pcbnew
    b = pcbnew.LoadBoard(fn); mm = pcbnew.ToMM
    ZONE = {'4': (37.4, 29.0, 58.4, 44.9), '5': (115.2, 29.0, 136.2, 44.9)}
    nets = {}
    for p in b.GetPads():
        n = p.GetNetname(); m = re.search(r'Net-\(D([45])\d\d-K1', n)
        if not m: continue
        d = nets.setdefault(n, {'half': m.group(1)}); f = p.GetParentFootprint(); r = f.GetReference()
        if r in ('U401', 'U501'): d['pin'] = (mm(p.GetPosition().x), mm(p.GetPosition().y))
        elif r[0] == 'R': d['lane'] = (mm(p.GetPosition().x), 44.6)
        elif r[0] == 'D': d['ref'] = r; d['pad'] = p.GetNumber()
    back = side == 'B'; shapes = None; diodes = {d['ref'] for d in nets.values() if 'ref' in d}
    for d in nets.values():
        f = b.FindFootprintByReference(d['ref'])
        if f.IsFlipped() != back: f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        d['rot0'] = f.GetOrientationDegrees()
        if shapes is None:      # outline and node pad of the diode for the four rotations, relative to its origin
            shapes = []
            for k in range(4):
                f.SetOrientationDegrees(d['rot0'] + 90 * k); f.SetPosition(pcbnew.VECTOR2I(0, 0))
                c = f.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox(); pd = [q for q in f.Pads() if q.GetNumber() == d['pad']][0]
                shapes.append({'box': [mm(c.GetLeft()), mm(c.GetTop()), mm(c.GetRight()), mm(c.GetBottom())], 'node': [mm(pd.GetPosition().x), mm(pd.GetPosition().y)]})
            f.SetOrientationDegrees(d['rot0'])
    for d in nets.values():      # where the diode stands now, as a start for the search (only if it keeps its side)
        f = b.FindFootprintByReference(d['ref']); d['pos0'] = [mm(f.GetPosition().x), mm(f.GetPosition().y), 0]
    obs = {'4': [], '5': []}
    lay = pcbnew.B_Cu if back else pcbnew.F_Cu; own = set(nets) | {p.GetNetname() for d in nets.values() for p in b.FindFootprintByReference(d['ref']).Pads()}
    for t in b.GetTracks():      # copper of other nets on the diode side: a diode pad must not land on it
        if t.GetNetname() in own: continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if not t.IsOnLayer(lay): continue
            r = mm(t.GetWidth(lay)) / 2 + 0.2; x, y = mm(t.GetPosition().x), mm(t.GetPosition().y); bx = [x - r, y - r, x + r, y + r]
        elif t.GetLayer() == lay:
            r = mm(t.GetWidth()) / 2 + 0.2; s, e = t.GetStart(), t.GetEnd()
            bx = [min(mm(s.x), mm(e.x)) - r, min(mm(s.y), mm(e.y)) - r, max(mm(s.x), mm(e.x)) + r, max(mm(s.y), mm(e.y)) + r]
            if (bx[2] - bx[0]) > 1.0 and (bx[3] - bx[1]) > 1.0: continue      # long diagonal: its box says nothing, the DRC will
        else: continue
        for h, z in ZONE.items():
            if bx[0] < z[2] and bx[2] > z[0] and bx[1] < z[3] and bx[3] > z[1]: obs[h].append(bx)
    for f in b.GetFootprints():
        if f.GetReference() in diodes or f.IsFlipped() != back: continue
        c = f.GetCourtyard(pcbnew.B_CrtYd if back else pcbnew.F_CrtYd).BBox()
        if c.GetWidth() == 0: c = f.GetBoundingBox(False, False)
        bx = [mm(c.GetLeft()), mm(c.GetTop()), mm(c.GetRight()), mm(c.GetBottom())]
        for h, z in ZONE.items():
            if bx[0] < z[2] and bx[2] > z[0] and bx[1] < z[3] and bx[3] > z[1]: obs[h].append(bx)
    json.dump({'board': os.path.abspath(fn), 'side': side, 'zone': ZONE, 'shapes': shapes, 'obs': obs,
               'nets': [dict(d, name=n) for n, d in sorted(nets.items()) if 'ref' in d and 'pin' in d]}, open(out, 'w'))
    print('nets', len(nets), 'obstacles', {h: len(v) for h, v in obs.items()})

def hit(a, c, g=0.0): return a[0] < c[2] + g and a[2] > c[0] - g and a[1] < c[3] + g and a[3] > c[1] - g
def ccw(a, b, c): return (c[1] - a[1]) * (b[0] - a[0]) - (b[1] - a[1]) * (c[0] - a[0])
def cross(p, q, r, s):
    return (ccw(p, r, s) > 0) != (ccw(q, r, s) > 0) and (ccw(p, q, r) > 0) != (ccw(p, q, s) > 0)

class Task:
    def __init__(self, data, step=0.4):
        self.d = data; self.nets = data['nets']; self.sh = data['shapes']; self.sites = {}
        for h, z in data['zone'].items():      # free sites per rotation
            S = []
            for k, s in enumerate(self.sh):
                bx = s['box']; x = z[0] - bx[0]
                while x + bx[2] <= z[2]:
                    y = z[1] - bx[1]
                    while y + bx[3] <= z[3]:
                        c = (x + bx[0], y + bx[1], x + bx[2], y + bx[3])
                        if not any(hit(c, o, 0.05) for o in data['obs'][h]): S.append((round(x, 3), round(y, 3), k))
                        y += step
                    x += step
            self.sites[h] = S
        self.byhalf = {h: [i for i, n in enumerate(self.nets) if n['half'] == h] for h in data['zone']}
        rf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rules.json'); R = json.load(open(rf)) if os.path.exists(rf) else {}
        self.rule = R.get('placement', {}).get('scope_clamp_diode', {'want': 6.0, 'max': 15.0, 'weight': 2.0})
    def box(self, p): b = self.sh[p[2]]['box']; return (p[0] + b[0], p[1] + b[1], p[0] + b[2], p[1] + b[3])
    def node(self, p): n = self.sh[p[2]]['node']; return (p[0] + n[0], p[1] + n[1])
    def length(self, i, p):
        n = self.nets[i]; nd = self.node(p); return math.dist(n.get('lane', n['pin']), nd) + math.dist(nd, n['pin'])
    def parts(self, P):
        L = [self.length(i, p) for i, p in enumerate(P)]; X = 0; crowd = 0; spread = 0.0
        for h, idx in self.byhalf.items():
            segs = []
            for i in idx:
                n = self.nets[i]; nd = self.node(P[i]); segs.append((n.get('lane', n['pin']), nd, n['pin']))
            for a in range(len(idx)):
                for c in range(a + 1, len(idx)):
                    A, C = segs[a], segs[c]
                    X += cross(A[0], A[1], C[0], C[1]) + cross(A[0], A[1], C[1], C[2]) + cross(A[1], A[2], C[0], C[1]) + cross(A[1], A[2], C[1], C[2])
                    if hit(self.box(P[idx[a]]), self.box(P[idx[c]]), 0.6): crowd += 1
            if idx: spread += max(L[i] for i in idx) - min(L[i] for i in idx)
        rule = 0.0      # placement rules (rules.json): distance of the part's node pad to its anchor above 'want' costs 'weight' per mm, above 'max' ten times that
        r = self.rule
        for i, p in enumerate(P):
            dd = math.dist(self.node(p), self.nets[i]['pin']); rule += r['weight'] * max(0.0, dd - r['want']) + 10 * r['weight'] * max(0.0, dd - r['max'])
        return {'length': round(sum(L), 1), 'crossings': int(X), 'spread': round(spread, 1), 'crowd': crowd, 'rules': round(rule, 1)}
    def cost(self, P, w): s = self.parts(P); return s['length'] + w[0] * s['crossings'] + w[1] * s['spread'] + w[2] * s['crowd'] + s['rules']
    def legal(self, P, i, p):
        bx = self.box(p); h = self.nets[i]['half']
        return not any(j != i and hit(bx, self.box(P[j])) for j in self.byhalf[h])
    def anneal(self, seed, steps=6000, start=None):
        rnd = random.Random(seed); w = (rnd.choice([2, 5, 10, 20]), rnd.choice([0, 0.5, 2]), rnd.choice([0, 2, 6]))
        P = [None] * len(self.nets)
        if start is not None:      # warm start: a remembered placement; the start temperature is lowered so it is refined, not destroyed
            P = [tuple(p) for p in start]
            if not all(self.legal(P, i, P[i]) for i in range(len(P))): P = [None] * len(self.nets); start = None
        fallback = False
        for h, idx in self.byhalf.items():      # random legal start
            for i in (rnd.sample(idx, len(idx)) if start is None else []):
                for _ in range(4000):
                    p = rnd.choice(self.sites[h]); P[i] = p
                    if not any(P[j] is not None and j != i and hit(self.box(p), self.box(P[j])) for j in idx): break
                else: fallback = True
        if fallback: P = [tuple(n['pos0']) for n in self.nets]      # zone too full for a random start: the present placement, annealed hot
        c = self.cost(P, w); T0 = 6.0 if start is None else 1.5
        for t in range(steps):
            T = T0 * (1 - t / steps) + 0.02; i = rnd.randrange(len(P)); h = self.nets[i]['half']; Q = list(P)
            if rnd.random() < 0.25:
                j = rnd.choice(self.byhalf[h]); Q[i], Q[j] = P[j], P[i]
            else:
                if rnd.random() < 0.5:      # near move
                    p = P[i]; q = (round(p[0] + rnd.choice([-0.8, -0.4, 0, 0.4, 0.8]), 3), round(p[1] + rnd.choice([-0.8, -0.4, 0, 0.4, 0.8]), 3), p[2])
                    if q not in self.siteset[h]: continue
                else: q = rnd.choice(self.sites[h])
                if not self.legal(P, i, q): continue
                Q[i] = q
            c2 = self.cost(Q, w)
            if c2 < c or rnd.random() < math.exp((c - c2) / T): P, c = Q, c2
        s = self.parts(P); s.update(seed=seed, w=w, P=P, warm=start is not None, score=round(s['length'] + 10 * s['crossings'] + 1.0 * s['spread'] + 3 * s['crowd'] + s['rules'], 1))
        return s

def _one(a):
    data, seed, steps, start = a; t = Task(data); t.siteset = {h: set(v) for h, v in t.sites.items()}
    return t.anneal(seed, steps, start)

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'library.jsonl')
def sig(data):      # a remembered placement fits a task with the same parts in the same order on the same side
    return data['side'] + ':' + ','.join(n['ref'] for n in data['nets'])
def remembered(data):
    if not os.path.exists(LIB): return []
    R = [r for r in map(json.loads, open(LIB)) if r.get('sig') == sig(data)]
    return sorted(R, key=lambda r: (-(r.get('routed') or {}).get('joined', -1), (r.get('routed') or {}).get('length', 1e9), r['score']))

if __name__ == '__main__':
    cmd = sys.argv[1]; opt = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    if cmd == 'extract': extract(sys.argv[2], sys.argv[3], opt('--side', 'F'))
    elif cmd == 'run':
        import multiprocessing as mp
        data = json.load(open(sys.argv[2])); n = opt('--n', 100); s0 = opt('--seed', 1); steps = opt('--steps', 6000)
        t = Task(data); print('free sites', {h: len(v) for h, v in t.sites.items()}, flush=True)
        with mp.Pool(opt('--jobs', 6)) as pool, open(sys.argv[3], 'a') as f:
            mem = [r['P'] for r in remembered(data)[:8]]; p0 = [n['pos0'] for n in data['nets']]
            starts = [None] * n
            for i in range(n):      # a third of the runs refine what is known: the present placement and the remembered ones
                if i % 3 == 0: starts[i] = ([p0] + mem)[(i // 3) % (1 + len(mem))]
            print('warm starts', sum(1 for s in starts if s is not None), 'remembered', len(mem), flush=True)
            for k, r in enumerate(pool.imap_unordered(_one, [(data, s0 + i, steps, starts[i]) for i in range(n)])):
                if r: f.write(json.dumps(r) + '\n'); f.flush()
    elif cmd == 'top':
        R = [json.loads(l) for l in open(sys.argv[2])]; K = int(sys.argv[3]); D = opt('--diverse', 1.5); R.sort(key=lambda r: r['score']); pick = []
        for r in R:
            if all(sum(math.dist(a[:2], c[:2]) for a, c in zip(r['P'], q['P'])) / len(r['P']) >= D for q in pick): pick.append(r)
            if len(pick) == K: break
        print('results', len(R), 'best', R[0]['score'], 'median', R[len(R) // 2]['score'], 'worst', R[-1]['score'])
        for r in pick: print('seed %-6d score %7.1f  length %6.1f  crossings %3d  spread %5.1f  crowd %2d' % (r['seed'], r['score'], r['length'], r['crossings'], r['spread'], r['crowd']))
    elif cmd == 'remember':      # placer.py remember data.json out.jsonl SEED [joined length through]  -> library.jsonl
        data = json.load(open(sys.argv[2])); r = [x for x in map(json.loads, open(sys.argv[3])) if x['seed'] == int(sys.argv[4])][0]
        e = {'sig': sig(data), 'board': os.path.basename(data['board']), 'P': r['P'], 'score': r['score'], 'proxy': {k: r[k] for k in ('length', 'crossings', 'spread', 'crowd', 'rules') if k in r}}
        if len(sys.argv) > 7: e['routed'] = {'joined': int(sys.argv[5]), 'length': float(sys.argv[6]), 'through': int(sys.argv[7])}
        open(LIB, 'a').write(json.dumps(e) + '\n'); print('remembered, library now', sum(1 for _ in open(LIB)))
    elif cmd == 'apply':
        import pcbnew
        b = pcbnew.LoadBoard(sys.argv[2]); r = [x for x in map(json.loads, open(sys.argv[3])) if x['seed'] == int(sys.argv[4])][0]
        data = json.load(open(opt('--data', ''))); MM = pcbnew.FromMM
        for n, p in zip(data['nets'], r['P']):
            f = b.FindFootprintByReference(n['ref'])
            if f.IsFlipped() != (data['side'] == 'B'): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(n['rot0'] + 90 * p[2]); f.SetPosition(pcbnew.VECTOR2I(MM(p[0]), MM(p[1])))
        pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(sys.argv[5]); print('applied seed', r['seed'])
