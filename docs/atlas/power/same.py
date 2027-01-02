#!/usr/bin/env python3
"""same.py NETLIST.xml : one part, one pair of words. Prints the parts whose words differ between the schematic and the picture of the board, on one page and between the pages."""
import os, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import draw, kicad, tones
draw.Sheet.lib = kicad.Lib(Path(os.environ.get("CARD", HERE.parents[2] / "hardware/Power"))); draw.Sheet.pins_of, draw.Sheet.nets_of = kicad.netlist(Path(sys.argv[1])); draw.Sheet.tone = staticmethod(tones.tone)
import pages
plain = lambda t: " ".join(t.replace("|", " ").replace("- ", "").split()); ALL = {}
for p in pages.PAGES:
    a = {r: plain(t) for r, t in getattr(p.get("sch"), "said", {}).items()} if p.get("sch") else {}; b = {}
    for q in p.get("brd", []):
        for k, t in q.get("say", {}).items():
            for r in k.split(): b[r] = (plain(t), len(k.split()))
    for r in sorted({*a, *b}):
        x, (y, n) = a.get(r), b.get(r, (None, 1))
        if x is not None and y is not None and x != y: print(f"{p['k']:6} {r:6} схема «{x}»  плата «{y}»" + (f" (вместе {n})" if n > 1 else ""))
        if x is not None and y is None and x: print(f"{p['k']:6} {r:6} схема «{x}»  плата без слов")
        for w in (x, y if n == 1 else None):
            if w: ALL.setdefault(r, {}).setdefault(w, []).append(p["k"])
for r, W in sorted(ALL.items()):
    if len(W) > 1: print("разные страницы", r, " / ".join(f"«{w}» {'+'.join(sorted(set(k)))}" for w, k in W.items()))
# the numbers of the steps are the same on both pictures
import re
for p in pages.PAGES:
    s = p.get("sch")
    for b in p.get("brd", []) if s else []:
        if b.get("card"): continue
        a = {**getattr(s, "steps", {})}; n = b.get("num") or {}; on = sorted({*re.findall(r'class="num".*?>(\d)</text>', "".join(s.over) + "".join(q[3] for q in s.parts))}); there = sorted({str(v) for v in n.values()} | {str(q[3]) for q in b.get("marks", []) if len(q) > 3 and q[3]})
        for r in sorted({*a} & {*n}):
            if a[r] != n[r]: print(f"{p['k']}: шаг у {r}: схема {a[r]}, плата {n[r]}")
        if on != there and (on or there): print(f"{p['k']}: шаги на схеме {on}, на плате {there}")
