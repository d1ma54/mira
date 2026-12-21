#!/usr/bin/env python3
"""make_3d.py [out_dir] : 3D models (STEP) of packages that the KiCad library does not have. Needs CadQuery (pip install cadquery).
Frame: origin = footprint origin, board surface z = 0, +y = up on the screen (footprint y with the sign changed), mm, nominal sizes.
  DHVQFN-16  Nexperia SOT763-1 (package information, 20 June 2022)
  R_Array 4x0201  Yageo YC104 (YC/TC series 102 to 358, V.9, table 1)
  Oscillator 3.2 x 2.5  YXC YSO110TR datasheet, drawing 3.2x2.5x1.00
  WQFN-30 4 x 6 (LM76005 RNP0030G), VQFN-HR-26 4 x 3.5 (TPS552882 RPM0026A)  body size and height from TI, terminals as the
      pads of the footprint cut at the body edge (the footprints follow TI land patterns), 0.2 mm thick
  L TaiTech TMPC1265  13.5 x 12.5 x 6.2 as the footprint says; terminals after its pads, not from the maker's drawing
Names after the folder build only those models."""
import os, sys
import cadquery as cq
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '3d')
# colours of the KiCad stock models
BLACK, MARK, TIN = (0.148, 0.145, 0.145), (0.691, 0.664, 0.598), (0.824, 0.820, 0.781)
WHITE, GLASS, GOLD = (0.895, 0.891, 0.813), (0.082, 0.086, 0.094), (0.859, 0.738, 0.496)
def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane('XY').box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
def union(parts):
    r = parts[0]
    for p in parts[1:]: r = r.union(p)
    return r
def save(name, parts):
    a = cq.Assembly(name=name)
    for n, s, c in parts: a.add(s, name=n, color=cq.Color(*c))
    fn = os.path.join(OUT, name + '.step'); a.export(fn)
    bb = a.toCompound().BoundingBox()
    print('%s: %.2f x %.2f x %.2f, z from %.3f' % (name, bb.xlen, bb.ylen, bb.zlen, bb.zmin))

def dhvqfn16():
    D, E, A, A1, b, c, L, e = 3.5, 2.5, 0.85, 0.02, 0.24, 0.2, 0.4, 0.5       # D along y
    def lead(ang, edge, pos):                                                  # rounded inner end, flush with the body side
        s = box(edge - L + b / 2, edge, -b / 2, b / 2, 0, c).union(cq.Workplane('XY').circle(b / 2).extrude(c).translate((edge - L + b / 2, 0, 0)))
        return s.translate((0, pos, 0)).rotate((0, 0, 0), (0, 0, 1), ang)
    leads = [lead(a, E / 2, (i - 2.5) * e) for a in (0, 180) for i in range(6)] + [lead(a, D / 2, s * e / 2) for a in (90, 270) for s in (-1, 1)]
    metal = union(leads + [box(-0.5, 0.5, -1.0, 1.0, 0, c)])
    mark = cq.Workplane('XY').circle(0.2).extrude(0.02).translate((-0.75, 1.25, A - 0.02))   # terminal 1 index area
    body = box(-E / 2, E / 2, -D / 2, D / 2, A1, A).cut(metal).cut(mark)
    save('DHVQFN-16-1EP_2.5x3.5mm_P0.5mm_EP1x2mm', [('body', body, BLACK), ('leads', metal, TIN), ('pin1', mark, MARK)])

def yc104():
    L, W2, T, P, H, B, W1, t = 1.4, 0.6, 0.35, 0.4, 0.2, 0.15, 0.15, 0.02     # L along y; t = plating and overcoat thickness
    ceramic = box(-W2 / 2, W2 / 2, -L / 2, L / 2, 0, T - t)
    term = []
    for i in range(4):
        y = (i - 1.5) * P
        for s in (-1, 1):
            o = s * W2 / 2
            def bx(w, z0, z1): return box(min(o, o - s * w), max(o, o - s * w), y - H / 2, y + H / 2, z0, z1)
            term.append(bx(t, 0, T).union(bx(W1, 0, t)).union(bx(B, T - t, T)))
    term = union(term); glass = box(-W2 / 2 + B, W2 / 2 - B, -L / 2, L / 2, T - t, T)
    save('R_Array_Convex_4x0201', [('ceramic', ceramic.cut(term), WHITE), ('terminals', term, TIN), ('overcoat', glass, GLASS)])

