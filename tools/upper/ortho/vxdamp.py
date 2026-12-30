"""vxdamp.py IN OUT : oscilloscope, damper of the 0.8313 V line (31.12.2026).
The line feeds the + input of eight TPH2502 over 63 mm (half A) and 82 mm (half B); its only capacitor stood at the buffer. Such an input takes energy from nothing but gives it back above 100 MHz,
so the line could ring by itself at 200-250 MHz (hardware/sim, check of the VX line). R#98 49.9 Ohm + C#98 100 nF at the far end take that energy.
R498, C498 on the front at the via (75.75, 47.5), R598, C598 on the back at the via (97.85, 47.55); one straight track each, ground at C270 and at the ground track of U232."""
import sys, os, re; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '../finish')); import lay; from lay import *
b = load(sys.argv[1]); sch = open(os.path.join(H, '../../../hardware/AFE/scope_adc.kicad_sch')).read(); LIB = os.path.join(H, '../../../hardware/libraries/MIRA.pretty')
name = {str(k): x for k, x in b.GetNetInfo().NetsByName().items()}
def new(ref, twin, nets):
    """a part like `twin`, with the path of its own symbol"""
    o = fp(twin); lib = o.GetFPID().GetLibItemName().wx_str(); n = pcbnew.FootprintLoad(LIB, lib); n.SetFPID(pcbnew.LIB_ID('MIRA', lib)); n.SetReference(ref); n.SetValue(o.GetValue())
    i = sch.index(f'(reference "{ref}")'); path = o.GetPath().AsString().split('/'); path[-1] = re.findall(r'\(dnp no\)\s*\(uuid "([^"]+)"\)', sch[:i])[-1]
    n.SetPath(pcbnew.KIID_PATH('/'.join(path))); n.SetSheetname(o.GetSheetname()); n.SetSheetfile(o.GetSheetfile()); n.SetAttributes(o.GetAttributes()); b.Add(n); n.SetPosition(o.GetPosition())
    if ref[1] == '5': n.Flip(o.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for p in n.Pads():
        if p.GetNumber(): p.SetNet(nets[p.GetNumber()])
    n.SetField('LCSC', o.GetFieldText('LCSC')); n.GetField('LCSC').SetVisible(False); n.Reference().SetVisible(o.Reference().IsVisible()); n.Value().SetVisible(o.Value().IsVisible()); n.Reference().SetTextSize(o.Reference().GetTextSize()); n.Reference().SetTextThickness(o.Reference().GetTextThickness())
def stand(ref, one, two):
    """pin 1 at `one`, pin 2 towards `two`"""
    f = fp(ref)
    for a in (0, 90, 180, 270):
        f.SetOrientationDegrees(a); f.SetPosition(V((0, 0))); q = {p.GetNumber(): P(p.GetPosition()) for p in f.Pads() if p.GetNumber()}
        if q['1'][0] * (one[0] - two[0]) > .1: f.SetPosition(V((one[0] - q['1'][0], one[1] - q['1'][1]))); marks(f); return
for h, u, line, r1, r2, c1, c2, gnd, l in (('4', 'U403', (75.75, 47.5), 75.0, 74.36, 73.6, 72.96, (70.5, 47.5), 'F.Cu'), ('5', 'U503', (97.85, 47.55), 98.6, 99.24, 100.0, 100.64, (103.15, 47.55), 'B.Cu')):
    vx, mid = f'Net-({u}A-+)', f'Net-(C{h}98-Pad1)'; b.Add(pcbnew.NETINFO_ITEM(b, mid)); y = line[1]
    new(f'R{h}98', f'R{h}97', {'1': name[vx], '2': netof(mid)}); new(f'C{h}98', f'C{h}96', {'1': netof(mid), '2': name['GND']})
    stand(f'R{h}98', (r1, y), (r2, y)); stand(f'C{h}98', (c1, y), (c2, y)); print([(r, at(r)) for r in (f'R{h}98.1', f'R{h}98.2', f'C{h}98.1', f'C{h}98.2')])
    track(vx, l, [line, f'R{h}98.1'], .16); track(mid, l, [f'R{h}98.2', f'C{h}98.1'], .16); track('GND', l, [f'C{h}98.2', gnd], .16)
done(sys.argv[2])
