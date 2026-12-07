#!/usr/bin/env python3
"""block.py : variant search for one block of the board - move a few parts, lay the nets of the block again, score.

  block.py run  block.json out.jsonl --n N [--seed S] [--jobs J]   N variants, one JSON line each
  block.py top  out.jsonl K                                        the best K
  block.py apply block.json out.jsonl ID board_out.kicad_pcb       writes variant ID to a board file (for DRC and review)

block.json:
  base   board file the variants start from
  parts  {ref: {"dx": [min, max], "dy": [min, max], "rot": [0, 90, ...], "step": 0.25}}   moves relative to the present place
  tied   [[ref, ref, ...], ...]  parts that move together (same dx, dy, rot)
  rip    [regex, ...]  nets taken out north of y_keep (default 45.0; copper that reaches below it - the lanes - stays)
  route  [{"nets": regex, "ownc": 0.2}, ...]  groups laid in this order, nets inside a group shortest first
  variant 0 is always "no part moved": it shows what re-routing alone gives."""
import sys, os, json, re, math, random, time
sys.path.insert(0, '/home/dima54/Projects/mira/tools/upper')
import pcbnew      # before numba (netjoin): otherwise the SWIG containers of pcbnew are not iterable
from gridroute import Items, mm
import gridroute
from netjoin import Joiner

KEEP = []
def build(cfg, seed, write=None):
    gridroute.M = 0.004
    rnd = random.Random(seed); b = pcbnew.LoadBoard(cfg['base']); MM = pcbnew.FromMM; t0 = time.time()
    ykeep = cfg.get('y_keep', 45.0); moves = {}
    groups = [g for g in cfg.get('tied', [])] + [[r] for r in cfg['parts'] if not any(r in g for g in cfg.get('tied', []))]
    for g in groups:
        p = cfg['parts'][g[0]]; st = p.get('step', 0.25)
        if seed == 0: dx = dy = 0.0; rot = 0
        else:
            dx = round(rnd.uniform(*p['dx']) / st) * st; dy = round(rnd.uniform(*p['dy']) / st) * st; rot = rnd.choice(p.get('rot', [0]))
        for r in g: moves[r] = (dx, dy, rot)
    for r, (dx, dy, rot) in moves.items():
        f = b.FindFootprintByReference(r); q = f.GetPosition()
        f.SetOrientationDegrees(f.GetOrientationDegrees() + rot); f.SetPosition(pcbnew.VECTOR2I(q.x + MM(dx), q.y + MM(dy)))
    rip = [re.compile(x) for x in cfg['rip']]; ripped = 0
    for t in list(b.GetTracks()):
        n = t.GetNetname().split('/')[-1]
        if not any(x.search(n) for x in rip): continue
        if t.Type() == pcbnew.PCB_VIA_T: ymax = mm(t.GetPosition().y)
        else: ymax = max(mm(t.GetStart().y), mm(t.GetEnd().y))
        if ymax < ykeep: b.Remove(t); KEEP.append(t); ripped += 1      # the removed objects must stay alive: freeing them breaks pcbnew
    # legality: outlines of moved parts against other parts of their side, their pads against copper that stays
    def cbox(f):
        c = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd).BBox(); return (mm(c.GetLeft()), mm(c.GetTop()), mm(c.GetRight()), mm(c.GetBottom()))
    hit = lambda a, c, g=0.0: a[0] < c[2] + g and a[2] > c[0] - g and a[1] < c[3] + g and a[3] > c[1] - g
    res = {'id': seed, 'moves': moves}
    it = Items(b)
    for r in moves:
        f = b.FindFootprintByReference(r); bx = cbox(f)
        for g in b.GetFootprints():
            if g.GetReference() != r and g.IsFlipped() == f.IsFlipped() and hit(bx, cbox(g)): res.update(legal=False, why='%s on %s' % (r, g.GetReference())); return res
        for p in f.Pads():
            q = p.GetBoundingBox(); pb = (mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom())); net = p.GetNetname()
            lays = [l for l in gridroute.CU if p.IsOnLayer(l)]
            for a in it.tr:
                if a[6] != net and a[5] in lays and hit(pb, (min(a[0], a[2]), min(a[1], a[3]), max(a[0], a[2]), max(a[1], a[3])), 0.2 + a[4]):
                    res.update(legal=False, why='%s pad on %s' % (r, a[6].split('/')[-1])); return res
            for v in it.vi:
                if v[5] != net and (v[6] or v[3] in lays or v[4] in lays) and hit(pb, (v[0] - v[2], v[1] - v[2], v[0] + v[2], v[1] + v[2]), 0.35 if v[6] else 0.2):
                    res.update(legal=False, why='%s pad on via of %s' % (r, v[5].split('/')[-1])); return res
    res['legal'] = True
    J = Joiner(b, it, log=lambda *a: None); joined = total = thr = mic = 0; L = 0.0; per = {}; failed = []
    names = [str(n) for n in b.GetNetsByName()]
    for grp in cfg['route']:
        x = re.compile(grp['nets']); ns = [n for n in names if x.search(n.split('/')[-1])]
        def span(n):
            ps = J.pieces(n); pts = [(q[0], q[1]) for p in ps for q in p[1]]
            return max(math.dist(a, c) for a in pts for c in pts) if len(pts) > 1 else 0
        for n in sorted(ns, key=span):
            r = J.join(n, margin=grp.get('margin', 3.0), ownc=grp.get('ownc', 0.2), limit=grp.get('limit', 1500000))
            total += 1; joined += r[0]; L += r[1]; thr += r[2]; mic += r[3]; per[n.split('/')[-1]] = round(r[1], 1) if r[0] else None
            if not r[0]: failed.append(n.split('/')[-1])
    dac = [v for k, v in per.items() if v is not None and k.startswith('DAC_')]
    res.update(joined=joined, total=total, length=round(L, 1), through=thr, micro=mic, failed=failed, per=per, ripped=ripped,
               dac_spread=round(max(dac) - min(dac), 1) if dac else None, seconds=round(time.time() - t0))
    res['score'] = round(1000 * (total - joined) + L + 3 * thr + mic, 1)
    if write: J.write(write)
    return res

