"""c25.py IN OUT : C#25, 0.5 pF across R#12, in all 16 channels (30.12.2026). Without it the amplifier U#03 oscillates while the line is disconnected.
C#25 stands below R#12, which stays where it is: SENSE goes straight from pad to pad (0.94 mm); F leaves its bar beside U#06 and goes down to the other pad,
next to pin 4 of U#06, which carries the same voltage. Beside R#12 there is no room: I_SLOW of the neighbour channel runs 0.55 mm away.
Moved out of the way: the through vias of I_SLOW9, 11, 14 (3.5 mm down, still on the way to C#08) and ARM_OK in channel 3.
Local x is counted from the middle of R#12 towards U#06."""
import sys, os, re; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../finish')); import lay; from lay import *
b = load(sys.argv[1]); full = [None]; _n = lay.netof; lay.netof = lambda n: full[0] and b.FindNet(full[0]) or _n(n)
sch = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../hardware/AFE/channel.kicad_sch')).read()
i = sch.index('"Reference" "C#25"'); UID = re.findall(r'\(dnp no\)\s*\(uuid "([^"]+)"\)', sch[:i])[-1]
LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../hardware/libraries/MIRA.pretty')
def net(ref, n): return next(p.GetNetname() for p in fp(ref).Pads() if p.GetNumber() == n)
def new(u, x, y):
    o = fp(f'C{u}07'); n = pcbnew.FootprintLoad(LIB, 'C_0402_1005Metric'); n.SetFPID(o.GetFPID()); n.SetReference(f'C{u}25'); n.SetValue(o.GetValue())
    path = o.GetPath().AsString().split('/'); path[-1] = UID; n.SetPath(pcbnew.KIID_PATH('/'.join(path))); n.SetSheetname(o.GetSheetname()); n.SetSheetfile(o.GetSheetfile()); n.SetAttributes(o.GetAttributes()); b.Add(n); n.SetPosition(V((x, y)))
    if o.IsFlipped(): n.Flip(V((x, y)), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for p in n.Pads(): p.SetNet(b.FindNet(net(f'R{u}12', p.GetNumber())))
    for q in o.GetFields():
        if q.GetName() not in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description') and not n.HasField(q.GetName()): n.SetField(q.GetName(), q.GetText()); n.GetField(q.GetName()).SetVisible(False)
    n.Reference().SetVisible(o.Reference().IsVisible()); n.Value().SetVisible(o.Value().IsVisible()); n.Reference().SetTextSize(o.Reference().GetTextSize()); n.Reference().SetTextThickness(o.Reference().GetTextThickness()); marks(n)
for u in range(7, 23):
    r = fp(f'R{u}12'); X, Y = P(r.GetPosition()); s = 1 if P(fp(f'U{u}06').GetPosition())[0] < X else -1; own = 'B.Cu' if r.IsFlipped() else 'F.Cu'; G = lambda x, y: (X - s * x, y)
    new(u, X, Y + 1.96); put(f'C{u}25', '1', (X, 76.64), 'D'); T = lambda k, w, R, *q: track(full[0], own, [G(*v) for v in q], w, R)
    full[0] = net(f'R{u}12', '1'); T('SENSE', .1, 0, (0, 75.70), (0, 76.64)); c = at(f'C{u}25.2')
    full[0] = net(f'R{u}12', '2'); x = .765; T('F', .2, .3, (x, 74.68), (x, c[1]), (0, c[1]))
    for d in (-.3, .3): T('F', .2, .3, (x + d, 74.68), (x, 74.68), (x, 74.98))
    full[0] = None
# I_SLOW of channels 9, 11, 14: the through via 3.5 mm down
for net_, u in (('I_SLOW9', 16), ('I_SLOW11', 18), ('I_SLOW14', 21)):
    x, y = at(f'R{u}18.2'); vx = round(x - 1.065, 3)
    for t in list(b.GetTracks()):
        if short(t.GetNetname()) == net_:
            p, e = P(t.GetStart()), P(t.GetEnd())
            if t.Type() == VT and near(p, (vx, 76.0), .02): off(t)
            elif t.Type() != VT and L(t.GetLayer()) == 'F.Cu' and abs(p[1] - 76) < .03 and abs(e[1] - 76) < .03: off(t)
    track(net_, 'F.Cu', [(x, 79.5), (vx, 79.5)], .12); fvia(net_, (vx, 79.5), .4); track(net_, 'In4.Cu', [(vx, 79.5), (vx, 76.0)], .12)
    for d in (-1, 1): track(net_, 'F.Cu', [(x, 79.5 + d * .2), (x, 79.5), (x - .2, 79.5)], .12, .2)
# ARM_OK in channel 3: the via 1.8 mm down, straight to the bottom of the card
n = 'ARM_OK'; novia(n, (85.45, 76.9)); cut(n, 85.2, 69.6, 86.05, 77, 'In4.Cu'); cut(n, 82.9, 76.8, 85.5, 83.8, 'B.Cu')
track(n, 'In4.Cu', [(86.0, 69.7), (85.5, 69.7), (85.5, 78.7)], .09, .35); fvia(n, (85.5, 78.7), .4); track(n, 'B.Cu', [(85.5, 78.7), (85.5, 83.75), (82.95, 83.75)], .09, .8)
done(sys.argv[2])
