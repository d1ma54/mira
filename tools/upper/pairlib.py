#!/usr/bin/env python3
"""pairlib.py : rounded polylines and coupled pairs for the upper-zone routing scripts.

A path is a list of vertices (x, y, r): r is the wanted bend radius at that vertex (0 or None = sharp, ends ignore it).
round_path() turns it into straight pieces and tangent arcs; a radius that does not fit between its neighbours is reduced.
pair_paths() offsets a centreline to both sides by H; at every bend the two lines get concentric arcs (Rc -/+ H), so the gap
of the pair stays constant through the bend.
hump() is one smooth bump for length matching: three tangent arcs of one radius (turn out by phi, back by 2 phi, in by phi)."""
import math, pcbnew
MM = pcbnew.FromMM; mm = pcbnew.ToMM
V = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))


def _u(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy)
    return (dx / L, dy / L), L


def round_path(path, fixed=False, end_keep=0.02):
    """-> list of ('L', p, q) and ('A', p, mid, q). fixed=True: radii must fit as given (raises otherwise)."""
    pts = [(p[0], p[1]) for p in path]
    # drop repeated points
    keep = [0] + [i for i in range(1, len(pts)) if math.dist(pts[i], pts[i - 1]) > 1e-6]
    path = [path[i] for i in keep]; pts = [pts[i] for i in keep]
    n = len(pts)
    if n < 2: return []
    T = [0.0] * n; ang = [0.0] * n
    for i in range(1, n - 1):
        (v1, _), (v2, _) = _u(pts[i - 1], pts[i]), _u(pts[i], pts[i + 1])
        c = max(-1.0, min(1.0, v1[0] * v2[0] + v1[1] * v2[1])); th = math.acos(c); ang[i] = th
        r = path[i][2] if len(path[i]) > 2 and path[i][2] else 0.0
        T[i] = r * math.tan(th / 2) if th > 1e-4 and th < math.pi - 1e-3 else 0.0
    # fit tangent lengths into the segments
    for j in range(n - 1):
        L = math.dist(pts[j], pts[j + 1]); a, b = T[j], T[j + 1]
        room = L - (end_keep if j == 0 else 0) - (end_keep if j + 1 == n - 1 else 0)
        if a + b > 0 and a + b > room + 1e-9:
            if fixed: raise ValueError('radius does not fit at %s' % (pts[j],))
            k = room / (a + b); T[j] *= k; T[j + 1] *= k
    out = []; cur = pts[0]
    for i in range(1, n - 1):
        if T[i] < 1e-5:
            if math.dist(cur, pts[i]) > 1e-6: out.append(('L', cur, pts[i]))
            cur = pts[i]; continue
        (v1, _), (v2, _) = _u(pts[i - 1], pts[i]), _u(pts[i], pts[i + 1])
        s = (pts[i][0] - v1[0] * T[i], pts[i][1] - v1[1] * T[i]); e = (pts[i][0] + v2[0] * T[i], pts[i][1] + v2[1] * T[i])
        r = T[i] / math.tan(ang[i] / 2)
        bx, by = v2[0] - v1[0], v2[1] - v1[1]; bl = math.hypot(bx, by); bx, by = bx / bl, by / bl
        d = r / math.cos(ang[i] / 2); cx, cy = pts[i][0] + bx * d, pts[i][1] + by * d
        m = (cx - bx * r, cy - by * r)
        if math.dist(cur, s) > 1e-6: out.append(('L', cur, s))
        out.append(('A', s, m, e)); cur = e
    if math.dist(cur, pts[-1]) > 1e-6: out.append(('L', cur, pts[-1]))
    return out


def path_length(items):
    L = 0.0
    for it in items:
        if it[0] == 'L': L += math.dist(it[1], it[2])
        else:
            s, m, e = it[1:]; ch = math.dist(s, e); sag = abs((e[0] - s[0]) * (m[1] - s[1]) - (e[1] - s[1]) * (m[0] - s[0])) / ch
            r = (ch * ch / 4 + sag * sag) / (2 * sag); L += 2 * r * math.asin(min(1.0, ch / (2 * r)))
    return L


