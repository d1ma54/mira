"""Power 0.8.5: медь 24 В между Q101 и U101 (Net-(Q101-D)) — одна зона с прямыми краями вместо двух наложенных; переходное затвора обходит срезами под 45°.
Запуск: door_085.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; b = pcbnew.LoadBoard(src); N = "Net-(Q101-D)"
PTS = [(31.8, 66.75), (33.4, 66.75), (33.4, 67.5), (35.45, 67.5), (35.45, 68.05), (35.05, 68.45), (35.05, 68.95), (35.95, 69.85), (39, 69.85), (39, 77.29), (32.9, 77.29), (32.9, 69.15), (31.8, 69.15)]
Z = sorted((z for z in b.Zones() if z.GetNetname() == N and not z.GetIsRuleArea()), key=lambda z: z.Outline().Outline(0).PointCount()); assert len(Z) == 2
b.Delete(Z[0]); s = Z[1].Outline(); s.RemoveAllContours(); s.NewOutline(); [s.Append(pcbnew.VECTOR2I(MM(x), MM(y))) for x, y in PTS]; Z[1].HatchBorder()
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
