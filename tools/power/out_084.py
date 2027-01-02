"""Power 0.8.4: медь 24 В за U101 (Net-(D102-K)) по форме руководителя проекта. Точки выровнены: прямые по осям, косые ровно под 45°; потом вся заливка.
Запуск: out_084.py было.kicad_pcb стало.kicad_pcb (рядом с «было» нужны .kicad_pro и .kicad_dru карты с тем же именем, иначе заливка пойдёт без правил)"""
import os
import sys

import pcbnew

src, out = sys.argv[1:]; assert all(os.path.exists(src[:-4] + e) for e in ("_pro", "_dru")), "нет правил рядом с платой"
MM = pcbnew.FromMM; b = pcbnew.LoadBoard(src); N = "Net-(D102-K)"
PTS = [(31.05, 61.9), (27.85, 61.9), (27.85, 59.4), (32.7, 59.4), (32.7, 58.0375), (33.5375, 57.2), (33.5375, 56.6), (38.965, 56.6), (40.79, 54.775), (43.15, 54.775), (43.15, 55.825),
       (41.952, 55.825), (40.352, 57.425), (45.377, 62.45), (45.875, 62.45), (45.875, 64.65), (44.175, 64.65), (44.175, 63.652), (39.048, 58.525), (35.75, 58.525), (35.75, 64.65), (34.05, 64.65), (34.05, 61.5), (31.05, 61.5)]
Z = [z for z in b.Zones() if z.GetNetname() == N and not z.GetIsRuleArea()]; assert len(Z) == 1
s = Z[0].Outline(); s.RemoveAllContours(); s.NewOutline(); [s.Append(pcbnew.VECTOR2I(MM(x), MM(y))) for x, y in PTS]; Z[0].HatchBorder()
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
