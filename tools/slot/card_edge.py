#!/usr/bin/python3
"""Край карты MIRA под слот DDR4 DIMM-288: проверка и черчение по стандарту.

  card_edge.py BOARD.kicad_pcb           сверить контур и пальцы J101 со стандартом (код выхода 1, если есть отличия)
  card_edge.py BOARD.kicad_pcb --apply   перечертить нижний край, выемки защёлок и пальцы J101; медь и верх карты не трогает
  card_edge.py --lib MIRA.pretty         то же для посадочного места DIMM288_CardEdge

Геометрия — чертежи Molex SD-151080-0001, лист 3 (модуль для слота), TE 2199154, листы 1-2, и Micron DDR4 UDIMM.
Координаты: x от левого края карты, y вверх от нижнего края средней части (база B). Начало J101 — точка (0, 0).
"""
import sys, math, pcbnew

W = 133.35                         # ширина карты
KEY_X, KEY_W, KEY_D, KEY_C = 72.25, 1.50, 3.85, 0.20   # ключ: центр, ширина (дно - полный радиус), глубина, фаски
MID = (42.45, 96.85)               # средняя часть края, y = 0
END = (32.25, 107.05)              # дальше к углам край поднят
LIFT = 0.50                        # подъём концов края
NOTCH = ((8.00, 11.00), (14.60, 17.60)); ND, NR = 2.10, 0.65   # выемки защёлок: высоты, глубина, радиус внутренних углов
PAD_W, PAD_TOP, PAD_GAP = 0.60, 4.30, 0.30                     # палец: ширина, верх, отступ от края под ним (стандарт 0,20 +-0,15)
TOL = 0.01

def edge_y(x):
    """высота нижнего края карты в точке x"""
    if x <= END[0] or x >= END[1]: return LIFT
    if x < MID[0]: return LIFT * (MID[0] - x) / (MID[0] - END[0])
    if x > MID[1]: return LIFT * (x - MID[1]) / (END[1] - MID[1])
    return 0.0

def finger_x(n):
    n = (n - 1) % 144 + 1
    return 3.35 + 0.85 * (n - 1) + (5.10 if n > 77 else 0)

def finger(n):
    """палец n: x, нижний и верхний край меди; под ним край карты может быть наклонным, отступ берётся по низшей точке"""
    x = finger_x(n); y = max(edge_y(x - PAD_W / 2), edge_y(x + PAD_W / 2))
    return round(x, 3), round(y + PAD_GAP, 2), PAD_TOP

def outline(top):
    """контур: отрезки ('L', a, b) и дуги ('A', a, середина, b), против часовой стрелки от левого нижнего угла"""
    S = []; L = lambda *p: S.extend(('L', a, b) for a, b in zip(p, p[1:]))
    k0, k1, r = KEY_X - KEY_W / 2, KEY_X + KEY_W / 2, KEY_W / 2
    L((0, LIFT), (END[0], LIFT), (MID[0], 0), (k0 - KEY_C, 0), (k0, KEY_C), (k0, KEY_D - r))
    S.append(('A', (k0, KEY_D - r), (KEY_X, KEY_D), (k1, KEY_D - r)))
    L((k1, KEY_D - r), (k1, KEY_C), (k1 + KEY_C, 0), (MID[1], 0), (END[1], LIFT), (W, LIFT))
    q = NR * (1 - math.sqrt(.5))
    for side in (1, 0):
        X = (lambda d: W - d) if side else (lambda d: d); pts = []; last = LIFT if side else None
        seg = []; y = LIFT
        for lo, hi in NOTCH:
            seg += [('L', (X(0), y), (X(0), lo)), ('L', (X(0), lo), (X(ND - NR), lo)),
                    ('A', (X(ND - NR), lo), (X(ND - q), lo + q), (X(ND), lo + NR)), ('L', (X(ND), lo + NR), (X(ND), hi - NR)),
                    ('A', (X(ND), hi - NR), (X(ND - q), hi - q), (X(ND - NR), hi)), ('L', (X(ND - NR), hi), (X(0), hi))]
            y = hi
        seg.append(('L', (X(0), y), (X(0), top)))
        S += seg
    S.append(('L', (0, top), (W, top)))
    return S

