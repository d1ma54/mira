#!/usr/bin/env python3
"""copper35_0101.py board.kicad_pcb [inner] : 35 um copper on all four layers (user, 01.01.2027), the board stays 1.4 mm; copper areas keep 0.3 mm from everything else (0.25 before; inner layers too with 'inner')."""
import re, sys, pcbnew
f = sys.argv[1]; b = pcbnew.LoadBoard(f)
for z in b.Zones():
    if not z.GetIsRuleArea() and ('inner' in sys.argv or z.IsOnLayer(pcbnew.F_Cu) or z.IsOnLayer(pcbnew.B_Cu)): z.SetLocalClearance(pcbnew.FromMM(.3))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
for l in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu): print(b.GetLayerName(l), 'copper mm2 %.0f' % (sum(z.GetFilledPolysList(l).Area() for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l)) / 1e12), 'pieces', sum(z.GetFilledPolysList(l).OutlineCount() for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l)))
pcbnew.SaveBoard(f, b); s = open(f).read(); i = s.index('(stackup'); j = s.index('(copper_finish', i); t = s[i:j]
if '(thickness 0.07)' in t: assert t.count('(thickness 0.07)') == 4 and t.count('(thickness 0.7)') == 1; t = t.replace('(thickness 0.07)', '(thickness 0.035)').replace('(thickness 0.7)', '(thickness 0.84)')
assert abs(sum(float(x) for x in re.findall(r'\(thickness ([\d.]+)\)', t)) - 1.4) < 1e-6; open(f, 'w').write(s[:i] + t + s[j:])
