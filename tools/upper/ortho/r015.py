"""r015.py IN OUT : R123 and R133, 0.22 ohm between the +-15 V regulators and the ceramics of the channels (30.12.2026).
+15 V: R123 stands between C154 and C153 where D105 had its cathode; D105 turns round and slides 3.2 mm to the left with its ground via, its cathode straight under the output of U106.
-15 V: R133 stands between C164 and C163, nothing moves."""
import sys, os, re; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, '../finish')); import lay; from lay import *
b = load(sys.argv[1]); sch = open(os.path.join(H, '../../../hardware/AFE/power.kicad_sch')).read(); LIB = os.path.join(H, '../../../hardware/libraries/MIRA.pretty')
RP, RN = 'Net-(D105-K)', 'Net-(U107-VOUT)'
for n in (RP, RN): b.Add(pcbnew.NETINFO_ITEM(b, n))
def renet(old, new, x0, y0, x1, y1, lay_):
    I = lambda q: x0 <= q[0] <= x1 and y0 <= q[1] <= y1
    for t in b.GetTracks():
        if t.GetNetname() == old and L(t.GetLayer()) == lay_ and I(P(t.GetStart())) and I(P(t.GetEnd())): mark(old, P(t.GetStart()), P(t.GetEnd())); t.SetNet(netof(new)); mark(new, P(t.GetStart()), P(t.GetEnd()))
def new(ref, near_, nets):
    o = fp(near_); n = pcbnew.FootprintLoad(LIB, 'R_0402_1005Metric'); n.SetFPID(pcbnew.LIB_ID('MIRA', 'R_0402_1005Metric')); n.SetReference(ref); n.SetValue('0.22R 1%')
    i = sch.index(f'"Reference" "{ref}"'); path = o.GetPath().AsString().split('/'); path[-1] = re.findall(r'\(dnp no\)\s*\(uuid "([^"]+)"\)', sch[:i])[-1]
    n.SetPath(pcbnew.KIID_PATH('/'.join(path))); n.SetSheetname(o.GetSheetname()); n.SetSheetfile(o.GetSheetfile()); n.SetAttributes(o.GetAttributes()); b.Add(n); n.SetPosition(o.GetPosition())
    if o.IsFlipped(): n.Flip(o.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for p in n.Pads(): p.SetNet(netof(nets[p.GetNumber()]))
    n.SetField('LCSC', 'C705470'); n.GetField('LCSC').SetVisible(False); n.Reference().SetVisible(o.Reference().IsVisible()); n.Value().SetVisible(o.Value().IsVisible()); n.Reference().SetTextSize(o.Reference().GetTextSize()); n.Reference().SetTextThickness(o.Reference().GetTextThickness())
def pads(net, *names):
    for q in names:
        r, k = q.split('.')
        for p in fp(r).Pads():
            if p.GetNumber() == k: p.SetNet(netof(net))
# ---- +15 V, front
cut('+15V', 150.2, 37.5, 152.7, 42.7, 'F.Cu')
renet('+15V', RP, 142, 27, 151, 40, 'F.Cu'); pads(RP, 'U106.2', 'R120.1', 'R122.1', 'C154.1', 'D105.1')
for z in b.Zones():
    if not z.IsTeardropArea() and z.GetNetname() == '+15V' and z.GetFirstLayer() == pcbnew.F_Cu: z.SetNet(netof(RP)); z.SetZoneName('+15V regulator tab')
new('R123', 'R122', {'1': RP, '2': '+15V'}); put('R123', '1', (152.6, 37.63), 'D'); novia('GND', (149.3, 40.15)); put('D105', '1', (146.1, 40.15), 'R'); fvia('GND', at('D105.2'))
track(RP, 'F.Cu', ['C154.1', 'R123.1'], .43); track('+15V', 'F.Cu', ['R123.2', 'C153.1'], .43); track(RP, 'F.Cu', [(146.1, 37.63), 'D105.1'], .64)
# ---- -15 V, back
cut('-15V', 143.6, 40.8, 144.3, 44.3, 'B.Cu'); cut('-15V', 144.2, 44.1, 145.4, 44.3, 'B.Cu')
renet('-15V', RN, 142, 37, 145, 40.9, 'B.Cu'); pads(RN, 'U107.3', 'R130.1', 'C164.1')
new('R133', 'R132', {'1': RN, '2': '-15V'}); put('R133', '2', (143.655, 44.18), 'U')
track(RN, 'B.Cu', ['C164.1', 'R133.1'], .43); track('-15V', 'B.Cu', ['R133.2', 'C163.1'], .43)
done(sys.argv[2])