def close(a, b): return math.dist(a, b) <= TOL

def j101(b):
    f = b.FindFootprintByReference('J101')
    if not f: sys.exit('на плате нет J101')
    return f

def read(b, o):
    P = lambda v: (pcbnew.ToMM(v.x - o.x), -pcbnew.ToMM(v.y - o.y)); S = []
    for g in b.GetDrawings():
        if g.GetLayer() != pcbnew.Edge_Cuts: continue
        arc = g.GetShape() == pcbnew.SHAPE_T_ARC
        S.append((('A', P(g.GetStart()), P(g.GetArcMid()), P(g.GetEnd())) if arc else ('L', P(g.GetStart()), P(g.GetEnd())), g))
    return S

def same(p, q):
    if p[0] != q[0] or len(p) != len(q): return False
    return all(close(a, b) for a, b in zip(p[1:], q[1:])) or all(close(a, b) for a, b in zip(p[1:], q[:0:-1]))

def check(path):
    b = pcbnew.LoadBoard(path); f = j101(b); o = pcbnew.VECTOR2I(f.GetPosition()); have = read(b, o); bad = []
    top = max(max(p[1] for p in s[1:]) for s, _ in have); want = outline(top); rest = [s for s, _ in have]
    for w in want:
        m = next((s for s in rest if same(s, w)), None)
        if m: rest.remove(m)
        else: bad.append('нет в контуре: %s %s' % (w[0], ' '.join('(%.2f; %.2f)' % p for p in w[1:])))
    bad += ['лишнее в контуре: %s %s' % (s[0], ' '.join('(%.2f; %.2f)' % p for p in s[1:])) for s in rest]
    pads = {p.GetNumber(): p for p in f.Pads()}
    if len(pads) != 288: bad.append('пальцев %d, нужно 288' % len(pads))
    for n in range(1, 289):
        p = pads.get(str(n)); x, y0, y1 = finger(n)
        if not p: continue
        c, s = p.GetPosition(), p.GetSize(); px, py = pcbnew.ToMM(c.x - o.x), -pcbnew.ToMM(c.y - o.y); w, h = pcbnew.ToMM(s.x), pcbnew.ToMM(s.y)
        side = p.IsOnLayer(pcbnew.F_Cu) == (n <= 144)
        if abs(px - x) > TOL or abs(w - PAD_W) > TOL or abs(py - h / 2 - y0) > TOL or abs(py + h / 2 - y1) > TOL or not side:
            bad.append('палец %d: x %.2f, y %.2f...%.2f, ширина %.2f; нужно x %.2f, y %.2f...%.2f, ширина %.2f' % (n, px, py - h / 2, py + h / 2, w, x, y0, y1, PAD_W))
    for t in b.GetTracks():                          # переходное в рабочей части пальца портит контакт
        if t.Type() != pcbnew.PCB_VIA_T: continue
        v = t.GetPosition(); y = -pcbnew.ToMM(v.y - o.y)
        if y < PAD_TOP - .3 and any(p.HitTest(v) for p in f.Pads()) and (t.GetViaType() == pcbnew.VIATYPE_THROUGH or y < 3.0):
            bad.append('переходное в рабочей части пальца: %s, x %.2f, y %.2f' % (t.GetNetname(), pcbnew.ToMM(v.x - o.x), y))
    th = pcbnew.ToMM(b.GetDesignSettings().GetBoardThickness())
    if not 1.30 <= th <= 1.50: bad.append('толщина платы %.2f мм, нужно 1,40 +-0,10' % th)
    print('%s: высота карты %.2f мм, толщина %.2f мм' % (path.split('/')[-1], top, th))
    print('\n'.join('  ' + x for x in bad) if bad else '  край карты совпадает со стандартом DDR4: контур %d элементов, пальцев 288' % len(want))
    return 1 if bad else 0

