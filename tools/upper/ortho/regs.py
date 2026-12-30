"""regs.py IN OUT : section 3, the registers U220-U235 and their lines (30.12.2026). The same in all 16 cells:
fan: RNG1-3, BLEED, CONN and the FAST_A line next to them leave the pads straight down, one square step each, one after another, then six straight columns;
     CONN passes 0.5 mm closer to the pads.
gnd: a ground via next to pin 8 (was: 5 mm of 0.1 mm track to the nearest one).
nodes: pieces that were off the vertical or horizontal by hundredths, and microvias beside the middle of their pads.
Local x is counted from the middle of the register towards pin 16 / pin 1 (mirrored on the front side)."""
import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish')); import lay; from lay import *
b = load(sys.argv[1]); U = [f'U{220 + n}' for n in range(16)]
def cell(u): f = fp(u); s = 1 if f.IsFlipped() else -1; X = f.GetPosition().x / 1e6; return X, s, ('In6.Cu', 'B.Cu') if s > 0 else ('In1.Cu', 'F.Cu')
FAN = {'RNG3': ([(.25, 49.767), (.25, 51.8), (.25, 65.5)], ()),
       'RNG2': ([(-.25, 49.767), (-.25, 50.9), (-.25, 52.2), (-.05, 52.2), (-.05, 65.5)], (0, .1, .1)),
       'RNG1': ([(-.75, 49.767), (-.75, 51.8), (-.75, 52.5), (-.35, 52.5), (-.35, 65.5)], (0, .15, .15)),
       'BLEED': ([(-1.25, 49.767), (-1.25, 50.13), (-1.13, 50.25), (-1.13, 52.8), (-.65, 52.8), (-.65, 65.5)], (.1, .1, .15, .15)),
       'CONN': ([(.75, 49.767), (.75, 49.35), (-1.655, 49.35), (-1.655, 50.22), (-1.43, 50.445), (-1.43, 53.1), (-.95, 53.1), (-.95, 65.5)], (.2, .2, .1, .1, .15, .15)),
       'FAST': ([(-1.835, 50.9), (-1.835, 53.4), (-1.4, 53.4), (-1.4, 65.5)], (.15, .15))}
def fan(n):
    X, s, (inn, own) = cell(U[n]); G = lambda q: (X + s * q[0], q[1]); I = lambda q, x0, y0, x1, y1: x0 <= (q[0] - X) * s <= x1 and y0 <= q[1] <= y1
    fast = [t for t in b.GetTracks() if t.Type() == VT and near(P(t.GetPosition()), G((-1.835, 50.9)))]; assert len(fast) == 1; name = {'FAST': short(fast[0].GetNetname()), 'CONN': f'CONN{n}', 'BLEED': f'BLEED{n}', **{f'RNG{k}': f'RNG{k}_{n}' for k in (1, 2, 3)}}
    for t in list(b.GetTracks()):
        q, e = P(t.GetStart()), P(t.GetEnd()); m = short(t.GetNetname())
        if t.Type() != VT and m in name.values() and L(t.GetLayer()) == inn and I(q, -2, 48, 1.7, 73.2) and I(e, -2, 48, 1.7, 73.2):
            if max(q[1], e[1]) < 65: off(t)
            elif min(q[1], e[1]) < 65: h = max(q, e, key=lambda v: v[1]); c = (h[0], 65.5); t.SetStart(V(c)); t.SetEnd(V(h)); mark(m, c)
    for k, (pts, R) in FAN.items(): track(name[k], inn, [G(q) for q in pts], .1, R)
# --- nodes
def layers(t): return ('F.Cu', 'In1.Cu', 'In6.Cu', 'B.Cu') if t.Type() == VT and t.GetViaType() == pcbnew.VIATYPE_THROUGH else (('F.Cu', 'In1.Cu') if t.IsOnLayer(pcbnew.F_Cu) else ('In6.Cu', 'B.Cu')) if t.Type() == VT else (L(t.GetLayer()),)
def move(net, q, to):
    """everything of the net that ends at q ends at to"""
    n = 0
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) != net: continue
        if t.Type() == VT:
            if near(P(t.GetPosition()), q, .003): t.SetPosition(V(to)); n += 1
        elif t.Type() == ARC:
            c, m, e = P(t.GetStart()), P(t.GetMid()), P(t.GetEnd()); h = [near(c, q, .003), near(e, q, .003)]
            assert not any(h) or math.dist(q, to) < .03, ('arc', net, q)
            if any(h): d = (to[0] - q[0], to[1] - q[1]); t.SetMid(V((m[0] + d[0] / 2, m[1] + d[1] / 2))); t.SetStart(V(to) if h[0] else V(c)); t.SetEnd(V(to) if h[1] else V(e)); n += 1
        else:
            for g, z in ((t.GetStart(), t.SetStart), (t.GetEnd(), t.SetEnd)):
                if near(P(g), q, .003): z(V(to)); n += 1
    assert n, (net, q); mark(net, q, to)