def yso110tr():
    X, Y, A, px, py, gx, gy, t = 3.2, 2.5, 1.0, 1.0, 0.75, 1.2, 1.0, 0.03      # pads = (body - gap) / 2
    zb, zr, r = 0.75, 0.88, 0.2                                                # ceramic top, seal ring top (scaled from the side view), corner notch
    corners = [(sx * X / 2, sy * Y / 2) for sx in (-1, 1) for sy in (-1, 1)]
    cyl = lambda rad, z: union([cq.Workplane('XY').center(*p).circle(rad).extrude(z) for p in corners])
    base = box(-X / 2, X / 2, -Y / 2, Y / 2, 0, zb)
    pads = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = box(min(sx * gx / 2, sx * X / 2), max(sx * gx / 2, sx * X / 2), min(sy * gy / 2, sy * Y / 2), max(sy * gy / 2, sy * Y / 2), 0, t)
            if (sx, sy) == (-1, -1):                                           # pad 1 has a cut inner corner
                p = p.cut(cq.Workplane('XY').polyline([(-gx / 2, -gy / 2), (-gx / 2 - 0.3, -gy / 2), (-gx / 2, -gy / 2 - 0.3)]).close().extrude(t))
            pads.append(p)
    plated = cyl(r + t, 0.5).intersect(base)                                   # plated corner notches
    metal = union(pads).union(plated).cut(cyl(r, zb))
    ceramic = base.cut(cyl(r, zb)).cut(metal)
    ring = box(-X / 2 + 0.15, X / 2 - 0.15, -Y / 2 + 0.15, Y / 2 - 0.15, zb, zr).edges('|Z').fillet(0.25)
    lid = box(-X / 2 + 0.25, X / 2 - 0.25, -Y / 2 + 0.25, Y / 2 - 0.25, zr, A).edges('|Z').fillet(0.2)
    mark = cq.Workplane('XY').circle(0.15).extrude(0.05).translate((-0.95, -0.65, A - 0.05))
    save('Oscillator_SMD_YXC_YSO110TR-4Pin_3.2x2.5mm', [('ceramic', ceramic, BLACK), ('pads', metal, GOLD), ('ring', ring, GOLD), ('lid', lid.cut(mark), TIN), ('pin1', mark, GLASS)])

def qfn(name, X, Y, A, pads, mark_at):
    """Leadless package X x Y x A; pads = (x, y, w, h) in footprint coordinates (y down)."""
    c, A1 = 0.2, 0.02
    metal = union([box(max(x - w / 2, -X / 2), min(x + w / 2, X / 2), max(-y - h / 2, -Y / 2), min(-y + h / 2, Y / 2), 0, c) for x, y, w, h in pads])
    mark = cq.Workplane('XY').circle(0.2).extrude(0.02).translate((mark_at[0], mark_at[1], A - 0.02))
    body = box(-X / 2, X / 2, -Y / 2, Y / 2, A1, A).cut(metal).cut(mark)
    save(name, [('body', body, BLACK), ('leads', metal, TIN), ('pin1', mark, MARK)])

def lm76005_rnp():
    pads = [(sx * 1.825, (i - 5) * 0.5, 0.75, 0.25) for sx in (-1, 1) for i in range(11)]
    pads += [(x, sy * 2.9, 0.25, 0.6) for sy in (-1, 1) for x in (-0.75, -0.25, 0.25, 0.75)] + [(0, 0, 1.8, 4.5)]
    qfn('TI_LM76005_RNP0030G', 4.0, 6.0, 0.8, pads, (-1.4, 2.4))

def tps552882_rpm():
    pads = [(sx * 1.6, sy * 1.4875, 0.8, 0.225) for sx in (-1, 1) for sy in (-1, 1)]                 # corner terminals 1, 7, 13, 19
    pads += [(sx * 1.9, sy * 1.0, 0.6, 0.25) for sx in (-1, 1) for sy in (-1, 1)] + [(sx * 1.8375, y, 0.725, 0.25) for sx in (-1, 1) for y in (-0.5, 0, 0.5)]
    pads += [(x, 1.6375, 0.25, 0.625) for x in (-1.125, -0.625, -0.125, 0.625, 1.125)] + [(x, -1.6125, 0.25, 0.675) for x in (-1.05, 1.05)] + [(x, -1.65, 0.25, 0.6) for x in (-0.25, 0.25)]
    pads += [(x, 0, 0.375, 1.425) for x in (-0.625, 0, 0.625)]
    qfn('TI_RPM0026A_VQFN-HR-26_3.5x4mm', 4.0, 3.5, 1.0, pads, (-1.5, 1.25))

def tmpc1265():
    B, H, T, tw, t = 12.5, 6.2, 13.5, 4.7, 0.15                                # moulded body B x B x H; T over the terminals, each tw wide
    body = box(-B / 2, B / 2, -B / 2, B / 2, 0.05, H).edges('|Z').chamfer(0.5).faces('>Z').edges().fillet(0.4)
    term = []
    for s in (-1, 1):
        under = box(min(s * 4.0, s * T / 2), max(s * 4.0, s * T / 2), -tw / 2, tw / 2, 0, t)        # the foot the pad meets (pads 3.1 x 5 at 5.55)
        up = box(min(s * (T / 2 - t), s * T / 2), max(s * (T / 2 - t), s * T / 2), -tw / 2, tw / 2, 0, 2.5)
        fill = box(min(s * B / 2, s * (T / 2 - t)), max(s * B / 2, s * (T / 2 - t)), -tw / 2, tw / 2, 0, 2.5)   # the terminal lies on the side of the body
        term.append(under.union(up).union(fill))
    term = union(term)
    save('L_TaiTech_TMPC1265_13.5x12.5mm', [('body', body.cut(term), (0.25, 0.25, 0.25)), ('terminals', term, TIN)])

ALL = dict(dhvqfn16=dhvqfn16, yc104=yc104, yso110tr=yso110tr, lm76005_rnp=lm76005_rnp, tps552882_rpm=tps552882_rpm, tmpc1265=tmpc1265)
for n in (sys.argv[2:] or ALL): ALL[n]()
