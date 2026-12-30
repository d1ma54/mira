"""dac.py IN OUT : section 4, from the DAC code to VSET (30.12.2026).
fan: lines at RN201-RN208. Through vias to pads of RN205 with one square step each (was: a hook, a track beside the via centre),
     the steps under RN205 / RN206 one after another in one pattern, DAC_B7 straight down from its pad like its neighbours,
     RN204 0.15 mm to the left and RN205 0.025 mm to the right so that their lines run straight, balls left at right angles instead of 45 degrees.
exact: vias and columns that stood 0.01-0.02 mm beside the axis of their pads. DAC_A1_F, A3_F, A7, A10, B4 and B13 stay 0.02 mm beside it:
     that keeps the distance to the lines of the oscilloscope, SRL_RCK and SLOT_ID2 next to them.
cells: VSET one width 0.2 mm on all layers; the inverting node of U#02 one width 0.1 mm (least capacitance). All 16 channels."""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish')); import lay; from lay import *
b = load(sys.argv[1])
def endpoints(net, q, to, only=None):
    """every via and straight end of the net at q goes to q'"""
    n = 0
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) != net: continue
        if t.Type() == VT:
            if near(P(t.GetPosition()), q, .003): t.SetPosition(V(to)); n += 1
        elif t.Type() != ARC:
            for g, z in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                if near(P(g()), q, .003): z(V(to)); n += 1
    assert n, (net, q); mark(net, q, to)
def redo(net, layer, box, pts, R=.15):
    cut(net, *box, layer); track(net, layer, pts, .1, R)
# --- RN204, RN205
shift('RN204', -.15, 0); shift('RN205', .025, 0)
for n, q, to in (('DAC_B0', (90.975, 46.025), (90.825, 46.025)), ('DAC_B1', (91.375, 46.25), (91.225, 46.25)), ('DAC_B2', (91.775, 46.025), (91.625, 46.025)), ('DAC_B3', (92.175, 46.25), (92.025, 46.25))):
    endpoints(n, q, to)
C = 48.5                                   # the columns are cut at this y and drawn again above it
def column(net, layer, x, top, pts, R=.15):
    """the long vertical piece at x starts at y C; the piece above it is drawn anew"""
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) != net or t.Type() == VT or L(t.GetLayer()) != layer: continue
        q, e = P(t.GetStart()), P(t.GetEnd())
        if max(q[1], e[1]) < C: off(t)
        elif min(q[1], e[1]) < C and max(q[1], e[1]) < 58:
            h = max(q, e, key=lambda v: v[1]); off(t); pts = pts[:-1] + [h]
    track(net, layer, pts, .1, R)
