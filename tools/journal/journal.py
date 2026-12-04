#!/usr/bin/env python3
"""MIRA board change journal: one entry per file, the readable journal is built from the entries.

Entries:   docs/journal/<board>/<date>-<version or commit>.md   front matter (YAML) + text in Russian
Facts:     docs/journal/<board>/<same name>.json                 written by pcb_journal.py (what changed)
Pictures:  docs/img/<date>-<board>-<version>-before/after.svg    (and -sch-before/after.svg)
Built:     docs/pcb-changelog.md                                 header + all entries in order (do not edit by hand)

usage:
  journal.py new <board> [<commit>]     facts, pictures and an entry skeleton for a commit (default HEAD)
  journal.py draft <board> <title>      a decision card written while options are discussed (no commit yet)
  journal.py attach <draft.md> [<commit>]   turn a draft into the entry of a commit (keeps options and quotes)
  journal.py build                      rebuild docs/pcb-changelog.md from the entries
  journal.py check                      validate front matter and that the built journal is up to date
  journal.py stats                      counts by board, kind, reason, decider, open risks (JSON)
  journal.py risk <entry.md> <n> <ok|problem|open> [note]   record what the prototype showed for risk n
Run from the repository root.
"""
import sys, os, re, json, subprocess, datetime, glob
import yaml

ROOT = os.getcwd()
JDIR = os.path.join(ROOT, 'docs', 'journal')
OUT = os.path.join(ROOT, 'docs', 'pcb-changelog.md')
HEADER = os.path.join(JDIR, '_header.md')
HERE = os.path.dirname(os.path.abspath(__file__))

KINDS = {'placement', 'routing', 'schematic', 'stackup', 'part-swap', 'rules', 'outline', 'library', 'project'}
REASONS = {'drc', 'length', 'noise', 'heat', 'space', 'current', 'order', 'symmetry', 'spec', 'fab', 'cost', 'sim', 'review', 'start'}
DECIDERS = {'PM', 'Claude', 'together'}
SOURCES = {'live', 'reconstructed'}
RISK = {'open', 'ok', 'problem'}
REQUIRED = ['board', 'date', 'commit', 'kind', 'source']
SECTIONS = ['Коммит', 'Что изменено', 'Было / стало', 'Причина изменения', 'Рассмотренные варианты', 'Ход решения',
            'Выбранное решение и обоснование', 'Риски и что проверить на прототипе']


def sh(*a, check=True):
    return subprocess.run(a, cwd=ROOT, capture_output=True, text=True, check=check).stdout


def split(path):
    t = open(path, encoding='utf-8').read()
    m = re.match(r'---\n(.*?)\n---\n', t, re.S)
    if not m:
        raise SystemExit('%s: no front matter' % path)
    return yaml.safe_load(m.group(1)) or {}, t[m.end():]


def write(path, meta, body):
    fm = yaml.safe_dump(meta, allow_unicode=True, sort_keys=False, width=1000).strip()
    open(path, 'w', encoding='utf-8').write('---\n%s\n---\n%s' % (fm, body))


def entries(drafts=False):
    out = []
    for p in sorted(glob.glob(os.path.join(JDIR, '*', '*.md'))):
        meta, body = split(p)
        if meta.get('status') == 'draft' and not drafts:
            continue
        out.append((p, meta, body))
    # chronological; inside a day by the order key (or version, then file name)
    def key(e):
        m = e[1]
        v = [int(x) for x in re.findall(r'\d+', str(m.get('version') or ''))]
        return (str(m.get('date')), m.get('order', 0), v, os.path.basename(e[0]))
    return sorted(out, key=key)


def for_journal(body):
    """Entry text as it appears in docs/pcb-changelog.md (pictures are relative to docs/)."""
    return body.replace('](../../img/', '](img/')


def build():
    head = open(HEADER, encoding='utf-8').read()
    parts = [for_journal(b) for _, m, b in entries()]
    text = head + ''.join(parts)
    return text


def cmd_build():
    open(OUT, 'w', encoding='utf-8').write(build())
    print('built', os.path.relpath(OUT, ROOT), len(entries()), 'entries')


