#!/usr/bin/env python3
"""Board change journal helper: facts + before/after SVGs for one commit.

usage: pcb_journal.py <repo> <commit> <img_dir> <facts_dir> [--wt <worktree>] [--theme <slug>] [--base <commit>]
       (--base or the variable JOURNAL_BASE: a version made of several commits is compared with that commit)

For <commit> it checks out <commit>^ and <commit> in a temporary git worktree
(created if missing, removed at the end unless --wt was given), and writes:
  <img_dir>/<date>-<theme>-before.svg / -after.svg          board, cropped to the changed area
  <img_dir>/<date>-<theme>-sch-before.svg / -sch-after.svg   changed schematic sheet (if any)
  <facts_dir>/<hash>.json                                    what changed (for writing the entry)
Only the relevant copper layers are exported (layers carrying the changed items) plus Edge.Cuts.
"""
import sys, os, re, json, subprocess, shutil, tempfile, collections, argparse
import pcbnew

MM = 1e6
def r(v): return round(v / MM, 3)

def sh(*a, cwd=None, check=True):
    return subprocess.run(a, cwd=cwd, check=check, capture_output=True, text=True).stdout

# ---------------------------------------------------------------- board diff
def board_items(path):
    b = pcbnew.LoadBoard(path)
    items = {}
    for t in b.GetTracks():
        bb = t.GetBoundingBox()
        box = (r(bb.GetLeft()), r(bb.GetTop()), r(bb.GetRight()), r(bb.GetBottom()))
        n = t.GetNetname()
        if t.Type() == pcbnew.PCB_VIA_T:
            vt = int(t.GetViaType())
            k = ('via', r(t.GetPosition().x), r(t.GetPosition().y), n, r(t.GetWidth(pcbnew.F_Cu)), r(t.GetDrill()), vt)
            items[k] = ('via:' + ('micro' if vt == 1 else 'through' if vt == 4 else 'blind'), n, box, 0.0,
                        [b.GetLayerName(l) for l in t.GetLayerSet().Seq()])
        else:
            s, e = t.GetStart(), t.GetEnd()
            lay = b.GetLayerName(t.GetLayer())
            k = ('arc' if t.Type() == pcbnew.PCB_ARC_T else 'seg', lay,
                 tuple(sorted([(r(s.x), r(s.y)), (r(e.x), r(e.y))])), n, r(t.GetWidth()))
            items[k] = (lay, n, box, t.GetLength() / MM, [lay])
    fps = {}
    for f in b.GetFootprints():
        bb = f.GetBoundingBox(False)
        fps[f.GetReference()] = ((r(f.GetPosition().x), r(f.GetPosition().y), round(f.GetOrientationDegrees(), 1),
                                  b.GetLayerName(f.GetLayer())),
                                 (r(bb.GetLeft()), r(bb.GetTop()), r(bb.GetRight()), r(bb.GetBottom())),
                                 f.GetValue(), f.GetFPIDAsString())
    zones = {}
    for z in b.Zones():
        lays = tuple(sorted(b.GetLayerName(l) for l in z.GetLayerSet().Seq()))
        bb = z.GetBoundingBox()
        zones[(z.GetNetname(), lays, round(z.Outline().Area() / 1e12, 2), z.GetIsRuleArea())] = \
            (r(bb.GetLeft()), r(bb.GetTop()), r(bb.GetRight()), r(bb.GetBottom()))
    eb = b.GetBoardEdgesBoundingBox()
    edges = (r(eb.GetLeft()), r(eb.GetTop()), r(eb.GetRight()), r(eb.GetBottom()))
    b.BuildConnectivity()
    unrouted = b.GetConnectivity().GetUnconnectedCount(True)
    ds = b.GetDesignSettings()
    return dict(items=items, fps=fps, zones=zones, edges=edges, unrouted=unrouted,
                copper=b.GetCopperLayerCount(), thickness=r(ds.GetBoardThickness()),
                nfp=len(fps), ntracks=len(items))

