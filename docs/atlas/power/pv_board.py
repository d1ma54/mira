"""Quick look at the pictures of the board: BOARD=file.kicad_pcb pv_board.py OUT.html [page …]"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import preview                                                                  # noqa: E402

preview.setup("-f" in sys.argv); import draw, face, pages, b_places, near                       # noqa: E402,E401
only = [a for a in sys.argv[2:] if a[0] != "-"]; css = (HERE / "page.css").read_text(); brd = face.Board(face.load(Path(os.environ.get("BOARD", preview.CARD / "MIRA_Power.kicad_pcb")), preview.X.parent / "mira_power_copper.json")); body = ""; pl = near.Near(brd)
for p in pages.PAGES:
    if p.get("brd") and (not only or p["k"] in only):
        p["sch"] and p["sch"].finish()
        for b in p["brd"]:
            body += f'<div class="pic" id="b_{b["key"]}" style="width:744px">' + pl.show(p, b) + "</div>"
            if pl.bad:
                print(b["key"], "words that lie on each other:", pl.bad)
Path(sys.argv[1]).write_text(f'<!doctype html><meta charset="utf-8"><style>{css}</style><body class="pv">{body}')
