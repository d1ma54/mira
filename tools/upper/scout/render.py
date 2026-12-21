#!/usr/bin/env python3
"""render.py board.kicad_pcb x0 y0 x1 y1 layers out.png [scale px/mm] [net-substring to highlight]
Quick picture of tracks, vias and pads of the given copper layers (comma list, e.g. F.Cu,In1.Cu) for checking routing."""
import sys, pcbnew
from PIL import Image, ImageDraw
fn, x0, y0, x1, y1, lays, out = sys.argv[1], *map(float, sys.argv[2:6]), sys.argv[6].split(','), sys.argv[7]
sc = float(sys.argv[8]) if len(sys.argv) > 8 else 40; hl = sys.argv[9] if len(sys.argv) > 9 else None
b = pcbnew.LoadBoard(fn); mm = pcbnew.ToMM
COL = {'F.Cu': (200, 52, 52), 'In1.Cu': (60, 160, 60), 'In4.Cu': (200, 160, 0), 'In6.Cu': (60, 110, 220), 'B.Cu': (150, 60, 190), 'In3.Cu': (120, 120, 120)}
im = Image.new('RGB', (int((x1 - x0) * sc), int((y1 - y0) * sc)), (255, 255, 255)); d = ImageDraw.Draw(im, 'RGBA')
P = lambda x, y: ((x - x0) * sc, (y - y0) * sc)
for f in b.GetFootprints():
    for p in f.Pads():
        q = p.GetBoundingBox()
        for l in lays:
            if p.IsOnLayer(b.GetLayerID(l)) and mm(q.GetRight()) > x0 and mm(q.GetLeft()) < x1 and mm(q.GetBottom()) > y0 and mm(q.GetTop()) < y1:
                d.rectangle([P(mm(q.GetLeft()), mm(q.GetTop())), P(mm(q.GetRight()), mm(q.GetBottom()))], fill=COL[l] + (70,), outline=COL[l] + (160,))
for t in b.GetTracks():
    s, e = t.GetStart(), t.GetEnd()
    if not (min(mm(s.x), mm(e.x)) < x1 and max(mm(s.x), mm(e.x)) > x0 and min(mm(s.y), mm(e.y)) < y1 and max(mm(s.y), mm(e.y)) > y0): continue
    h = hl and hl in t.GetNetname()
    if t.Type() == pcbnew.PCB_VIA_T:
        thr = t.GetViaType() == pcbnew.VIATYPE_THROUGH
        if not thr and not any(t.IsOnLayer(b.GetLayerID(l)) for l in lays): continue
        r = mm(t.GetWidth(t.TopLayer())) / 2 * sc; c = P(mm(s.x), mm(s.y))
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(0, 0, 0, 255) if h else ((90, 90, 90, 220) if thr else (0, 170, 170, 220)))
        if thr and not h: d.ellipse([c[0] - r * .6, c[1] - r * .6, c[0] + r * .6, c[1] + r * .6], fill=(255, 255, 255, 255))
    elif t.GetLayerName() in lays:
        col = (0, 0, 0, 255) if h else COL[t.GetLayerName()] + (200,)
        d.line([P(mm(s.x), mm(s.y)), P(mm(e.x), mm(e.y))], fill=col, width=max(1, int(mm(t.GetWidth()) * sc)))
for gx in range(int(x0), int(x1) + 1):
    d.line([P(gx, y0), P(gx, y0 + 0.25)], fill=(0, 0, 0, 255)); d.text(P(gx + 0.03, y0 + 0.02), str(gx), fill=(0, 0, 0, 255))
for gy in range(int(y0), int(y1) + 1):
    d.line([P(x0, gy), P(x0 + 0.25, gy)], fill=(0, 0, 0, 255)); d.text(P(x0 + 0.3, gy - 0.1), str(gy), fill=(0, 0, 0, 255))
im.save(out)