def _one(a):
    cfg, seed = a
    try: return build(cfg, seed)
    except Exception as e: return {'id': seed, 'legal': False, 'why': 'error %r' % (e,)}

if __name__ == '__main__':
    cmd = sys.argv[1]; opt = lambda k, d: type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
    if cmd == 'run':
        import multiprocessing as mp
        cfg = json.load(open(sys.argv[2])); n = opt('--n', 20); s0 = opt('--seed', 0)
        with mp.Pool(opt('--jobs', 6), maxtasksperchild=1) as pool, open(sys.argv[3], 'a') as f:
            for r in pool.imap_unordered(_one, [(cfg, s0 + i) for i in range(n)]): f.write(json.dumps(r) + '\n'); f.flush()
    elif cmd == 'top':
        R = [json.loads(l) for l in open(sys.argv[2])]; ok = sorted((r for r in R if r.get('legal') and 'score' in r), key=lambda r: r['score'])
        print('variants %d, legal and routed %d, all nets joined %d' % (len(R), len(ok), sum(1 for r in ok if r['joined'] == r['total'])))
        for r in ok[:int(sys.argv[3])]:
            print('id %-5d joined %2d/%-2d length %6.1f thr %2d micro %2d dac_spread %s  %s  failed %s' % (r['id'], r['joined'], r['total'], r['length'], r['through'], r['micro'], r['dac_spread'],
                  ' '.join('%s(%+.2f,%+.2f,%d)' % (k, v[0], v[1], v[2]) for k, v in r['moves'].items()), r['failed']))
    elif cmd == 'apply':
        cfg = json.load(open(sys.argv[2])); r = build(cfg, int(sys.argv[4]), write=sys.argv[5]); print(json.dumps({k: v for k, v in r.items() if k != 'per'}))