def board_diff(A, B):
    add = set(B['items']) - set(A['items']); rem = set(A['items']) - set(B['items'])
    boxes = []; lay = collections.Counter(); nets = collections.Counter(); lenadd = lenrem = 0.0
    vias = collections.Counter(); widths = collections.Counter()
    for side, keys, src in (('+', add, B), ('-', rem, A)):
        for k in keys:
            l, n, box, ln, lays = src['items'][k]
            boxes.append(box); nets[n.split('/')[-1] or '(no net)'] += 1
            if l.startswith('via'):
                vias[side + l] += 1
                for x in lays: lay[x] += 1
            else:
                lay[l] += 1
                if side == '+': widths[k[4]] += 1
            if side == '+': lenadd += ln
            else: lenrem += ln
    moved, added, removed, changed = [], [], [], []
    for ref in sorted(set(A['fps']) | set(B['fps'])):
        a, b = A['fps'].get(ref), B['fps'].get(ref)
        if a and b:
            if a[0] != b[0]:
                dx, dy = round(b[0][0] - a[0][0], 3), round(b[0][1] - a[0][1], 3)
                moved.append(dict(ref=ref, val=b[2], d=[dx, dy], rot=[a[0][2], b[0][2]], side=[a[0][3], b[0][3]]))
                boxes += [a[1], b[1]]
            if a[2] != b[2] or a[3] != b[3]:
                changed.append(dict(ref=ref, before=[a[2], a[3]], after=[b[2], b[3]])); boxes.append(b[1])
        elif b:
            added.append(dict(ref=ref, val=b[2], fp=b[3], at=b[0])); boxes.append(b[1])
        else:
            removed.append(dict(ref=ref, val=a[2], fp=a[3])); boxes.append(a[1])
    zadd = set(B['zones']) - set(A['zones']); zrem = set(A['zones']) - set(B['zones'])
    zlay = collections.Counter()
    for z in zadd: boxes.append(B['zones'][z]); [zlay.update([l]) for l in z[1]]
    for z in zrem: boxes.append(A['zones'][z]); [zlay.update([l]) for l in z[1]]
    return dict(
        tracks_added=sum(1 for k in add if k[0] != 'via'), tracks_removed=sum(1 for k in rem if k[0] != 'via'),
        vias=dict(vias), len_added_mm=round(lenadd, 1), len_removed_mm=round(lenrem, 1),
        layers=dict(lay.most_common()), new_track_widths_mm=dict(widths.most_common(6)),
        nets=nets.most_common(40), n_nets=len(nets),
        fp_moved_count=len(moved), fp_moved=moved[:80], fp_added=added[:80], fp_removed=removed[:80],
        fp_value_or_footprint_changed=changed[:80],
        zones_added=[dict(net=z[0], layers=list(z[1]), area_mm2=z[2], rule_area=z[3]) for z in sorted(zadd)][:40],
        zones_removed=[dict(net=z[0], layers=list(z[1]), area_mm2=z[2], rule_area=z[3]) for z in sorted(zrem)][:40],
        zone_layers=dict(zlay),
        board_before=dict(edges=A['edges'], copper_layers=A['copper'], thickness=A['thickness'], unrouted=A['unrouted'], footprints=A['nfp'], track_items=A['ntracks']),
        board_after=dict(edges=B['edges'], copper_layers=B['copper'], thickness=B['thickness'], unrouted=B['unrouted'], footprints=B['nfp'], track_items=B['ntracks']),
    ), boxes

