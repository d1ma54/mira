#!/usr/bin/env python3
"""pcb_0101.py board.kicad_pcb netlist.xml : C337 (100n 100V) at the input of U303, on the bottom right under its pins, from VIN to its own ground (-18 V). No room on top between C322 and pin 2.
C322 goes up by 0.12 mm: the via of VIN stands beside its pad and beside pin 2, not in them. C104 gets its new value (50 V, same case). Helpers of capfirst_3112.py."""
import os
import sys
import xml.etree.ElementTree as X
T = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'capfirst_3112.py')).read(); exec(T[:T.index('# U101 IN_SYS')])
VIN, N18 = "Net-(U303-VIN)", "Net-(D302-A)"; LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../hardware/libraries/MIRA.pretty'); Y = 59.78
C = {c.get('ref'): c for c in X.parse(sys.argv[2]).getroot().iter('comp')}
def props(f, c):
    f.SetValue(c.findtext('value')); W = {p.get('name'): p.get('value') for p in c.iter('property')}
    for k in ('LCSC', 'MPN'):
        if W.get(k): f.SetField(k, W[k]); f.GetField(k).SetVisible(False)
props(b.FindFootprintByReference('C104'), C['C104'])
c = C['C337']; f = pcbnew.FootprintLoad(LIB, 'C_0603_1608Metric'); f.SetFPID(pcbnew.LIB_ID('MIRA', 'C_0603_1608Metric')); f.SetReference('C337'); b.Add(f); f.SetPosition(P(88.55, Y - .825)); f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM); f.SetOrientationDegrees(90)
sp = c.find('sheetpath'); f.SetPath(pcbnew.KIID_PATH(sp.get('tstamps') + c.findtext('tstamps').split()[0])); f.SetSheetname(sp.get('names')); f.SetSheetfile(next((p.get('value') for p in c.iter('property') if p.get('name') == 'Sheetfile'), '')); props(f, c)
if f.FindPadByNumber('1').GetPosition().y < f.FindPadByNumber('2').GetPosition().y: f.SetOrientationDegrees(270)
f.FindPadByNumber('1').SetNet(net(VIN)); f.FindPadByNumber('2').SetNet(net(N18))
t, like = f.Reference(), b.FindFootprintByReference('R312').Reference(); t.SetTextSize(like.GetTextSize()); t.SetTextThickness(like.GetTextThickness()); t.SetVisible(like.IsVisible()); t.SetLayer(like.GetLayer()); t.SetTextAngleDegrees(90); t.SetPosition(P(87.15, 57.95)); like.SetTextAngleDegrees(90); like.SetPosition(P(87.15, 61.4)); f.Value().SetVisible(False)
q = f.FindPadByNumber('1').GetPosition(); assert abs(q.x - mm(88.55)) < 2000 and abs(q.y - mm(Y)) < 2000, (q.x, q.y)
move('C322', 0, -.12); via(VIN, (87.35, Y)); path(VIN, B, [(87.35, Y), (88.55, Y)], w=.48)
p = pts(VIN, 42); i = p.index((87.45, 59.9)); assert p[i + 1] == (87.1, 59.55); outline(VIN, 42, p[:i] + [(87.75, 59.9), (87.75, 60.15), (86.95, 60.15), (86.95, 59.55)] + p[i + 2:])
p = [z for z in b.Zones() if z.GetNetname() == N18 and z.GetAssignedPriority() == 98 and z.Outline().Outline(0).CPoint(0).x < mm(84)][0].Outline(); p.RemoveAllContours(); p.NewOutline()
for a in ((83.05, 59.45), (85.8, 59.45), (85.8, 56.63), (83.05, 56.63)): p.Append(P(*a))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); pcbnew.SaveBoard(sys.argv[1], b); print('done')
