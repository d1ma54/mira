"""Рисунки деталей для атласа на двух пользовательских слоях платы: прямоугольник вокруг детали вместе с площадками, контур каждой площадки, имя.
Сборочный слой (F.Fab, B.Fab), шелкография, медь, посадочные места и библиотека не меняются, в файлы для производства эти слои не идут.
Рисунок каждой детали — группа на самой плате с именем «atlas U201»: внутри посадочного места KiCad считал бы его отличием от библиотеки.
Запуск: python3 parts.py плата.kicad_pcb [куда.kicad_pcb]. Старые рисунки снимаются и ставятся заново. Рисунок не двигается вместе с деталью:
после перестановки деталей или замены корпуса запустить ещё раз. Проверка: python3 parts.py --check плата.kicad_pcb. До этого панель берёт контур такой детали со сборочного слоя.
"""
import sys

import pcbnew

MM = pcbnew.FromMM; V = pcbnew.VECTOR2I
TOP, BOTTOM = pcbnew.User_5, pcbnew.User_6
NAMES = {TOP: "Atlas.Top", BOTTOM: "Atlas.Bottom"}
CASE, PAD = MM(.1), MM(.05); GROUP = "atlas "                                                    # толщина линий корпуса и площадки
GAP = MM(.1)                                                                   # от площадок до рамки


def put(d, item):
    d.GetBoard().Add(item); d.AddItem(item)


def shape(g, kind, layer, w):
    s = pcbnew.PCB_SHAPE(g.GetBoard(), kind); s.SetLayer(layer); s.SetWidth(w); s.SetFilled(False); return s


def poly(d, pts, layer, w):
    s = shape(d, pcbnew.SHAPE_T_POLY, layer, w); v = pcbnew.VECTOR_VECTOR2I()
    for p in pts:
        v.append(V(int(p[0]), int(p[1])))
    s.SetPolyPoints(v); put(d, s)


def ring(d, at, r, layer):
    s = shape(d, pcbnew.SHAPE_T_CIRCLE, layer, PAD); s.SetCenter(at); s.SetEnd(V(at.x + int(r), at.y)); put(d, s)


def draw(board, f):
    d = pcbnew.PCB_GROUP(board); d.SetName(GROUP + f.GetReference()); board.Add(d)
    name = str(f.GetFPID().GetLibItemName()); own, far = (BOTTOM, TOP) if f.IsFlipped() else (TOP, BOTTOM)
    fab = pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab; cu = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu; other = pcbnew.F_Cu if f.IsFlipped() else pcbnew.B_Cu
    pts = []
    for g in f.GraphicalItems():                                               # корпус со сборочного слоя: линии 0,1 мм
        if g.GetLayer() == fab and isinstance(g, pcbnew.PCB_SHAPE) and g.GetWidth() >= CASE:
            b = g.GetBoundingBox(); h = CASE // 2; pts += [(b.GetLeft() + h, b.GetTop() + h), (b.GetRight() - h, b.GetBottom() - h)]
    pads = [p for p in f.Pads() if p.IsOnCopperLayer()]; smd = [p for p in pads if p.GetAttribute() != pcbnew.PAD_ATTRIB_PTH and p.IsOnLayer(cu)]
    for p in pads:
        hole = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
        if hole and any(q.GetNumber() == p.GetNumber() and q.GetBoundingBox().Contains(p.GetPosition()) for q in smd):
            continue                                                           # тепловые отверстия внутри большой площадки
        l, to = (cu, own) if p.IsOnLayer(cu) else (other, far)
        if l == other and not name.startswith("DIMM"):
            continue                                                           # медь с обратной стороны под тепловой площадкой; у края карты контакты настоящие с обеих сторон
        if p.GetShape(l) == pcbnew.PAD_SHAPE_CIRCLE:
            ring(d, p.GetPosition(), p.GetSize(l).x / 2, to)
        else:
            q = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(q, l, 0, MM(.005), pcbnew.ERROR_INSIDE); o = q.Outline(0)
            poly(d, [(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())], to, PAD)
        if hole:
            ring(d, p.GetPosition(), p.GetDrillSize().x / 2, to)
    if name.startswith("DIMM"):
        return None
    P = [p.GetBoundingBox() for p in pads if p.IsOnLayer(cu)]
    for b in P:
        pts += [(b.GetLeft() - GAP, b.GetTop() - GAP), (b.GetRight() + GAP, b.GetBottom() + GAP)]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts); C = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    if len({p.GetNumber() for p in pads}) > 2:                                 # срезанный угол у первого вывода
        one = next((p.GetPosition() for p in pads if p.GetNumber() in ("1", "A1")), None); cut = min(MM(.8), .2 * min(x1 - x0, y1 - y0))
        if one:
            k = min(range(4), key=lambda k: abs(C[k][0] - one.x) + abs(C[k][1] - one.y)); q, a, b = C[k], C[k - 1], C[(k + 1) % 4]
            cut = min(cut, *(min(abs(q[0] - p.GetLeft()), abs(q[0] - p.GetRight())) + min(abs(q[1] - p.GetTop()), abs(q[1] - p.GetBottom())) - MM(.08) for p in P)); to = lambda e: tuple(u + (cut if v > u else -cut if v < u else 0) for u, v in zip(q, e)); C[k:k + 1] = [to(a), to(b)]
    poly(d, C, own, CASE)
    return d, f.GetReference(), own, (x0, y0, x1, y1), P