def crop_box(boxes, edgesA, edgesB, margin=2.0):
    ex = (min(edgesA[0], edgesB[0]), min(edgesA[1], edgesB[1]), max(edgesA[2], edgesB[2]), max(edgesA[3], edgesB[3]))
    if ex[2] - ex[0] <= 0:  # no outline yet
        ex = (-1e9, -1e9, 1e9, 1e9)
    bs = [b for b in boxes if b[2] - b[0] < 2000 and b[3] - b[1] < 2000]
    if not bs:
        return None
    # robust: drop centres beyond the 1st/99th percentile when there are many items
    if len(bs) > 50:
        cx = sorted((b[0] + b[2]) / 2 for b in bs); cy = sorted((b[1] + b[3]) / 2 for b in bs)
        lo_x, hi_x = cx[len(cx) // 100], cx[-1 - len(cx) // 100]; lo_y, hi_y = cy[len(cy) // 100], cy[-1 - len(cy) // 100]
        bs = [b for b in bs if lo_x - 5 <= (b[0] + b[2]) / 2 <= hi_x + 5 and lo_y - 5 <= (b[1] + b[3]) / 2 <= hi_y + 5] or bs
    x0 = max(min(b[0] for b in bs) - margin, ex[0] - 0.5); y0 = max(min(b[1] for b in bs) - margin, ex[1] - 0.5)
    x1 = min(max(b[2] for b in bs) + margin, ex[2] + 0.5); y1 = min(max(b[3] for b in bs) + margin, ex[3] + 0.5)
    if x1 - x0 < 6: c = (x0 + x1) / 2; x0, x1 = c - 3, c + 3
    if y1 - y0 < 6: c = (y0 + y1) / 2; y0, y1 = c - 3, c + 3
    full = ex[0] > -1e8 and (x1 - x0) * (y1 - y0) > 0.6 * (ex[2] - ex[0]) * (ex[3] - ex[1])
    if full:
        return (ex[0] - 0.5, ex[1] - 0.5, ex[2] + 0.5, ex[3] + 0.5), True
    return (x0, y0, x1, y1), False

# ---------------------------------------------------------------- SVG export
def crop_board(src, dst, box):
    b = pcbnew.LoadBoard(src)
    x0, y0, x1, y1 = [pcbnew.FromMM(v) for v in box]
    def outside(bb):
        return bb.GetRight() < x0 or bb.GetLeft() > x1 or bb.GetBottom() < y0 or bb.GetTop() > y1
    # collect first, remove afterwards: removing tracks invalidates the footprint proxies
    fps = [f for f in b.GetFootprints() if outside(f.GetBoundingBox(False))]
    zs = [z for z in b.Zones() if outside(z.GetBoundingBox())]
    ds = [d for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts or outside(d.GetBoundingBox())]
    ts = [t for t in b.GetTracks() if outside(t.GetBoundingBox())]
    keep = []
    for group in (fps, zs, ds, ts):
        for it in group:
            b.Remove(it); keep.append(it)
    rect = pcbnew.PCB_SHAPE(b); rect.SetShape(pcbnew.SHAPE_T_RECT); rect.SetLayer(pcbnew.Edge_Cuts)
    rect.SetStart(pcbnew.VECTOR2I(x0, y0)); rect.SetEnd(pcbnew.VECTOR2I(x1, y1)); rect.SetWidth(pcbnew.FromMM(0.05))
    b.Add(rect)
    b.Save(dst)

NUM = re.compile(r'-?\d+\.\d{3,}')
def slim_svg(path):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'<title>.*?</title>', '', s, flags=re.S)
    s = NUM.sub(lambda m: ('%.2f' % float(m.group())).rstrip('0').rstrip('.'), s)
    # one CSS class per repeated style string
    styles = collections.Counter(re.findall(r' style="([^"]+)"', s))
    cls = {st: 's%d' % i for i, (st, c) in enumerate(styles.most_common()) if c > 3}
    if cls:
        s = re.sub(r' style="([^"]+)"', lambda m: ' class="%s"' % cls[m.group(1)] if m.group(1) in cls else m.group(0), s)
        css = '<style>' + ''.join('.%s{%s}' % (c, st) for st, c in cls.items()) + '</style>'
        s = re.sub(r'(<svg[^>]*>)', lambda m: m.group(1) + '\n' + css, s, count=1)
    s = re.sub(r'\n\s*\n', '\n', s)
    s = re.sub(r'(\d)\n(?=-?\d)', r'\1 ', s)
    open(path, 'w', encoding='utf-8').write(s)

def export_board_svg(pcb, out, layers, box, tmp):
    cropped = os.path.join(tmp, 'crop.kicad_pcb')
    # fresh process: pcbnew misbehaves when several boards were loaded in one process
    sh(sys.executable, os.path.abspath(__file__), '--crop', pcb, cropped, *[str(v) for v in box])
    sh('kicad-cli', 'pcb', 'export', 'svg', '-l', ','.join(layers + ['Edge.Cuts']), '--mode-single',
       '--page-size-mode', '2', '--exclude-drawing-sheet', '--drill-shape-opt', '1', '-o', out, cropped)
    slim_svg(out)

def sheet_paths(proj_dir, root):
    """map sheet file -> export name (first instance), walking the hierarchy."""
    res = {}
    def walk(fn, prefix):
        p = os.path.join(proj_dir, fn)
        if not os.path.exists(p): return
        txt = open(p, encoding='utf-8').read()
        res.setdefault(fn, prefix)
        for m in re.finditer(r'\(sheet\b.*?\(property "Sheetname" "([^"]*)".*?\(property "Sheetfile" "([^"]*)"', txt, re.S):
            name, f = m.group(1), m.group(2)
            if f not in res:
                walk(f, prefix + '-' + name)
    walk(root, os.path.splitext(root)[0])
    return res