def slants(nets):
    out = []
    for t in b.GetTracks():
        if t.Type() in (VT, ARC) or short(t.GetNetname()) not in nets: continue
        q, e = P(t.GetStart()), P(t.GetEnd()); dx, dy = abs(q[0] - e[0]), abs(q[1] - e[1])
        if .0015 < min(dx, dy) < .06: out.append((short(t.GetNetname()), L(t.GetLayer()), tuple(round(v, 3) for v in q + e)))
    return out
def dead(nets):
    """crumbs: a piece shorter than 0.05 mm with a free end, a piece wholly inside a pad that has a via in the middle, stubs of the ground vias at y 47.35"""
    ALL = {}
    for t in b.GetTracks(): ALL.setdefault(short(t.GetNetname()), []).append(t)
    for t in list(b.GetTracks()):
        m = short(t.GetNetname()); q, e = P(t.GetStart()), P(t.GetEnd())
        if t.Type() in (VT, ARC): continue
        if m == 'GND' and abs(q[0] - e[0]) < .001 and {round(q[1], 2), round(e[1], 2)} == {47.35, 47.7}: off(t); continue
        if m not in nets: continue
        o = [x for x in ALL[m] if x.m_Uuid.AsString() != t.m_Uuid.AsString() and (x.Type() == VT and set(layers(x)) & set(layers(t)) or x.Type() != VT and x.GetLayer() == t.GetLayer())]
        used = [any(near(v, P(g), .004) for x in o for g in (x.GetStart(), x.GetEnd())) for v in (q, e)]
        if math.dist(q, e) < .05 and not all(used): off(t); continue
        if math.dist(q, e) > .5 or all(used): continue
        for p in b.GetPads():
            if short(p.GetNetname()) == m and p.IsOnLayer(t.GetLayer()) and p.HitTest(t.GetStart()) and p.HitTest(t.GetEnd()): off(t); break
