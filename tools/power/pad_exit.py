"""Где дорожка выходит из площадки так, что её край торчит сбоку, мимо площадки.
Запуск: pad_exit.py плата.kicad_pcb [x0 y0 x1 y1]; печатает места и число; вторая часть — дорожка идёт вдоль края площадки"""
import math
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1]); box = [float(v) for v in sys.argv[2:6]] or [0, 0, 999, 999]; M = 1e6
V = lambda x, y: pcbnew.VECTOR2I(round(x), round(y)); CU = [pcbnew.F_Cu, pcbnew.B_Cu]; TOL, IN = .012 * M, .16 * M
fills = {}
for z in b.Zones():
    if not z.GetIsRuleArea():
        for l in CU:
            if z.IsOnLayer(l):
                fills.setdefault((z.GetNetCode(), l), []).append(z.GetFilledPolysList(l))
pads = {}
for p in b.GetPads():
    if p.GetParentFootprint().GetReference().startswith("J1") or p.GetNetCode() == 0:
        continue
    for l in CU:
        if p.IsOnLayer(l):
            s = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, l, int(TOL), 2000, pcbnew.ERROR_OUTSIDE); pads.setdefault((p.GetNetCode(), l), []).append((p, s))


def way(t):
    """точки оси с шагом 0,01 мм"""
    a, e = t.GetStart(), t.GetEnd()
    if t.GetClass() == "PCB_ARC":
        c, r = t.GetCenter(), t.GetRadius(); f = math.atan2(a.y - c.y, a.x - c.x); g = t.GetAngle().AsRadians(); n = max(3, int(abs(g) * r / 1e4))
        return [(c.x + r * math.cos(f + g * i / n), c.y + r * math.sin(f + g * i / n)) for i in range(n + 1)]
    n = max(2, int(math.dist((a.x, a.y), (e.x, e.y)) / 1e4)); return [(a.x + (e.x - a.x) * i / n, a.y + (e.y - a.y) * i / n) for i in range(n + 1)]


found, along = {}, {}
for t in b.GetTracks():
    if t.GetClass() == "PCB_VIA" or t.GetLayer() not in CU:
        continue
    k = (t.GetNetCode(), t.GetLayer()); bb = t.GetBoundingBox()
    for p, s in pads.get(k, []):
        if not bb.Intersects(p.GetBoundingBox()):
            continue
        q = way(t); ins = [s.Contains(V(*c)) for c in q]; half = t.GetWidth() / 2
        run = 0  # ось снаружи, а край дорожки уже на площадке: дорожка ползёт вдоль края
        for i in range(len(q) - 1):
            d = math.dist(q[i], q[i + 1]) or 1; dx, dy = (q[i + 1][0] - q[i][0]) / d, (q[i + 1][1] - q[i][1]) / d
            run += d / M if not ins[i] and any(s.Contains(V(q[i][0] - k2 * dy * (half - 2e4), q[i][1] + k2 * dx * (half - 2e4))) for k2 in (1, -1)) and not any(f.Contains(V(*q[i])) for f in fills.get(k, [])) else 0
        if run > .12 and box[0] < q[0][0] / M < box[2] and box[1] < q[0][1] / M < box[3]:
            n = f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"; along[n] = max(along.get(n, (0,)), (run, p.GetNetname().split("/")[-1], round(q[0][0] / M, 2), round(q[0][1] / M, 2)))
        for i in range(len(q) - 1):
            if ins[i] == ins[i + 1]:
                continue
            (x, y), (u, w) = (q[i], q[i + 1]) if ins[i + 1] else (q[i + 1], q[i]); d = math.dist((x, y), (u, w)) or 1; dx, dy = (u - x) / d, (w - y) / d
            for side in (1, -1):
                c = V(u + dx * IN - side * dy * half, w + dy * IN + side * dx * half)
                if not s.Contains(c) and not any(f.Contains(c) for f in fills.get(k, [])):
                    if box[0] < u / M < box[2] and box[1] < w / M < box[3]:
                        g = next((h for h in range(0, 300) if s.Contains(V(c.x + side * dy * h * 1e3, c.y - side * dx * h * 1e3))), 300)
                        n = f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"; found[n] = max(found.get(n, (0,)), (g / 1e3, p.GetNetname().split("/")[-1], round(u / M, 2), round(w / M, 2)))
for n, v in sorted(found.items(), key=lambda a: -a[1][0]):
    print(f"{n:9} торчит на {v[0]:.3f} мм  {v[1]:22} ({v[2]}, {v[3]})")
for n, v in sorted(along.items(), key=lambda a: -a[1][0]):
    print(f"{n:9} вдоль края {v[0]:.2f} мм  {v[1]:22} ({v[2]}, {v[3]})")
print("всего", len(found), "+", len(along))