def pair_paths(c, H, Rc, rmin=0.16):
    """centreline c = [(x, y), ...] -> (left, right) paths with concentric bend radii. Left = side of the normal (-dy, dx).
    The centre radius is reduced where the legs are short; rmin is the smallest allowed inner radius."""
    n = len(c); Rv = [0.0] * n; turn = [0] * n; th = [0.0] * n
    for i in range(1, n - 1):
        (v1, _), (v2, _) = _u(c[i - 1], c[i]), _u(c[i], c[i + 1])
        cr = v1[0] * v2[1] - v1[1] * v2[0]; th[i] = math.acos(max(-1, min(1, v1[0] * v2[0] + v1[1] * v2[1])))
        turn[i] = 1 if cr > 0 else -1; Rv[i] = Rc if th[i] > 1e-4 else 0.0
    T = [Rv[i] * math.tan(th[i] / 2) for i in range(n)]
    for j in range(n - 1):
        L = math.dist(c[j], c[j + 1]); a, b = T[j], T[j + 1]
        # the outer line needs (R + H) tan: keep that inside the leg
        need = a + b + H * (math.tan(th[j] / 2) + math.tan(th[j + 1] / 2))
        if need > L - 1e-9:
            k = max(0.0, (L - H * (math.tan(th[j] / 2) + math.tan(th[j + 1] / 2))) / (a + b)) if a + b > 0 else 1
            T[j] *= k; T[j + 1] *= k
    for i in range(1, n - 1):
        if th[i] > 1e-4:
            Rv[i] = T[i] / math.tan(th[i] / 2)
            if Rv[i] - H < rmin: raise ValueError('pair bend too tight at %s: R %.3f' % (c[i], Rv[i]))
    def side(d):
        out = []
        for i in range(n):
            if i == 0: (v, _) = _u(c[0], c[1]); out.append((c[0][0] - v[1] * d, c[0][1] + v[0] * d, 0)); continue
            if i == n - 1: (v, _) = _u(c[-2], c[-1]); out.append((c[-1][0] - v[1] * d, c[-1][1] + v[0] * d, 0)); continue
            (v1, _), (v2, _) = _u(c[i - 1], c[i]), _u(c[i], c[i + 1])
            n1 = (-v1[1], v1[0]); n2 = (-v2[1], v2[0]); mx, my = n1[0] + n2[0], n1[1] + n2[1]; ml = math.hypot(mx, my); mx, my = mx / ml, my / ml
            k = d / (mx * n1[0] + my * n1[1])
            out.append((c[i][0] + mx * k, c[i][1] + my * k, Rv[i] - turn[i] * d if Rv[i] else 0))
        return out
    return side(H), side(-H)


def emit(b, items, layer, net, w):
    """add straight tracks and arcs to the board; returns the new items"""
    new = []
    for it in items:
        if it[0] == 'L':
            t = pcbnew.PCB_TRACK(b); t.SetStart(V(*it[1])); t.SetEnd(V(*it[2]))
        else:
            t = pcbnew.PCB_ARC(b); t.SetStart(V(*it[1])); t.SetMid(V(*it[2])); t.SetEnd(V(*it[3]))
        t.SetLayer(layer); t.SetWidth(MM(w)); t.SetNet(net); b.Add(t); new.append(t)
    return new


def hump(p0, u, v, r, phi):
    """one bump starting at p0 along u, bulging to v: three arcs. Returns (items, end point). Span 4 r sin(phi),
    height 2 r (1 - cos(phi)), extra length 4 r (phi - sin(phi))."""
    def pt(c, a, b): return (c[0] + r * (u[0] * a + v[0] * b), c[1] + r * (u[1] * a + v[1] * b))
    c1 = (p0[0] + v[0] * r, p0[1] + v[1] * r)
    w = (math.sin(phi), -math.cos(phi))            # c1 -> end of the first arc, in (u, v) components
    e1 = pt(c1, w[0], w[1]); m1 = pt(c1, math.sin(phi / 2), -math.cos(phi / 2))
    c2 = pt(c1, 2 * w[0], 2 * w[1])
    top = pt(c2, 0, 1); e2 = pt(c2, math.sin(phi), math.cos(phi))
    c3 = (c1[0] + u[0] * 4 * r * math.sin(phi), c1[1] + u[1] * 4 * r * math.sin(phi))
    m3 = pt(c3, -math.sin(phi / 2), -math.cos(phi / 2)); e3 = pt(c3, 0, -1)
    return [('A', p0, m1, e1), ('A', e1, top, e2), ('A', e2, m3, e3)], e3


def arc_points(s, m, e, step=0.02):
    """points along an arc given by start, mid, end"""
    ax, ay, bx, by, cx, cy = s[0], s[1], m[0], m[1], e[0], e[1]
    D = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(D) < 1e-12: return [s, e]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / D
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / D
    r = math.hypot(ax - ux, ay - uy)
    def nrm(a):
        while a <= -math.pi: a += 2 * math.pi
        while a > math.pi: a -= 2 * math.pi
        return a
    a0 = math.atan2(ay - uy, ax - ux); tot = nrm(math.atan2(by - uy, bx - ux) - a0) + nrm(math.atan2(cy - uy, cx - ux) - math.atan2(by - uy, bx - ux))
    k = max(2, int(abs(tot) * r / step))
    return [(ux + r * math.cos(a0 + tot * i / k), uy + r * math.sin(a0 + tot * i / k)) for i in range(k + 1)]
