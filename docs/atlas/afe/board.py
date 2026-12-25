"""Facts from the board file for the page: edge contacts (position, net), layers, counts. Writes board.json."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[3]
PCB = ROOT / "hardware/AFE/MIRA_AFE.kicad_pcb"
b = pcbnew.LoadBoard(str(PCB))
bb = b.GetBoardEdgesBoundingBox()
mm = pcbnew.ToMM
j = b.FindFootprintByReference("J101")
pads = [dict(n=int(p.GetNumber()), x=round(mm(p.GetPosition().x) - mm(bb.GetX()), 3), net=p.GetNetname()) for p in j.Pads() if p.GetNumber().isdigit()]
tr = list(b.GetTracks())
text = PCB.read_text()
stack = []
m = re.search(r"\(stackup(.*?)\(copper_finish", text, re.S)
for x in re.finditer(r'\(layer "([^"]+)"\s*\(type "([^"]+)"\)(.*?)(?=\(layer "|\Z)', m[1], re.S):
    t = re.search(r"\(thickness ([0-9.]+)", x[3]); mat = re.search(r'\(material "([^"]+)"\)', x[3]); er = re.search(r"\(epsilon_r ([0-9.]+)\)", x[3])
    stack.append(dict(name=x[1], type=x[2], mm=float(t[1]) if t else None, mat=mat[1] if mat else "", er=float(er[1]) if er else None))
via = [t for t in tr if t.Type() == pcbnew.PCB_VIA_T]
out = dict(w=round(mm(bb.GetWidth()), 2), h=round(mm(bb.GetHeight()), 2), thick=round(mm(b.GetDesignSettings().GetBoardThickness()), 2), layers=b.GetCopperLayerCount(),
           parts=len(b.GetFootprints()), vias=len(via), micro=sum(v.GetViaType() == pcbnew.VIATYPE_MICROVIA for v in via), tracks=len(tr) - len(via),
           sides=Counter("back" if f.IsFlipped() else "front" for f in b.GetFootprints()), stack=stack, pads=sorted(pads, key=lambda p: p["n"]))
Path(__file__).with_name("board.json").write_text(json.dumps(out, ensure_ascii=False, indent=0))
print({k: v for k, v in out.items() if k not in ("pads",)})
print(Counter(p["net"] for p in pads).most_common(6), len(pads), file=sys.stdout)