def export_sch_svg(proj_dir, root, sheet_file, out, tmp):
    m = sheet_paths(proj_dir, root)
    if sheet_file not in m: return False
    d = tempfile.mkdtemp(dir=tmp)
    subprocess.run(['kicad-cli', 'sch', 'export', 'svg', '--exclude-drawing-sheet', '-o', d,
                    os.path.join(proj_dir, root)], capture_output=True)
    cand = os.path.join(d, m[sheet_file] + '.svg')
    if not os.path.exists(cand):
        return False
    shutil.move(cand, out); slim_svg(out); shutil.rmtree(d, ignore_errors=True)
    return True

def netlist(proj_dir, root, tmp):
    import xml.etree.ElementTree as ET
    out = os.path.join(tmp, 'n.xml')
    p = subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml', '-o', out,
                        os.path.join(proj_dir, root)], capture_output=True)
    if p.returncode or not os.path.exists(out): return None
    t = ET.parse(out).getroot(); comps = {}; pins = {}
    for c in t.iter('comp'):
        comps[c.get('ref')] = (c.findtext('value'), c.findtext('footprint'))
    for n in t.iter('net'):
        for nd in n.iter('node'):
            pins[(nd.get('ref'), nd.get('pin'))] = n.get('name')
    os.remove(out)
    return comps, pins

def sch_diff(A, B):
    if not A or not B: return None
    ca, pa = A; cb, pb = B
    added = sorted(set(cb) - set(ca)); removed = sorted(set(ca) - set(cb))
    changed = [dict(ref=k, before=ca[k], after=cb[k]) for k in sorted(set(ca) & set(cb)) if ca[k] != cb[k]]
    pinch = [(k[0], k[1], pa.get(k), pb.get(k)) for k in sorted(set(pa) | set(pb)) if pa.get(k) != pb.get(k)
             and k[0] in ca and k[0] in cb]
    byref = collections.Counter(x[0] for x in pinch)
    netsa, netsb = set(pa.values()), set(pb.values())
    return dict(components_added=[(k, cb[k][0], cb[k][1]) for k in added][:80], n_added=len(added),
                components_removed=[(k, ca[k][0], ca[k][1]) for k in removed][:80], n_removed=len(removed),
                value_or_footprint_changed=changed[:80], n_changed=len(changed),
                pin_net_changes=len(pinch), pin_net_changes_by_ref=byref.most_common(20),
                pin_net_examples=pinch[:40],
                nets_added=sorted(netsb - netsa)[:60], nets_removed=sorted(netsa - netsb)[:60])

# ---------------------------------------------------------------- main
LAYER_ORDER = ['F.Cu', 'In1.Cu', 'In2.Cu', 'In3.Cu', 'In4.Cu', 'In5.Cu', 'In6.Cu', 'B.Cu']
PLANES = {'In2.Cu', 'In5.Cu'}