def set_pads(f, o):
    for p in f.Pads():
        x, y0, y1 = finger(int(p.GetNumber()))
        p.SetSize(pcbnew.VECTOR2I_MM(PAD_W, round(y1 - y0, 3))); p.SetPosition(pcbnew.VECTOR2I(o.x + pcbnew.FromMM(x), o.y - pcbnew.FromMM(round((y0 + y1) / 2, 4))))

def set_fab(f, o):
    """линия края и подпись KEY на F.Fab"""
    P = lambda p: pcbnew.VECTOR2I(o.x + pcbnew.FromMM(p[0]), o.y - pcbnew.FromMM(p[1]))
    for g in list(f.GraphicalItems()):
        if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == 'PCB_SHAPE': f.Remove(g)
        elif g.GetLayer() == pcbnew.F_Fab and g.GetClass() == 'PCB_TEXT' and g.GetText() == 'KEY': g.SetPosition(P((KEY_X, 5.0)))
    for s in outline(10):
        if max(p[1] for p in s[1:]) > KEY_D + .01: continue
        g = pcbnew.PCB_SHAPE(f, pcbnew.SHAPE_T_ARC if s[0] == 'A' else pcbnew.SHAPE_T_SEGMENT); g.SetLayer(pcbnew.F_Fab); g.SetWidth(pcbnew.FromMM(.1))
        if s[0] == 'A': g.SetArcGeometry(P(s[1]), P(s[2]), P(s[3]))
        else: g.SetStart(P(s[1])); g.SetEnd(P(s[2]))
        f.Add(g)
    f.SetLibDescription(DESCR)

DESCR = ('Card edge for a DDR4 DIMM-288 slot (Molex SD-151080-0001 sheet 3, TE 2199154, Micron UDIMM): pitch 0.85, key centre 72.25 mm from the left '
         'edge, 1.50 x 3.85 mm; both ends of the edge raised 0.50 mm. Board 1.40 +-0.10 mm, hard gold, no bevel. The outline is drawn on Edge.Cuts by tools/slot/card_edge.py')

def draw(b, o, top):
    P = lambda p: pcbnew.VECTOR2I(o.x + pcbnew.FromMM(p[0]), o.y - pcbnew.FromMM(p[1]))
    old = [g for g in b.GetDrawings() if g.GetLayer() == pcbnew.Edge_Cuts]; w = old[0].GetWidth() if old else pcbnew.FromMM(.1)
    for g in old: b.Remove(g)
    for s in outline(top):
        g = pcbnew.PCB_SHAPE(b, pcbnew.SHAPE_T_ARC if s[0] == 'A' else pcbnew.SHAPE_T_SEGMENT); g.SetLayer(pcbnew.Edge_Cuts); g.SetWidth(w)
        if s[0] == 'A': g.SetArcGeometry(P(s[1]), P(s[2]), P(s[3]))
        else: g.SetStart(P(s[1])); g.SetEnd(P(s[2]))
        b.Add(g)

def apply(path):
    b = pcbnew.LoadBoard(path); f = j101(b); o = pcbnew.VECTOR2I(f.GetPosition()); top = max(max(p[1] for p in s[1:]) for s, _ in read(b, o))
    set_pads(f, o); set_fab(f, o); draw(b, o, round(top, 3)); pcbnew.SaveBoard(path, b); print('край перечерчен, высота карты %.2f мм; перезалей зоны и прогони DRC' % top)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == '--lib':
        f = pcbnew.FootprintLoad(a[1], 'DIMM288_CardEdge'); o = pcbnew.VECTOR2I(f.GetPosition()); set_pads(f, o); set_fab(f, o); pcbnew.FootprintSave(a[1], f); print('DIMM288_CardEdge обновлён')
    elif len(a) == 2 and a[1] == '--apply': apply(a[0])
    elif len(a) == 1: sys.exit(check(a[0]))
    else: sys.exit(__doc__)