def problems():
    err = []
    seen = set()
    for p, m, b in entries(drafts=True):
        rel = os.path.relpath(p, ROOT)
        draft = m.get('status') == 'draft'
        for k in REQUIRED:
            if k in ('commit',) and draft:
                continue
            if m.get(k) in (None, '', []):
                err.append('%s: “%s” is missing' % (rel, k))
        if not draft and m.get('commit') in seen:
            err.append('%s: commit %s already has an entry' % (rel, m.get('commit')))
        seen.add(m.get('commit'))
        for k, allowed in (('kind', KINDS), ('reason', REASONS)):
            bad = [x for x in (m.get(k) or []) if x not in allowed]
            if bad:
                err.append('%s: unknown %s %s (allowed: %s)' % (rel, k, bad, ', '.join(sorted(allowed))))
        if m.get('source') not in SOURCES:
            err.append('%s: source must be live or reconstructed' % rel)
        strict = not m.get('legacy') and not draft
        if strict and not m.get('decisions') and not m.get('revert'):
            err.append('%s: no decisions (question → options → chosen)' % rel)
        for d in m.get('decisions') or []:
            q = d.get('question') or '?'
            opts = d.get('options') or []
            if d.get('decided_by') not in (None, '') and d['decided_by'] not in DECIDERS:
                err.append('%s: “%s”: decided_by must be one of %s' % (rel, q, ', '.join(sorted(DECIDERS))))
            if strict and not any(o.get('chosen') is True for o in opts):
                err.append('%s: “%s”: no option has chosen: true' % (rel, q))
            for o in opts:
                if strict and o.get('chosen') is False and not o.get('why_not'):
                    err.append('%s: “%s”: rejected option “%s” has no why_not' % (rel, q, o.get('name')))
        for r in m.get('risks') or []:
            if r.get('status', 'open') not in RISK:
                err.append('%s: risk status must be open, ok or problem' % rel)
        if strict and 'TODO' in b + json.dumps(m, ensure_ascii=False):
            err.append('%s: still has TODO' % rel)
        if strict:
            for s in SECTIONS:
                if '**' + s not in b:
                    err.append('%s: section “%s” is missing' % (rel, s))
        for img in re.findall(r'\]\(\.\./\.\./img/([^)]+)\)', b):
            if not os.path.exists(os.path.join(ROOT, 'docs', 'img', img)):
                err.append('%s: picture docs/img/%s not found' % (rel, img))
    if os.path.exists(OUT) and open(OUT, encoding='utf-8').read() != build():
        err.append('docs/pcb-changelog.md is not up to date: run tools/journal/journal.py build')
    return err


def cmd_check():
    err = problems()
    for e in err:
        print(e)
    print('ok' if not err else '%d problem(s)' % len(err))
    return 1 if err else 0


def cmd_stats():
    from collections import Counter
    es = entries()
    s = {'entries': len(es), 'by_board': Counter(), 'by_kind': Counter(), 'by_reason': Counter(), 'by_decider': Counter(),
         'by_source': Counter(), 'risks': Counter(), 'decisions': 0, 'options': 0, 'rejected': 0}
    for _, m, _ in es:
        s['by_board'][m.get('board')] += 1
        s['by_source'][m.get('source')] += 1
        for k in m.get('kind') or []:
            s['by_kind'][k] += 1
        for k in m.get('reason') or []:
            s['by_reason'][k] += 1
        for d in m.get('decisions') or []:
            s['decisions'] += 1
            s['by_decider'][d.get('decided_by') or 'unknown'] += 1
            for o in d.get('options') or []:
                s['options'] += 1
                s['rejected'] += o.get('chosen') is False
        for r in m.get('risks') or []:
            s['risks'][r.get('status', 'open')] += 1
    print(json.dumps({k: (dict(v) if isinstance(v, Counter) else v) for k, v in s.items()}, ensure_ascii=False, indent=1))