def pick_layers(d):
    cnt = collections.Counter({k: v for k, v in d['layers'].items() if k.endswith('.Cu')})
    for k, v in d['zone_layers'].items():
        if k.endswith('.Cu'): cnt[k] += 5 * v
    for m in d['fp_moved'] + d['fp_added'] + d['fp_removed']:
        s = m.get('side', [None, None])
        for x in (s if isinstance(s, list) else [s]):
            if x: cnt[x] += 1
        if 'at' in m and m['at'][3]: cnt[m['at'][3]] += 1
    tot = sum(cnt.values()) or 1
    lays = [l for l, v in cnt.most_common() if v / tot >= 0.03 and l not in PLANES][:4]
    if not lays: lays = [l for l, v in cnt.most_common(2)] or ['F.Cu', 'B.Cu']
    return sorted(lays, key=lambda l: LAYER_ORDER.index(l) if l in LAYER_ORDER else 99)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('repo'); ap.add_argument('commit'); ap.add_argument('img_dir'); ap.add_argument('facts_dir')
    ap.add_argument('--wt'); ap.add_argument('--theme'); ap.add_argument('--board', default='AFE')
    ap.add_argument('--base', default=os.environ.get('JOURNAL_BASE'), help='compare with this commit instead of the parent (a version made of several commits)')
    a = ap.parse_args()
    repo = os.path.abspath(a.repo)
    full = sh('git', 'rev-parse', a.commit, cwd=repo).strip(); h = full[:7]
    date = sh('git', 'show', '-s', '--format=%ad', '--date=short', full, cwd=repo).strip()
    subj = sh('git', 'show', '-s', '--format=%s', full, cwd=repo).strip()
    body = sh('git', 'show', '-s', '--format=%b', full, cwd=repo).strip()
    parent = sh('git', 'rev-parse', '--verify', '-q', (a.base + '^{commit}') if a.base else full + '^', cwd=repo, check=False).strip()
    if a.base and not parent: sys.exit('no such base commit: ' + a.base)
    span = ['diff', parent, full] if a.base else ['show', '--format=', full]
    m = re.match(r'%s (\d+\.\d+\.\d+)' % a.board, subj)
    theme = a.theme or ('%s-%s' % (a.board.lower(), m.group(1)) if m else '%s-%s' % (a.board.lower(), h))
    bdir = 'hardware/%s' % a.board; pcbrel = '%s/MIRA_%s.kicad_pcb' % (bdir, a.board); root = 'MIRA_%s.kicad_sch' % a.board
    numstat = [l.split('\t') for l in sh('git', *span, '--numstat', cwd=repo).splitlines() if l]
    changed = [(int(x[0]) if x[0] != '-' else 0, int(x[1]) if x[1] != '-' else 0, x[2]) for x in numstat]
    pcb_changed = any(c[2] == pcbrel for c in changed)
    sch_changed = [(c[0] + c[1], os.path.basename(c[2])) for c in changed
                   if c[2].startswith(bdir + '/') and c[2].endswith('.kicad_sch')]
    clog = sh('git', *span, '-U0', '--', bdir + '/CHANGELOG.md', cwd=repo)
    clog = '\n'.join(l[1:] for l in clog.splitlines() if l.startswith('+') and not l.startswith('+++'))

    own_wt = not a.wt
    wt = a.wt or tempfile.mkdtemp(prefix='journal-wt-')
    if own_wt:
        os.rmdir(wt); sh('git', 'worktree', 'add', '--detach', '-q', wt, full, cwd=repo)
    tmp = tempfile.mkdtemp(prefix='journal-tmp-')
    facts = dict(hash=h, full=full, date=date, subject=subj, body=body, theme=theme, files=changed,
                 changelog_added=clog[:20000], images={})
    try:
        states = {}
        for tag, rev in (('before', parent), ('after', full)):
            if not rev: continue
            sh('git', 'checkout', '-q', '--detach', '-f', rev, cwd=wt)
            d = os.path.join(tmp, tag); shutil.copytree(os.path.join(wt, bdir), d) if os.path.isdir(os.path.join(wt, bdir)) else os.makedirs(d)
            states[tag] = d
        pa = os.path.join(states.get('before', ''), os.path.basename(pcbrel))
        pb = os.path.join(states['after'], os.path.basename(pcbrel))
        if pcb_changed and os.path.exists(pb):
            B = board_items(pb)
            A = board_items(pa) if os.path.exists(pa) else dict(items={}, fps={}, zones={}, edges=(0, 0, 0, 0), unrouted=None, copper=None, thickness=None, nfp=0, ntracks=0)
            d, boxes = board_diff(A, B)
            lays = pick_layers(d)
            cb = crop_box(boxes, A['edges'], B['edges'])
            d['svg_layers'] = lays
            if cb:
                box, isfull = cb
                d['crop_mm'] = [round(v, 2) for v in box]; d['crop_full_board'] = isfull
                for tag, p in (('before', pa), ('after', pb)):
                    if os.path.exists(p):
                        name = '%s-%s-%s.svg' % (date, theme, tag)
                        export_board_svg(p, os.path.join(a.img_dir, name), lays, box, tmp)
                        facts['images']['pcb_' + tag] = name
            facts['board'] = d
        big = [f for n, f in sorted(sch_changed, reverse=True) if n > 4]
        if sch_changed:
            na = netlist(states['before'], root, tmp) if 'before' in states else None
            nb = netlist(states['after'], root, tmp)
            facts['schematic'] = sch_diff(na, nb) if na else dict(new=True)
            facts['schematic_files'] = sch_changed
            if big:
                f = big[0]
                for tag in ('before', 'after'):
                    if tag in states and os.path.exists(os.path.join(states[tag], f)):
                        name = '%s-%s-sch-%s.svg' % (date, theme, tag)
                        if export_sch_svg(states[tag], root, f, os.path.join(a.img_dir, name), tmp):
                            facts['images']['sch_' + tag] = name
                facts['sch_image_sheet'] = f
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        if own_wt:
            sh('git', 'worktree', 'remove', '--force', wt, cwd=repo, check=False)
    os.makedirs(a.facts_dir, exist_ok=True)
    json.dump(facts, open(os.path.join(a.facts_dir, h + '.json'), 'w'), ensure_ascii=False, indent=1)
    print(h, theme, sorted(facts['images'].values()))

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--crop':
        crop_board(sys.argv[2], sys.argv[3], [float(v) for v in sys.argv[4:8]])
    else:
        main()
