#!/usr/bin/env python3
"""r221_clock.py board : series resistor R221 of the 25 MHz oscillator Y201 moved off the U501 pin tips (the microvias of the
LVDS pair D3 stand there) to above the oscillator output pad, pad 2 on the level of the FPGA ball K1 stub;
clock on F: Y201 OUT (pin 3) -> R221 pin 1, R221 pin 2 -> straight west to the stub."""
import sys, pcbnew
sys.path.insert(0, __file__.rsplit('/', 1)[0]); import pairlib as pl
mm = pcbnew.ToMM; MM = pcbnew.FromMM
fn = sys.argv[1]; b = pcbnew.LoadBoard(fn); F = pcbnew.F_Cu
Y = b.FindFootprintByReference('Y201'); o = [p for p in Y.Pads() if p.GetNumber() == '3'][0]; ox, oy = mm(o.GetPosition().x), mm(o.GetPosition().y)
R = b.FindFootprintByReference('R221')
n2 = [p for p in R.Pads() if p.GetNumber() == '2'][0].GetNet(); sx = sy = None
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_VIA_T and t.GetNetCode() == n2.GetNetCode():
        for q in (t.GetStart(), t.GetEnd()):
            if sx is None or mm(q.x) > sx: sx, sy = mm(q.x), mm(q.y)
R.SetPosition(pl.V(ox, sy + 0.32))        # pad 2 on the level of the stub: the line to the FPGA is straight
for rot in (90, -90):
    R.SetOrientationDegrees(rot); P = {p.GetNumber(): p for p in R.Pads() if p.GetNumber()}
    if P['1'].GetPosition().y > P['2'].GetPosition().y: break
y1 = mm(P['1'].GetPosition().y); y2 = mm(P['2'].GetPosition().y)
print('R221 pin1 y %.3f pin2 y %.3f, K1 stub end %.3f %.3f' % (y1, y2, sx, sy))
pl.emit(b, pl.round_path([(ox, oy, 0), (ox, y1, 0)]), F, P['1'].GetNet(), 0.1)
assert abs(y2 - sy) < 1e-3
pl.emit(b, pl.round_path([(ox, y2, 0), (sx, sy, 0)]), F, n2, 0.1)
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(fn); print('saved')