def version_at(board, commit):
    try:
        pro = sh('git', 'show', '%s:hardware/%s/MIRA_%s.kicad_pro' % (commit, board, board))
        return json.loads(pro).get('text_variables', {}).get('VERSION')
    except Exception:
        return None


def entry_name(date, board, version, commit):
    return '%s-%s' % (date, version or commit[:7])


def skeleton(meta, facts, pics, subject):
    b = ['## %s · %s %s · `%s`\n\n' % (meta['date'], meta['board'], meta.get('version') or '', meta['commit']),
         '**Коммит:** `%s` — %s\n\n' % (meta['commit'], subject),
         '**Что изменено:** TODO — смысл изменения.\n']
    if facts:
        b.append('- **Факты (из %s):** %s\n' % (os.path.basename(meta['facts']), facts))
    b.append('\n**Было / стало:**\n\n')
    if pics:
        b.append('| До | После |\n|---|---|\n')
        for before, after in pics:
            b.append('| %s | %s |\n' % ('![до](../../img/%s)' % before if before else '—', '![после](../../img/%s)' % after if after else '—'))
        b.append('\n')
    else:
        b.append('Картинок нет: медь и листы схемы не менялись.\n\n')
    b += ['**Причина изменения:** TODO\n\n', '**Рассмотренные варианты:**\n1. TODO\n\n', '**Ход решения:**\n1. TODO\n\n',
          '**Выбранное решение и обоснование:**\n- TODO\n\n', '**Риски и что проверить на прототипе:**\n- TODO\n\n']
    return ''.join(b)


def run_facts(board, commit, date, theme, outdir):
    tmp = os.path.join(outdir, '.facts')
    os.makedirs(tmp, exist_ok=True)
    subprocess.run([sys.executable, os.path.join(HERE, 'pcb_journal.py'), ROOT, commit, os.path.join(ROOT, 'docs', 'img'), tmp,
                    '--theme', theme, '--board', board], check=True)
    h = sh('git', 'rev-parse', commit).strip()
    src = [p for p in glob.glob(os.path.join(tmp, '*.json')) if os.path.basename(p)[:-5] in (h, h[:7])]
    facts = json.load(open(src[0])) if src else {}
    for p in glob.glob(os.path.join(tmp, '*')):
        os.remove(p)
    os.rmdir(tmp)
    return facts


def summarize(f):
    """One line of facts for the entry text, in Russian; the full list stays in the JSON."""
    out = []
    b = f.get('board') or {}
    if b:
        ta, tr = b.get('tracks_added', 0), b.get('tracks_removed', 0)
        if ta or tr:
            out.append('дорожки +%d / −%d (+%s / −%s мм)' % (ta, tr, b.get('len_added_mm', 0), b.get('len_removed_mm', 0)))
        if b.get('vias'):
            out.append('переходные ' + ', '.join('%s %s' % (k, v) for k, v in b['vias'].items()))
        if b.get('layers'):
            out.append('слои ' + ', '.join(list(b['layers'])[:6]))
        if b.get('fp_moved_count'):
            out.append('сдвинуто деталей %d' % b['fp_moved_count'])
        if b.get('fp_added') or b.get('fp_removed'):
            out.append('деталей +%d / −%d' % (len(b.get('fp_added') or []), len(b.get('fp_removed') or [])))
        ub, ua = (b.get('board_before') or {}).get('unrouted'), (b.get('board_after') or {}).get('unrouted')
        if ub is not None or ua is not None:
            out.append('неразведённых связей %s → %s' % (ub, ua))
    s = f.get('schematic') or {}
    if s:
        out.append('схема: деталей +%s, изменено %s' % (s.get('n_added', 0), s.get('n_changed', 0)))
    return '; '.join(out)


def guess_kind(f):
    k = []
    b = f.get('board') or {}
    if b.get('fp_moved_count') or b.get('fp_added') or b.get('fp_removed'):
        k.append('placement')
    if b.get('tracks_added') or b.get('tracks_removed') or b.get('vias'):
        k.append('routing')
    if f.get('schematic'):
        k.append('schematic')
    return k or ['project']