def name(board, d, ref, own, case, pads, busy, holes=()):
    """имя там, где оно не пересекает ни площадок, ни рамки: внутри на свободном месте, если встаёт крупно; иначе снаружи вплотную к рамке; иначе мелко внутри"""
    t = pcbnew.PCB_TEXT(board); t.SetText(ref); t.SetLayer(own); t.SetMirrored(own == BOTTOM); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER); t.SetKeepUpright(False)
    x0, y0, x1, y1 = case; mx, my = (x0 + x1) / 2, (y0 + y1) / 2; e = CASE / 2; t.SetPosition(V(int(mx), int(my)))
    def box(size, up):                                                         # размер имени
        t.SetTextAngle(pcbnew.EDA_ANGLE(90 if up else 0, pcbnew.DEGREES_T)); t.SetTextSize(V(int(size), int(size))); t.SetTextThickness(max(int(size * .15), MM(.015))); b = t.GetBoundingBox(); return b.GetWidth(), b.GetHeight()
    hit = lambda r, s: r[0] < s[2] and r[2] > s[0] and r[1] < s[3] and r[3] > s[1]
    inside = [(p.GetLeft(), p.GetTop(), p.GetRight(), p.GetBottom()) for p in pads]; near = [r for r in busy[own] if hit(r, (x0 - MM(3), y0 - MM(3), x1 + MM(3), y1 + MM(3))) and r != case]
    def within(size):
        for up in ((True, False) if y1 - y0 > 1.3 * (x1 - x0) else (False, True)):
            w, h = box(size, up); L = (x1 - x0 - w) / 2 - e, (y1 - y0 - h) / 2 - e
            if min(L) < 0:
                continue
            for k in range(int(max(L) / MM(.05)) + 1):
                for s in (1, -1):
                    for dx, dy in ((0, s * k), (s * k, 0)):
                        x, y = mx + dx * MM(.05), my + dy * MM(.05)
                        if abs(x - mx) <= L[0] and abs(y - my) <= L[1] and not any(hit((x - w / 2, y - h / 2, x + w / 2, y + h / 2), p) for p in inside):
                            return x, y
    def outside(size, away=()):                                                # away: зажжённое переходное поверх имени его закрывает
        for k in range(int(max(x1 - x0, y1 - y0) / 2 / MM(.1)) + 1 if away else 1):    # если у середины стороны занято, вдоль стороны
            for up in (False, True):
                w, h = box(size, up); g = MM(.04) + e
                for s in ((1, -1) if k else (1,)):
                    for x, y in ((mx + s * k * MM(.1), y0 - g - h / 2), (mx + s * k * MM(.1), y1 + g + h / 2), (x0 - g - w / 2, my + s * k * MM(.1)), (x1 + g + w / 2, my + s * k * MM(.1))):
                        r = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                        if x0 <= x <= x1 or y0 <= y <= y1:
                            if not any(hit(r, q) for q in (*near, *away)):
                                return x, y
    here = [q for q in holes if ref[0] == "U" and hit(q, (x0 - MM(3), y0 - MM(3), x1 + MM(3), y1 + MM(3)))]; clear = lambda size: outside(size, here) if here else None    # у микросхем; имена мелких деталей стоят как стояли
    top = min(.5 * min(x1 - x0, y1 - y0), MM(1.5)); S = [top * .9 ** k for k in range(40)]
    for find, sizes in ((within, [s for s in S if s > MM(.3)]), (clear, (MM(.4), MM(.35), MM(.3))), (outside, (MM(.4), MM(.35), MM(.3))), (within, [s for s in S if MM(.04) < s <= MM(.3)])):
        for size in sizes:
            at = find(size)
            if at:
                w, h = t.GetBoundingBox().GetWidth(), t.GetBoundingBox().GetHeight(); t.SetPosition(V(int(at[0]), int(at[1])))
                b = t.GetBoundingBox(); busy[own].append((b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom())); put(d, t); return find in (outside, clear), size / 1e6
    return None


