#!/usr/bin/env python3
"""make_3d.py [out_dir] : 3D models (STEP) of packages that the KiCad library does not have. Needs CadQuery (pip install cadquery).
Frame: origin = footprint origin, board surface z = 0, +y = up on the screen (footprint y with the sign changed), mm, nominal sizes.
  DHVQFN-16  Nexperia SOT763-1 (package information, 20 June 2022)
  R_Array 4x0201  Yageo YC104 (YC/TC series 102 to 358, V.9, table 1)
  Oscillator 3.2 x 2.5  YXC YSO110TR datasheet, drawing 3.2x2.5x1.00"""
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

dhvqfn16(); yc104(); yso110tr()