def cmd_new(board, commit='HEAD', draft=None):
    board = board.upper() if board.lower() == 'afe' else board
    h = sh('git', 'rev-parse', '--short', commit).strip()
    date = sh('git', 'show', '-s', '--format=%cs', commit).strip()
    subject = sh('git', 'show', '-s', '--format=%s', commit).strip()
    ver = version_at(board, commit)
    outdir = os.path.join(JDIR, board.lower())
    os.makedirs(outdir, exist_ok=True)
    name = entry_name(date, board, ver, h)
    path = os.path.join(outdir, name + '.md')
    if os.path.exists(path):
        raise SystemExit('%s already exists' % os.path.relpath(path, ROOT))
    theme = '%s-%s' % (board.lower(), ver or h)
    facts = run_facts(board, h, date, theme, outdir)
    json.dump(facts, open(os.path.join(outdir, name + '.json'), 'w'), ensure_ascii=False, indent=1)
    im = facts.get('images') or {}
    pics = [(im.get(k + '_before'), im.get(k + '_after')) for k in ('pcb', 'sch') if im.get(k + '_before') or im.get(k + '_after')]
    meta = {'board': board, 'version': ver, 'date': date, 'commit': h, 'kind': guess_kind(facts), 'reason': [], 'area': '',
            'source': 'live', 'facts': name + '.json', 'decisions': [], 'risks': [], 'links': {}}
    body = skeleton(meta, summarize(facts), pics, subject)
    if draft:
        dm, db = split(draft)
        for k in ('kind', 'reason', 'area', 'decisions', 'risks', 'links', 'quotes'):
            if dm.get(k):
                meta[k] = dm[k]
        notes = db.strip()
        if notes:
            body = body.replace('**Ход решения:**\n1. TODO\n', '**Ход решения:**\n' + notes + '\n')
        os.remove(draft)
    write(path, meta, body)
    print(os.path.relpath(path, ROOT))


def cmd_draft(board, title):
    board = board.upper() if board.lower() == 'afe' else board
    outdir = os.path.join(JDIR, board.lower())
    os.makedirs(outdir, exist_ok=True)
    today = datetime.date.today().isoformat()
    slug = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:40] or 'decision'
    path = os.path.join(outdir, '%s-draft-%s.md' % (today, slug))
    n = 2
    while os.path.exists(path):
        path = os.path.join(outdir, '%s-draft-%s-%d.md' % (today, slug, n))
        n += 1
    meta = {'board': board, 'date': today, 'status': 'draft', 'title': title, 'kind': [], 'reason': [], 'area': '',
            'source': 'live',
            'decisions': [{'question': title, 'decided_by': '', 'options': [
                {'name': 'TODO', 'chosen': None, 'pros': '', 'cons': '', 'why_not': ''}]}],
            'quotes': [], 'risks': [], 'links': {}}
    write(path, meta, '1. TODO — как шло обсуждение (по ходу, своими словами; цитаты решений — в quotes).\n')
    print(os.path.relpath(path, ROOT))


def cmd_risk(path, n, status, note=''):
    if status not in RISK:
        raise SystemExit('status must be open, ok or problem')
    meta, body = split(path)
    r = (meta.get('risks') or [])[int(n) - 1]
    r['status'] = status
    if note:
        r['result'] = note
    r['checked'] = datetime.date.today().isoformat()
    write(path, meta, body)
    print('risk', n, '→', status)


def main():
    a = sys.argv[1:]
    if not a or a[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    c = a[0]
    if c == 'build':
        cmd_build()
    elif c == 'check':
        return cmd_check()
    elif c == 'stats':
        cmd_stats()
    elif c == 'new':
        cmd_new(a[1], a[2] if len(a) > 2 else 'HEAD')
    elif c == 'attach':
        meta, _ = split(a[1])
        cmd_new(meta['board'], a[2] if len(a) > 2 else 'HEAD', draft=a[1])
    elif c == 'draft':
        cmd_draft(a[1], ' '.join(a[2:]))
    elif c == 'risk':
        cmd_risk(a[1], a[2], a[3], ' '.join(a[4:]))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