def main(src, out):
    b = pcbnew.LoadBoard(src); on = b.GetEnabledLayers()
    for l, n in NAMES.items():
        on.AddLayer(l)
    b.SetEnabledLayers(on)
    for l, n in NAMES.items():
        b.SetLayerName(l, n)
    old = [g for g in b.Groups() if g.GetName().startswith(GROUP)]; mine = [g for g in b.GetDrawings() if g.GetLayer() in NAMES]
    for g in old:
        g.RemoveAll()
    for g in [*mine, *old]:
        b.Delete(g)
    F = sorted(b.GetFootprints(), key=lambda f: f.GetReference())
    D = [q for q in (draw(b, f) for f in F) if q]; busy = {l: [q[3] for q in D if q[2] == l] for l in NAMES}; lost = []; N = []
    holes = [(c.x - q, c.y - q, c.x + q, c.y + q) for v in b.GetTracks() if v.GetClass() == "PCB_VIA" for c, q in [(v.GetPosition(), v.GetWidth(pcbnew.F_Cu) / 2)]]
    for d, ref, own, case, pads in sorted(D, key=lambda q: -len(q[4])):
        r = name(b, d, ref, own, case, pads, busy, holes); N.append(r); lost += [ref] if r is None else []
    print("имён снаружи", sum(bool(r and r[0]) for r in N), "мелких внутри", sum(bool(r and not r[0] and r[1] < .3) for r in N), "без имени", lost)
    b.Save(out); print("деталей", len(F), "рисунков", sum(g.GetLayer() in NAMES for g in b.GetDrawings()))


def stale(src):
    """детали, у которых рисунка нет или он от прежнего места или корпуса: у такой на плате горят одни площадки"""
    import contextlib, io, os, tempfile
    def sig(path):
        R = {}
        for g in pcbnew.LoadBoard(path).Groups():
            if g.GetName().startswith(GROUP):
                R[g.GetName()[len(GROUP):]] = sorted((i.GetClass(), i.GetLayer(), *(round(v / 2e4) for b in [i.GetBoundingBox()] for v in (b.GetCenter().x, b.GetCenter().y, b.GetWidth(), b.GetHeight()))) for i in g.GetItems())
        return R
    with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
        main(src, os.path.join(d, "a.kicad_pcb")); new = sig(os.path.join(d, "a.kicad_pcb"))
    old = sig(src); return sorted(r for r in {*new, *old} if old.get(r) != new.get(r))


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        bad = stale(sys.argv[2]); print("рисунки деталей: нет или устарели " + " ".join(bad) if bad else "рисунки деталей: все на месте"); sys.exit(bool(bad))
    main(sys.argv[1], sys.argv[-1])