def moves():
    for net, q, to in MOVE: move(net, q, to)
    # SA_SYNC, SA_PDWN: the way straight from the middle of the pad; a microvia that led nowhere goes
    c = at('U222.1'); wipe('SA_SYNC', c[0] - .01, 48.82, 60.01, 48.86, ('B.Cu', 'In6.Cu'), vias=False); novia('SA_SYNC', c); track('SA_SYNC', 'B.Cu', [c, (60, c[1]), (60, 48.85)], .1)
    c = at('U230.1'); wipe('SA_PDWN', c[0] - .02, 44.3, c[0] + .03, 48.9, ('In1.Cu', 'F.Cu'), vias=False); track('SA_PDWN', 'In1.Cu', [c, (c[0], 44.35), (66.45, 44.35)], .1)
    # clear line, U225: one vertical above the pin, the branch to U226 leaves it straight (was: two verticals joined in a knot)
    c = at('U225.13'); wipe('SRR_CLR_N', 105.4, 41.2, 107.1, 44.6, ('B.Cu',), vias=False); wipe('SRR_CLR_N', 100.7, 41.2, 105.6, 41.35, ('B.Cu',), vias=False); move('SRR_CLR_N', (105.8, 44.5), (c[0], 44.53))
    track('SRR_CLR_N', 'B.Cu', [(100.75, 41.3), (c[0], 41.3), (c[0], 44.53)], .1, .4); track('SRR_CLR_N', 'B.Cu', [(107.075, 42.65), (c[0], 42.65)], .1)
    for d in (-1, 1): track('SRR_CLR_N', 'B.Cu', [(c[0], 42.65 + d * .25), (c[0], 42.65), (c[0] + .25, 42.65)], .1, .25)
    # latch line: vias above the pins of U228, U229, U223, U226
    for x, c in ((36.425, at('U228.12')), (52.425, at('U229.12'))):
        wipe('SRL_RCK', x - .3, 45.9, x + .3, 46.3, ('B.Cu',), vias=False); wipe('SRL_RCK', c[0] - .01, 47.3, x + .01, 47.41, ('F.Cu',), vias=False); move('SRL_RCK', (x, 47.35), c); move('SRL_RCK', (x, 45.96), (c[0], 45.96)); move('SRL_RCK', (x, 46.25), (c[0], 46.25)); tee('SRL_RCK', 'B.Cu', c[0], 45.96, 46.25, .25)
    for net, x, y, X2, u, R in (('SRL_RCK', 73.175, 45.95, 80.25, 'U223.12', .15), ('SRR_RCK', 121.175, 45.85, 133.375, 'U226.12', .25)):
        c = at(u); wipe(net, x - .05, y - .05, X2 + .01, 46.26, ('B.Cu',), vias=False); move(net, (x, 46.25), (c[0], 46.25)); track(net, 'B.Cu', [(X2, y), (c[0], y), (c[0], 46.25)], .1, R)
    n = 0
    for net in ('SRL_SCK', 'SRR_SCK'):
        for q in {P(g) for t in b.GetTracks() if short(t.GetNetname()) == net and t.Type() != ARC for g in (t.GetStart(), t.GetEnd())}:
            if abs(q[1] - 45.49) < .001: move(net, q, (q[0], 45.5)); n += 1
    # PA_RESET: straight down into the middle of pad 2 of U222
    c = at('U222.2'); wipe('PA_RESET', 57.7, 42.9, 58.9, 49.8, ('In6.Cu', 'B.Cu'), vias=False)
    novia('PA_RESET', (58.8, 49.3)); micro('PA_RESET', c); track('PA_RESET', 'In6.Cu', [(57.8, 42.95), (c[0], 42.95), c], .1, .8)
    # clear line, U220: the through via above its pin
    c = at('U220.13'); wipe('SRL_CLR_N', 25.7, 43.7, 26.6, 45, ('F.Cu',), vias=False); move('SRL_CLR_N', (25.75, 43.75), (c[0], 43.75)); track('SRL_CLR_N', 'F.Cu', [(c[0], 43.75), (c[0], 44.95), (26.55, 44.95)], .1, .775)
    # clear line, U233
    c = at('U233.13'); wipe('SRR_CLR_N', 115.1, 43.1, 116, 44.6, ('B.Cu',), vias=False); wipe('SRR_CLR_N', 115.8, 44.4, 116, 47.5, ('In1.Cu',), vias=False)
    move('SRR_CLR_N', (115.95, 44.5), (c[0], 44.5)); move('SRR_CLR_N', (115.925, 46.25), (c[0], 46.25)); track('SRR_CLR_N', 'In1.Cu', [(c[0], 44.5), (c[0], 46.25), c], .1); track('SRR_CLR_N', 'B.Cu', [(115.125, 43.15), (115.125, 43.7), (c[0], 43.7), (c[0], 44.5)], .1, (.19, .35))
    # clear line, U224
    c = at('U224.13'); wipe('SRR_CLR_N', 89.7, 44.3, 90.5, 47.5, ('In6.Cu',), vias=False); wipe('SRR_CLR_N', 89.7, 45.9, 90, 46.3, ('B.Cu',), vias=False)
    novia('SRR_CLR_N', (89.825, 46.25)); micro('SRR_CLR_N', (c[0], 46.25)); track('SRR_CLR_N', 'In6.Cu', [(90.45, 44.35), (90.45, 44.65), (c[0], 44.65), (c[0], 46.25), c], .1, (.3, .3)); track('SRR_CLR_N', 'B.Cu', [(89.975, 45.95), (c[0], 45.95), (c[0], 46.25)], .1, .15)
    # latch line, U231: the loop above the pin becomes one T and one via above the pin
    c = at('U231.12'); wipe('SRL_RCK', 83.55, 45.5, 84.4, 47.45, ('F.Cu', 'In1.Cu'), vias=True); wipe('SRL_RCK', 80.2, 45.9, 83.7, 46, ('F.Cu',), vias=False); micro('SRL_RCK', c, top=True); micro('SRL_RCK', (c[0], 46.1), top=True)
    track('SRL_RCK', 'In1.Cu', [(c[0], 46.1), c], .1); track('SRL_RCK', 'F.Cu', [(80.25, 45.95), (83.6, 45.95), (c[0], 45.95), (c[0], 46.1)], .1, (0, .12)); track('SRL_RCK', 'F.Cu', [(83.6, 45.55), (83.6, 45.95)], .1)
    for d in (-1, 1): track('SRL_RCK', 'F.Cu', [(83.6, 45.75), (83.6, 45.95), (83.6 + d * .2, 45.95)], .1, .2)
