"""Рисунки деталей для атласа на двух пользовательских слоях платы: корпус в настоящем размере, контур каждой площадки, имя.
Сборочный слой (F.Fab, B.Fab), шелкография, медь, посадочные места и библиотека не меняются, в файлы для производства эти слои не идут.
Рисунок каждой детали — группа на самой плате с именем «atlas U201»: внутри посадочного места KiCad считал бы его отличием от библиотеки.
Запуск: python3 parts.py плата.kicad_pcb [куда.kicad_pcb]. Старые рисунки снимаются и ставятся заново. Рисунок не двигается вместе с деталью:
после перестановки деталей или замены корпуса запустить ещё раз. До этого панель берёт контур такой детали со сборочного слоя.
"""
import sys

import pcbnew

MM = pcbnew.FromMM; V = pcbnew.VECTOR2I
TOP, BOTTOM = pcbnew.User_5, pcbnew.User_6
NAMES = {TOP: "Atlas.Top", BOTTOM: "Atlas.Bottom"}
CASE, PAD = MM(.1), MM(.05); GROUP = "atlas "                                                    # толщина линий корпуса и площадки
# корпуса, которые на сборочном слое нарисованы не в настоящем размере, мм (вдоль x, вдоль y)
SIZE = {"R_0402_1005Metric": (1.0, .5), "C_0402_1005Metric": (1.0, .5), "R_0603_1608Metric": (1.6, .8), "C_0603_1608Metric": (1.6, .8), "R_Array_Convex_4x0201": (.6, 1.4)}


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


def same(d, g, layer):
    k = g.GetShape(); s = shape(d, k, layer, CASE)
    if k == pcbnew.SHAPE_T_POLY:
        o = g.GetPolyShape().Outline(0); poly(d, [(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())], layer, CASE); return
    if k == pcbnew.SHAPE_T_ARC:
        s.SetArcGeometry(g.GetStart(), g.GetArcMid(), g.GetEnd())
    elif k == pcbnew.SHAPE_T_CIRCLE:
        s.SetCenter(g.GetCenter()); s.SetEnd(g.GetEnd())
    elif k in (pcbnew.SHAPE_T_SEGMENT, pcbnew.SHAPE_T_RECT):
        s.SetStart(g.GetStart()); s.SetEnd(g.GetEnd())
    else:
        raise SystemExit(f"{d.GetName()}: такую линию корпуса не умею: {g.SHAPE_T_asString()}")
    put(d, s)


def draw(board, f):
    d = pcbnew.PCB_GROUP(board); d.SetName(GROUP + f.GetReference()); board.Add(d)
    name = str(f.GetFPID().GetLibItemName()); own, far = (BOTTOM, TOP) if f.IsFlipped() else (TOP, BOTTOM)
    fab = pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab; cu = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu; other = pcbnew.F_Cu if f.IsFlipped() else pcbnew.B_Cu
    a = f.GetOrientation(); c = f.GetPosition(); pts = []
    def at(x, y):
        return c.x + x * a.Cos() + y * a.Sin(), c.y - x * a.Sin() + y * a.Cos()
    if name in SIZE:
        x, y = (MM(v / 2) for v in SIZE[name]); pts = [at(-x, -y), at(x, -y), at(x, y), at(-x, y)]; poly(d, pts, own, CASE)
    else:                                                                      # корпус со сборочного слоя: линии 0,1 мм; ножки там нарисованы линиями 0,05 мм
        for g in [g for g in f.GraphicalItems() if g.GetLayer() == fab and isinstance(g, pcbnew.PCB_SHAPE) and g.GetWidth() >= CASE]:
            same(d, g, own); b = g.GetBoundingBox(); h = CASE // 2
            pts += [(b.GetLeft() + h, b.GetTop() + h), (b.GetRight() - h, b.GetBottom() - h)]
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
    if name.startswith("DIMM") or not pts:
        return
    if len({p.GetNumber() for p in pads}) == 2:                                # имя двухвыводной детали идёт по всей её длине, один корпус для него короток
        for p in pads:
            b = p.GetBoundingBox(); pts += [(b.GetLeft(), b.GetTop()), (b.GetRight(), b.GetBottom())]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts); y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts); w, h = x1 - x0, y1 - y0; up = h > 1.3 * w
    t = pcbnew.PCB_TEXT(board); t.SetText(f.GetReference()); t.SetLayer(own); t.SetMirrored(f.IsFlipped()); t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetKeepUpright(False); t.SetTextAngle(pcbnew.EDA_ANGLE(90 if up else 0, pcbnew.DEGREES_T)); mid = V(int((x0 + x1) / 2), int((y0 + y1) / 2))
    def write(size, p):                                                        # и место, которое заняло имя
        t.SetTextSize(V(int(size), int(size))); t.SetTextThickness(max(int(size * .15), MM(.02))); t.SetPosition(p); return t.GetBoundingBox()
    size = min(.5 * min(w, h), MM(1.5)); b = write(size, mid); size *= min(1, .85 * max(w, h) / max(b.GetWidth(), b.GetHeight())); write(size, mid)      # буквы разной ширины: длину имени меряем
    if len({p.GetNumber() for p in pads}) > 2:                                 # у микросхемы имя не должно закрывать выводы: самое крупное, какое встаёт между ними, ближе к середине
        put(d, t) if free(write, size, mid, h if not up else w, up, [p.GetBoundingBox() for p in pads if p.IsOnLayer(cu)], (x0, y0, x1, y1)) else (write(size, mid), put(d, t))
    else:
        put(d, t)


def free(write, size, mid, room, up, pads, case):
    while size > MM(.22):
        n = int(room / 2 / MM(.05))
        for k in range(n):
            for s in (1, -1):
                o = int(s * k * MM(.05)); b = write(size, V(mid.x + o, mid.y) if up else V(mid.x, mid.y + o))
                if b.GetLeft() > case[0] and b.GetTop() > case[1] and b.GetRight() < case[2] and b.GetBottom() < case[3] and not any(b.Intersects(p) for p in pads):
                    return True
        size *= .9
    return False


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
    for f in F:
        draw(b, f)
    b.Save(out); print("деталей", len(F), "рисунков", sum(g.GetLayer() in NAMES for g in b.GetDrawings()))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[-1])
