"""Assembly (F.Fab) drawings for MIRA.pretty footprints.

Adds a plan view of the leads/terminations (0.05 mm strokes, marker width),
centres ${REFERENCE} on the body, sizes it to the body, hides Value.
Idempotent: previously generated 0.05 mm items are removed first.
Usage: python3 fablib.py <MIRA.pretty>
"""
import os, sys, pcbnew

MM = pcbnew.FromMM
GEN_W = MM(0.05)
CHIP = ('R_0', 'R_1', 'C_0', 'C_1', 'L_0', 'LED_', 'CP_')
LEADS = ('SOT-', 'SOIC-', 'TSSOP-', 'LQFP-', 'QFN-')
SKIP = ('DIMM288', 'PinHeader', 'D_SMA', 'Oscillator', 'L_Sunlord', 'R_Array')


def body_box(fp):
    xs, ys = [], []
    for it in fp.GraphicalItems():
        if it.GetLayer() == pcbnew.F_Fab and it.GetClass() == 'PCB_SHAPE' and it.GetWidth() != GEN_W:
            b = it.GetBoundingBox()
            xs += [b.GetLeft(), b.GetRight()]; ys += [b.GetTop(), b.GetBottom()]
    if not xs:
        return None
    h = MM(0.05)  # half of the 0.1 stroke
    return (min(xs) + h, min(ys) + h, max(xs) - h, max(ys) - h)


def add(fp, shape, **kw):
    s = pcbnew.PCB_SHAPE(fp, shape)
    s.SetLayer(pcbnew.F_Fab)
    s.SetWidth(GEN_W)
    s.SetFilled(False)
    if shape == pcbnew.SHAPE_T_CIRCLE:
        s.SetCenter(kw['c']); s.SetEnd(pcbnew.VECTOR2I(kw['c'].x + kw['r'], kw['c'].y))
    else:
        s.SetStart(kw['a']); s.SetEnd(kw['b'])
    fp.Add(s)


def rect(fp, x0, y0, x1, y1):
    if x1 - x0 < MM(0.02) or y1 - y0 < MM(0.02):
        return
    add(fp, pcbnew.SHAPE_T_RECT, a=pcbnew.VECTOR2I(int(x0), int(y0)), b=pcbnew.VECTOR2I(int(x1), int(y1)))


def line(fp, x0, y0, x1, y1):
    add(fp, pcbnew.SHAPE_T_SEGMENT, a=pcbnew.VECTOR2I(int(x0), int(y0)), b=pcbnew.VECTOR2I(int(x1), int(y1)))


def fit_text(t, body, nchars=4):
    x0, y0, x1, y1 = body
    w, h = x1 - x0, y1 - y0
    vert = h > w * 1.3
    L, S = (h, w) if vert else (w, h)
    size = min(S * 0.6, L * 0.85 / (nchars * 1.0), MM(1.5))
    size = max(size, MM(0.1))
    t.SetTextSize(pcbnew.VECTOR2I(int(size), int(size)))
    t.SetTextThickness(max(int(size * 0.15), MM(0.02)))
    t.SetPosition(pcbnew.VECTOR2I(int((x0 + x1) / 2), int((y0 + y1) / 2)))
    t.SetTextAngle(pcbnew.EDA_ANGLE(90 if vert else 0, pcbnew.DEGREES_T))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)


def process(fp, name):
    for it in list(fp.GraphicalItems()):
        if it.GetLayer() == pcbnew.F_Fab and it.GetClass() == 'PCB_SHAPE' and it.GetWidth() == GEN_W:
            fp.Remove(it)
    fp.Value().SetVisible(False)
    body = body_box(fp)
    if body is None:
        return 'no body'
    x0, y0, x1, y1 = body
    for it in fp.GraphicalItems():
        if it.GetClass() == 'PCB_TEXT' and it.GetText() == '${REFERENCE}' and it.GetLayer() == pcbnew.F_Fab:
            fit_text(it, body)
    if name.startswith(SKIP):
        return 'text only'
    pads = [p for p in fp.Pads() if p.IsOnLayer(pcbnew.F_Cu)]
    if name.startswith('BGA'):
        for p in pads:
            add(fp, pcbnew.SHAPE_T_CIRCLE, c=p.GetPosition(), r=MM(0.225))
        return 'balls %d' % len(pads)
    if name.startswith(CHIP):
        for p in pads:
            b = p.GetBoundingBox()
            if p.GetPosition().x < (x0 + x1) / 2:
                xe = min(b.GetRight(), x1)
            else:
                xe = max(b.GetLeft(), x0)
            line(fp, xe, y0, xe, y1)
        return 'terminations'
    if name.startswith(LEADS):
        n = 0
        for p in pads:
            if p.GetNumber() == '' or p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                continue  # paste/thermal sub-pads
            b = p.GetBoundingBox()
            px, py = p.GetPosition().x, p.GetPosition().y
            l, t, r, bt = b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()
            if x0 <= px <= x1 and y0 <= py <= y1:
                # pad under the body (QFN leads, exposed pad): draw its outline
                rect(fp, max(l, x0), max(t, y0), min(r, x1), min(bt, y1))
            elif px < x0 or px > x1:
                hw = (bt - t) * 0.65 / 2
                toe = MM(0.1)
                rect(fp, l + toe, py - hw, x0, py + hw) if px < x0 else rect(fp, x1, py - hw, r - toe, py + hw)
            else:
                hw = (r - l) * 0.65 / 2
                toe = MM(0.1)
                rect(fp, px - hw, t + toe, px + hw, y0) if py < y0 else rect(fp, px - hw, y1, px + hw, bt - toe)
            n += 1
        return 'leads %d' % n
    return 'text only'


if __name__ == '__main__':
    lib = os.path.abspath(sys.argv[1])
    IO = pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP)
    for f in sorted(os.listdir(lib)):
        if not f.endswith('.kicad_mod'):
            continue
        name = f[:-10]
        fp = pcbnew.FootprintLoad(lib, name)
        r = process(fp, name)
        IO.FootprintSave(lib, fp)
        print('%-70s %s' % (name, r))