def ground():
    """a ground via for pin 8 of every register, one for the two neighbours that stand back to back, as near as the lines of all layers let it stand; the way to it is straight"""
    T = []; Q = []
    for t in b.GetTracks():
        q, e = P(t.GetStart()), P(t.GetEnd())
        if max(q[1], e[1]) < 46 or min(q[1], e[1]) > 52.5: continue
        if t.Type() == ARC: 
            c = P(t.GetCenter()); r = math.dist(c, q); a0 = math.atan2(q[1] - c[1], q[0] - c[0]); d = t.GetAngle().AsRadians(); Z = [(c[0] + r * math.cos(a0 + d * i / 12), c[1] + r * math.sin(a0 + d * i / 12)) for i in range(13)]; assert math.dist(Z[-1], e) < .02
            [T.append((*x, *y, t.GetWidth() / 2e6, layers(t), short(t.GetNetname()), False)) for x, y in zip(Z, Z[1:])]; continue
        T.append((*q, *e, (t.GetWidth(pcbnew.F_Cu if t.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu) if t.Type() == VT else t.GetWidth()) / 2e6, layers(t), short(t.GetNetname()), t.Type() == VT))
    for p in b.GetPads():
        x = p.GetBoundingBox(); w = (x.GetLeft() / 1e6, x.GetTop() / 1e6, x.GetRight() / 1e6, x.GetBottom() / 1e6)
        if p.GetNumber() and w[3] > 46 and w[1] < 52.5: Q.append((*w, tuple(l for l in ('F.Cu', 'B.Cu') if p.IsOnLayer(b.GetLayerID(l))), short(p.GetNetname())))
    def seg(p, a, c): vx, vy = c[0] - a[0], c[1] - a[1]; k = vx * vx + vy * vy; u = 0 if k == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / k)); return math.hypot(p[0] - a[0] - u * vx, p[1] - a[1] - u * vy)
    def free(p, r, lay=None):
        for x0, y0, x1, y1, w, ls, n, via in TT:
            if n == 'GND' and not (via and lay in (None, 'cap')): continue
            if lay not in (None, 'cap') and lay not in ls: continue
            if seg(p, (x0, y0), (x1, y1)) - w - r < (.2 if n != 'GND' else .05): return False
        for x0, y0, x1, y1, ls, n in QQ:
            if lay not in (None, 'cap') and lay not in ls or lay and n == 'GND': continue
            if math.hypot(max(x0 - p[0], 0, p[0] - x1), max(y0 - p[1], 0, p[1] - y1)) - r < (.2 if n != 'GND' else 0): return False
        return True
    def cap(u):
        X, s, (inn, own) = cell(u); q = next(q for q in Q if q[5] == 'GND' and own in q[4] and abs((q[1] + q[3]) / 2 - 47.38) < .03 and -3 < ((q[0] + q[2]) / 2 - X) * s < -2); return round(((q[0] + q[2]) / 2 - X) * s, 4)
    def way(u, x, y):
        """length from pin 8 to a via at x, y and the straight piece to draw"""
        X, s, (inn, own) = cell(u); l = (x - X) * s; col = -2.375 if y > 48.2 else cap(u)
        if abs(y - 48.83) < .001: return (abs(l) - 2.1, (l if l > -2.375 else -2.375, l)) if l < -2.374 else None
        if y == 47.38 or y > 48.2: return .69 + abs(y - 48.83) + abs(l - col), (col, l)
        return None
    pairs = [('U220',), ('U235',)] + [(f'U{221 + k}', f'U{228 + k}') for k in range(7)]
    for g in pairs:
        C = []; x0 = min(cell(u)[0] + cell(u)[1] * -2.375 for u in g); x1 = max(cell(u)[0] + cell(u)[1] * -2.375 for u in g)
        TT = [t for t in T if max(t[0], t[2]) > x0 - 3 and min(t[0], t[2]) < x1 + 3]; QQ = [q for q in Q if q[2] > x0 - 3 and q[0] < x1 + 3]
        pads = [cell(u)[0] + cell(u)[1] * cap(u) for u in g]
        for y in [47.38] + [round(48.33 + .025 * k, 3) for k in range(95)]:
            xs = pads if y == 47.38 else [x0 - 1 + .025 * k for k in range(int((x1 - x0 + 2) / .025) + 1)] + [x0, x1]
            for x in xs:
                w = [way(u, x, y) for u in g]
                if all(w): C.append((round(sum(v[0] for v in w) + .1 * sum(abs(v[1][0] - v[1][1]) > .001 for v in w), 3), x, y, w))
        for cost, x, y, w in sorted(C):
            ok = free((x, y), .2, 'cap' if y == 47.38 else None)
            for u, v in zip(g, w):
                X, s, (inn, own) = cell(u); ok = ok and all(free((X + s * (v[1][0] + (v[1][1] - v[1][0]) * i / 12), y), .05, own) for i in range(13))
            if ok: break
        else: print('NO ground via', g); continue
        fvia('GND', (x, y), .4); print(*g, 'ground via', round(x, 3), y, 'way', [round(v[0], 2) for v in w])
        for u, v in zip(g, w):
            X, s, (inn, own) = cell(u)
            if abs(v[1][0] - v[1][1]) < .001: continue
            a = (X + s * v[1][0], y); track('GND', own, [a, (x, y)], .1); e = math.copysign(1, x - a[0]); R = min(.25, abs(x - a[0]) - .2)
            if R > .09 and y > 47.4: [track('GND', own, [(a[0], y + d * R), a, (a[0] + e * R, y)], .1, R) for d in (-1, 1)]