column('DAC_B0', 'In1.Cu', 90.6, 0, [(90.825, 46.025), (90.825, 46.62), (90.6, 46.62), 0], .1)
column('DAC_B1', 'In1.Cu', 91.25, 0, [(91.225, 46.25), 0], 0)
column('DAC_B2', 'In1.Cu', 91.9, 0, [(91.625, 46.025), (91.625, 46.62), (91.9, 46.62), 0], .1)
column('DAC_B3', 'In1.Cu', 92.55, 0, [(92.025, 46.25), (92.55, 46.25), 0], .15)
for n, x in (('DAC_B1_F', 91.225), ('DAC_B3_F', 92.025)): redo(n, 'F.Cu', (90, 43.7, 93, 45.7), [(x, 43.8), (x, 45.575)])
redo('DAC_B2_F', 'F.Cu', (90, 42.9, 93, 45.7), [(91.225, 43.0), (91.625, 43.0), (91.625, 45.575)], .1)
redo('DAC_B0_F', 'F.Cu', (89.9, 42.9, 93, 45.7), [(90.425, 43.0), (90.0, 43.0), (90.0, 44.15), (90.825, 44.15), (90.825, 45.575)], (.15, .4, .4))
column('DAC_A3', 'In6.Cu', 81.1, 0, [(81.85, 46.025), (81.85, 46.5), (81.1, 46.5), 0])
column('DAC_A2', 'In6.Cu', 81.75, 0, [(82.25, 46.25), (82.25, 46.88), (81.75, 46.88), 0])
column('DAC_A1', 'In6.Cu', 82.4, 0, [(82.65, 46.025), (82.65, 47.26), (82.4, 47.26), 0], .12)
column('DAC_A0', 'In6.Cu', 83.05, 0, [(83.05, 46.25), 0], 0)
column('DAC_A6', 'In6.Cu', 83.89, 0, [(84.425, 46.025), (84.425, 46.5), (83.89, 46.5), 0])
column('DAC_A5', 'In6.Cu', 84.27, 0, [(84.825, 46.25), (84.825, 46.88), (84.27, 46.88), 0])
column('DAC_A4', 'In6.Cu', 84.65, 0, [(85.225, 46.025), (85.225, 47.26), (84.65, 47.26), 0])
for n, x, y in (('DAC_A3', 81.825, 46.025), ('DAC_A2', 82.225, 46.25), ('DAC_A1', 82.625, 46.025), ('DAC_A0', 83.025, 46.25)): endpoints(n, (x, y), (x + .025, y))
# --- balls to RN205, RN206
for n, q, to in (('DAC_A3_F', (81.65, 44.55), (81.65, 44.45)),): endpoints(n, q, to)
BX = (81.1, 44.4, 84.2, 45.7)
redo('DAC_A3_F', 'B.Cu', BX, [(81.65, 44.45), (81.65, 44.75), (81.85, 44.75), (81.85, 45.575)], .1)
redo('DAC_A2_F', 'B.Cu', BX, [(82.425, 44.45), (82.425, 44.75), (82.25, 44.75), (82.25, 45.575)], .08)
redo('DAC_A1_F', 'B.Cu', BX, [(83.2, 44.45), (83.2, 44.9), (82.65, 44.9), (82.65, 45.575)])
redo('DAC_A0_F', 'B.Cu', BX, [(84.025, 44.45), (84.025, 45.2), (83.05, 45.2), (83.05, 45.575)])
for n, x in (('DAC_A4_F', 84.825), ('DAC_A6_F', 84.025)): redo(n, 'F.Cu', (83.9, 42.9, 85.3, 45), [(x, 43.0), (x + .4, 43.0), (x + .4, 44.95)], .1)
cut('DAC_B5_F', 88.7, 42.9, 89.3, 44.7, 'F.Cu'); track('DAC_B5_F', 'F.Cu', [(88.825, 43.0), (89.225, 43.0), (89.225, 44.646447)], .1, .1)
# --- columns exactly on the axis of their pads
for n, x, xx, y0, y1 in (('DAC_A9', 101.45, 101.43, 44.43, 53.85), ('DAC_A12', 99.89, 99.87, 44.43, 52.71),
                         ('DAC_B8', 73.76, 73.78, 44.43, 55.37), ('DAC_B10', 73.0, 72.98, 44.43, 56.13), ('DAC_B11', 72.2, 72.22, 44.43, 56.51), ('DAC_B6', 89.0, 88.98, None, 54.61)):
    for y in (y0, y1):
        if y: endpoints(n, (x, y), (xx, y))
cut('DAC_A13', 99, 43.9, 99.6, 52.4, 'In6.Cu', 'B.Cu'); endpoints('DAC_A13', (99.1, 44.0), (99.1, 44.025)); endpoints('DAC_A13', (99.09, 52.33), (99.1, 52.33))
track('DAC_A13', 'B.Cu', [(99.47, 44.025), (99.1, 44.025)], .1); track('DAC_A13', 'In6.Cu', [(99.1, 44.025), (99.1, 52.33)], .1)
B7 = [P(t.GetPosition()) for t in b.GetTracks() if short(t.GetNetname()) == 'DAC_B7' and t.Type() == VT and near(P(t.GetPosition()), (74.2, 54.99), .05)]; assert len(B7) == 1, B7
cut('DAC_B7', 74.1, 43.9, 74.7, 55.1, 'F.Cu', 'In1.Cu') ; endpoints('DAC_B7', (74.6, 44.7), (74.18, 44.73)); endpoints('DAC_B7', B7[0], (74.18, B7[0][1]))
track('DAC_B7', 'F.Cu', [(74.18, 44.025), (74.18, 44.73)], .1); track('DAC_B7', 'In1.Cu', [(74.18, 44.73), (74.18, B7[0][1])], .1)
# short crumbs of the old slanted stubs inside the pads
for t in list(b.GetTracks()):
    if t.Type() not in (VT, ARC) and short(t.GetNetname()).startswith('DAC_') and t.GetLength() < 21000: off(t)
# --- 16 cells: one width per line
n = 0
for u in range(7, 23):
    f = fp(f'U{u}02'); net = {p.GetNumber(): p.GetNetname() for p in f.Pads()}
    for t in b.GetTracks():
        w = 200000 if t.GetNetname() == net['1'] else 100000 if t.GetNetname() == net['4'] else 0
        if w and t.Type() != VT and t.GetWidth() != w: t.SetWidth(w); n += 1; mark(t.GetNetname(), P(t.GetStart()), P(t.GetEnd()))
print('widths', n)
done(sys.argv[2])
