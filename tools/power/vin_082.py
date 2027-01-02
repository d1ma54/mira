"""Power 0.8.2: запас на входе 24 В стоит там, где линия расходится. C101 переезжает из левого тупика к диоду D101, новый C118 (такой же) — на обороте у истока Q101 и предохранителя F101.
Запуск: vin_082.py sch slot.kicad_sch — один раз; vin_082.py pcb было.kicad_pcb стало.kicad_pcb (писать в пустую папку и копировать только плату: pcbnew переписывает .kicad_pro рядом)"""
import re
import sys
import uuid

NS = uuid.UUID("14432c64-3258-5471-95dc-97427ed1a8e6"); uid = lambda s: str(uuid.uuid5(NS, "c118-" + s)); SYM = uid("symbol")


def block(t, tag, has):
    """границы блока (tag …), в котором есть строка has"""
    i = 0
    while (i := t.find("(" + tag + " ", i)) >= 0:
        d = 0
        for j in range(i, len(t)):
            d += (t[j] == "(") - (t[j] == ")")
            if not d:
                break
        if has in t[i:j + 1]:
            return i, j + 1
        i = j
    raise SystemExit(has)


def sch(path):
    t = open(path, encoding="utf8").read(); assert '"C118"' not in t
    def copy(has, old, new, ref, name):
        a, e = block(t, "symbol", has); s = t[a:e]; (x, y), (u, v) = old, new; k = [0]
        def at(m):
            return "(at %g %g%s" % (float(m[1]) - x + u, float(m[2]) - y + v, m[3])
        s = re.sub(r"\(at ([-\d.]+) ([-\d.]+)([ )])", at, s)
        def fresh(m):
            k[0] += 1; return '(uuid "%s")' % (SYM if name == "symbol" and k[0] == 1 else uid(name + str(k[0])))
        s = re.sub(r'\(uuid "[^"]+"\)', fresh, s); return s.replace('"%s"' % ref[0], '"%s"' % ref[1])
    new = [copy('"Reference" "C102"', (210.82, 80.01), (182.88, 80.01), ("C102", "C118"), "symbol"), copy('"Reference" "#PWR016"', (210.82, 83.82), (182.88, 83.82), ("#PWR016", "#PWR919"), "gnd")]
    new[0] = re.sub(r'(\(property "(?:Reference|Value)" "[^"]+" \(at )[-\d.]+( .*?\(justify )right', r"\g<1>185.42\g<2>left", new[0])      # подпись справа: слева уже C101
    assert '"#PWR919"' not in t
    a, e = block(t, "junction", ""); new.append('(junction (at 182.88 76.2) (diameter 0) (color 0 0 0 0) (uuid "%s"))' % uid("junction"))
    t = t[:a] + "\n\t".join(new) + "\n\t" + t[a:]; open(path, "w", encoding="utf8").write(t)


def pcb(src, out):
    import pcbnew
    N = "Net-(D101-A1)"; MM = pcbnew.FromMM; P = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y)); b = pcbnew.LoadBoard(src); gnd, net = b.FindNet("GND"), b.FindNet(N)
    near = lambda p, x, y, r=.05: abs(p.x / 1e6 - x) < r and abs(p.y / 1e6 - y) < r
    c = b.FindFootprintByReference("C101"); old = c.GetBoundingBox(False); gone = [(27.35, 81.55), (28.1, 81.55), (27.73, 78.15), (48.5, 82), (37, 82), (37, 78)]
    for t in list(b.GetTracks()):                                            # земля старого места C101 и переходные на новых местах
        v = t.GetClass() == "PCB_VIA"
        if t.GetNetname() == "GND" and (v and any(near(t.GetPosition(), *q) for q in gone) or not v and 26.8 < t.GetStart().x / 1e6 < 28.6 and 77.5 < t.GetStart().y / 1e6 < 81.9 and 26.8 < t.GetEnd().x / 1e6 < 28.6):
            b.Delete(t)
    n = pcbnew.Cast_to_FOOTPRINT(c.Duplicate(False)); n.SetReference("C118"); n.SetPath(pcbnew.KIID_PATH(c.GetPath().AsString().rsplit("/", 1)[0] + "/" + SYM)); b.Add(n)
    n.Flip(n.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for f, x, y in ((c, 49.15, 79.55), (n, 36.4, 79.62)):                      # вертикально, первый вывод (24 В) к полосе
        f.SetPosition(P(x, y))
        for a in (0, 90, 180, 270):
            f.SetOrientationDegrees(a); p1, p2 = (f.FindPadByNumber(q).GetPosition() for q in "12")
            if abs(p1.x - p2.x) < 1000 and p1.y > p2.y:
                break
    def track(net, l, w, *pts):
        for a, e in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*e)); t.SetWidth(MM(w)); t.SetLayer(l); t.SetNet(net); b.Add(t)
    def via(x, y):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetWidth(MM(.6)); v.SetDrill(MM(.3)); v.SetNet(gnd); b.Add(v)
    F, B = pcbnew.F_Cu, pcbnew.B_Cu; g = c.FindPadByNumber("2").GetPosition().y / 1e6; h = n.FindPadByNumber("2").GetPosition().y / 1e6
    via(49.72, 77.08); via(50.45, 77.08); track(gnd, F, .48, (49.72, g), (49.72, 77.08), (50.45, 77.08))
    for x in (36.02, 36.78):
        via(x, 79.13); track(gnd, B, .48, (x, h), (x, 79.13))
    via(27.5, 82)                                                              # сетка земли на месте старого C101
    L, R, T, Z = 24.2, 53.3, 82.65, 84.2
    TOP = [(L, Z), (L, T), (29.06, T), (29.06, 80.4), (30.26, 80.4), (30.26, T), (37.63, T), (37.63, 78.9), (39.23, 78.9), (39.23, 81.45), (44.75, 81.45), (44.75, 78.4), (47.85, 78.4),
           (47.85, 80.45), (52.85, 80.45), (52.85, T), (R, T), (R, Z)]           # D101, C101 и TP101 стоят на одной площадке
    LOW = [(L, Z), (L, T), (35.52, T), (35.52, 80.6), (37.28, 80.6), (37.28, T), (R, T), (R, Z)]
    for z in b.Zones():
        if z.GetNetname() == N:
            s = z.Outline(); s.RemoveAllContours(); s.NewOutline(); [s.Append(P(*q)) for q in (TOP if z.GetLayer() == F else LOW)]; z.HatchBorder()
    for q, x, y in ((c.Reference(), 48.25, 76.3), (b.FindFootprintByReference("TP102").Value(), 51.95, 74.85)):    # подписи: не на площадках
        q.SetTextAngleDegrees(0); q.SetKeepUpright(False); q.SetPosition(P(x, y))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
    for f in (c, n):
        print(f.GetReference(), f.GetOrientationDegrees(), f.IsFlipped(), [(p.GetNumber(), p.GetNetname(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in f.Pads()], "имя", f.Reference().GetPosition().x / 1e6, f.Reference().GetPosition().y / 1e6, f.Reference().GetTextAngleDegrees(), b.GetLayerName(f.Reference().GetLayer()), f.Reference().IsVisible())


if __name__ == "__main__":
    {"sch": sch, "pcb": pcb}[sys.argv[1]](*sys.argv[2:])