def tee(net, lay, x, y0, y1, R):
    wipe(net, x - .3, min(y0, y1) - .01, x + .3, max(y0, y1) + .01, (lay,), vias=False); track(net, lay, [(x, y0), (x, y1)], .1)
    for d in (-1, 1): track(net, lay, [(x, y0 if abs(y0 - y1) <= R + 1e-6 else y1 + math.copysign(R, y0 - y1)), (x, y1), (x + d * R, y1)], .1, R)
MOVE = [('SRR_RCK', (148.4, 46.15), (148.375, 46.15)), ('SRR_RCK', (148.375, 47.1), (148.375, 47.392)), ('SRR_RCK', (117.85, 44.65), (117.825, 44.65)), ('SRL_RCK', (41.375, 46.25), (41.275, 46.25)), ('SRL_CLR_N', (69.35, 42.95), (69.325, 42.95)), ('SRL_RCK', (57.375, 46.25), (57.275, 46.25)), ('SRR_RCK', (105.225, 46.25), (105.275, 46.25)), ('SRR_RCK', (105.225, 47.343), (105.275, 47.392))]
if __name__ == '__main__':
    for n in range(16): fan(n)
    moves()
    N = {short(p.GetNetname()) for u in U for p in fp(u).Pads()} - {'GND', '+3V3', ''}
    PADS = [(short(p.GetNetname()), P(p.GetPosition())) for p in b.GetPads() if short(p.GetNetname()) in N]
    for net in N:   # a via within 0.06 mm of the middle of its register pad stands in the middle
        for t in list(b.GetTracks()):
            if t.Type() == VT and short(t.GetNetname()) == net:
                q = P(t.GetPosition())
                for m, c in PADS:
                    if m == net and .0005 < math.dist(q, c) < .06: move(net, q, c); break
    SET = {(m, c) for m, c in PADS}; fixed = lambda net, q: any(m == net and near(q, c, .003) for m, c in SET)
    for turn in range(5):
        for net, l, (x0, y0, x1, y1) in slants(N):
            A, B = (x0, y0), (x1, y1)
            if fixed(net, A) == fixed(net, B): continue
            keep, go = (A, B) if fixed(net, A) else (B, A); to = (keep[0], go[1]) if abs(x0 - x1) < abs(y0 - y1) else (go[0], keep[1])
            try: move(net, go, to); SET.add((net, to))
            except AssertionError as e: print('left', e)
    dead(N); ground()
    for s in slants(N): print('slant', s)
    for t in b.GetTracks():
        if short(t.GetNetname()) in N and t.Type() not in (VT, ARC) and math.dist(P(t.GetStart()), P(t.GetEnd())) < .16 and not short(t.GetNetname())[:3] in ('RNG', 'CON', 'BLE'): print('tiny', short(t.GetNetname()), L(t.GetLayer()), P(t.GetStart()), P(t.GetEnd()))
    done(sys.argv[2])
