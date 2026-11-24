"""Apply MIRA.pretty assembly drawings to a board, hide all fields but Reference.

Usage: python3 fabboard.py <board.kicad_pcb> <MIRA.pretty> [out.kicad_pcb]
Silkscreen is untouched; only Fab-layer shapes, the Fab ${REFERENCE} text
and field visibility change. Custom Fab texts are kept.
Library geometry is read in local coordinates and transformed by hand; the
transform is checked against every pad position on the board.
"""
import sys, os, math, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcbnew, fablib

src, lib = sys.argv[1], os.path.abspath(sys.argv[2])
out = sys.argv[3] if len(sys.argv) > 3 else src
V = pcbnew.VECTOR2I

# ---- library data in local coordinates (plain python, no live objects kept)
LIB = {}
def libdata(name):
    if name in LIB:
        return LIB[name]
    lf = pcbnew.FootprintLoad(lib, name)
    shapes = []
    for it in lf.GraphicalItems():
        if it.GetLayer() != pcbnew.F_Fab or it.GetClass() != 'PCB_SHAPE':
            continue
        t, w = it.GetShape(), it.GetWidth()
        if t == pcbnew.SHAPE_T_RECT:
            s, e = it.GetStart(), it.GetEnd()
            pts = [(s.x, s.y), (e.x, s.y), (e.x, e.y), (s.x, e.y)]
            shapes.append(('poly', pts, w, False))
        elif t == pcbnew.SHAPE_T_POLY:
            ol = it.GetPolyShape().Outline(0)
            pts = [(ol.CPoint(i).x, ol.CPoint(i).y) for i in range(ol.PointCount())]
            shapes.append(('poly', pts, w, it.IsSolidFill()))
        elif t == pcbnew.SHAPE_T_SEGMENT:
            shapes.append(('seg', [(it.GetStart().x, it.GetStart().y), (it.GetEnd().x, it.GetEnd().y)], w, False))
        elif t == pcbnew.SHAPE_T_CIRCLE:
            c = it.GetCenter()
            shapes.append(('circle', [(c.x, c.y)], w, it.GetRadius()))
        elif t == pcbnew.SHAPE_T_ARC:
            shapes.append(('arc', [(p.x, p.y) for p in (it.GetStart(), it.GetArcMid(), it.GetEnd())], w, False))
        else:
            raise SystemExit('unsupported shape %s in %s' % (t, name))
    pads = {}
    for p in lf.Pads():
        pads.setdefault(p.GetNumber(), []).append((p.GetPosition().x, p.GetPosition().y))
    LIB[name] = (shapes, fablib.body_box(lf), pads)
    return LIB[name]


def xf(fp):
    o = fp.GetOrientation().AsRadians()
    c, s = math.cos(o), math.sin(o)
    P = fp.GetPosition()
    fl = fp.IsFlipped()
    def f(x, y):
        if fl:
            y = -y
        return V(int(round(P.x + x * c + y * s)), int(round(P.y - x * s + y * c)))
    return f


st = collections.Counter()
b = pcbnew.LoadBoard(src)
FAB = (pcbnew.F_Fab, pcbnew.B_Fab)
for fp in b.GetFootprints():
    name = fp.GetFPID().GetLibItemName().wx_str()
    for fld in fp.GetFields():
        if not fld.IsReference() and fld.IsVisible():
            fld.SetVisible(False); st['fields hidden'] += 1
    if name.startswith('DIMM288'):
        continue
    shapes, body, lpads = libdata(name)
    T = xf(fp)
    # verify the transform on the pads
    for p in fp.Pads():
        cand = lpads.get(p.GetNumber(), [])
        bp = p.GetPosition()
        if not any(abs(T(*q).x - bp.x) < 2000 and abs(T(*q).y - bp.y) < 2000 for q in cand):
            raise SystemExit('transform mismatch %s pad %s' % (fp.GetReference(), p.GetNumber()))
    layer = pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab
    reftext = None
    for it in list(fp.GraphicalItems()):
        if it.GetLayer() not in FAB:
            continue
        if it.GetClass() == 'PCB_TEXT':
            if it.GetText() == '${REFERENCE}':
                reftext = it
            continue
        fp.Remove(it)
    for kind, pts, w, extra in shapes:
        if kind == 'circle':
            n = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_CIRCLE)
            ctr = T(*pts[0]); n.SetCenter(ctr); n.SetEnd(V(ctr.x + extra, ctr.y))
        elif kind == 'seg':
            n = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
            n.SetStart(T(*pts[0])); n.SetEnd(T(*pts[1]))
        elif kind == 'arc':
            n = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_ARC)
            n.SetArcGeometry(T(*pts[0]), T(*pts[1]), T(*pts[2]))
        else:
            n = pcbnew.PCB_SHAPE(fp, pcbnew.SHAPE_T_POLY)
            vec = pcbnew.VECTOR_VECTOR2I()
            for q in pts:
                vec.append(T(*q))
            n.SetPolyPoints(vec)
            n.SetFilled(bool(extra))
        if kind != 'poly':
            n.SetFilled(False)
        n.SetWidth(w)
        n.SetLayer(layer)
        fp.Add(n)
        st['fab shapes'] += 1
    if body:
        x0, y0, x1, y1 = body
        if reftext is None:
            reftext = pcbnew.PCB_TEXT(fp); reftext.SetText('${REFERENCE}'); reftext.SetLayer(layer)
            reftext.SetMirrored(fp.IsFlipped()); fp.Add(reftext); st['ref text added'] += 1
        w, h = x1 - x0, y1 - y0
        vert = h > w * 1.3
        L, S = (h, w) if vert else (w, h)
        n = max(len(fp.GetReference()), 2)
        size = max(min(S * 0.6, L * 0.85 / n, pcbnew.FromMM(1.5)), pcbnew.FromMM(0.1))
        reftext.SetTextSize(V(int(size), int(size)))
        reftext.SetTextThickness(max(int(size * 0.15), pcbnew.FromMM(0.02)))
        reftext.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        reftext.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        reftext.SetPosition(T((x0 + x1) / 2, (y0 + y1) / 2))
        ang = fp.GetOrientation().AsDegrees() + (90 if vert else 0)
        reftext.SetTextAngle(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
        reftext.SetVisible(True)
    st['footprints'] += 1

b.Save(out)
print(dict(st))
