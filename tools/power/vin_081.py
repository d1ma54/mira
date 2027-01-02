"""Power 0.8.1: медь входных 24 В (Net-(D101-A1)) заново, больше ничего.
Одна прямая полоса вдоль контактов, одинаковая сверху и снизу, без разрыва; от неё прямые отводы к деталям. К R101 (делитель, микроамперы) — дорожка вместо заливки.
Запуск: python3 vin_081.py было.kicad_pcb стало.kicad_pcb. Писать в пустую папку и копировать только плату: при сохранении pcbnew переписывает .kicad_pro рядом"""
import sys

import pcbnew

N = "Net-(D101-A1)"; MM = pcbnew.FromMM; P = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
L, R, T, B = 24.2, 53.3, 82.65, 84.2                                           # полоса: снизу ряд земляных переходных, сверху земляные переходные y 82,0
TOP = [(L, B), (L, 78.95), (25.35, 78.95), (25.35, T),                          # C101: ширина площадки
       (29.06, T), (29.06, 80.4), (30.26, 80.4), (30.26, T),                    # Q102
       (37.63, T), (37.63, 78.9), (39.23, 78.9), (39.23, 81.45),                # Q101, исток
       (44.75, 81.45), (44.75, 78.4), (47.85, 78.4), (47.85, T),                    # D101; под его земляной площадкой медь сплошная
       (51.15, T), (51.15, 80.75), (52.85, 80.75), (52.85, T), (R, T), (R, B)]      # TP101
LOW = [(L, B), (L, T), (R, T), (R, B)]


def main(src, out):
    b = pcbnew.LoadBoard(src); net = b.FindNet(N); Z = [z for z in b.Zones() if z.GetNetname() == N]; assert len(Z) == 2
    for z in Z:
        s = z.Outline(); s.RemoveAllContours(); s.NewOutline()
        for p in TOP if z.GetLayer() == pcbnew.F_Cu else LOW:
            s.Append(P(*p))
        z.SetCornerRadius(MM(.3)); z.HatchBorder()
    x, x2, y, r, w = 41.62, 46.3, 78.05, 1.0, .6; k = r * (1 - .5 ** .5)         # R101 → вниз → вправо → в середину площадки D101
    def track(a, e):
        t = pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*e)); t.SetWidth(MM(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(net); b.Add(t)
    def arc(a, m, e):
        t = pcbnew.PCB_ARC(b); t.SetStart(P(*a)); t.SetMid(P(*m)); t.SetEnd(P(*e)); t.SetWidth(MM(w)); t.SetLayer(pcbnew.F_Cu); t.SetNet(net); b.Add(t)
    track((x, 72.65), (x, y - r)); arc((x, y - r), (x + k, y - k), (x + r, y)); track((x + r, y), (x2 - r, y)); arc((x2 - r, y), (x2 - k, y + k), (x2, y + r)); track((x2, y + r), (x2, 79.85))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
    for z in Z:
        print(b.GetLayerName(z.GetLayer()), "кусков", z.GetFilledPolysList(z.GetLayer()).OutlineCount(), "мм²", round(z.GetFilledArea() / 1e12, 1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
