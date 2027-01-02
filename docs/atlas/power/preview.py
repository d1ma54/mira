"""Quick look at the drawings of one module: preview.py MODULE OUT.html"""
import importlib
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import draw, kicad, tones                                                       # noqa: E402

ROOT = HERE.parents[2]; CARD = Path(os.environ.get("CARD", ROOT / "hardware/Power")); X = Path(tempfile.gettempdir()) / "mira_power.xml"


def setup(fresh=True):
    if fresh or not X.exists():
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(X), str(CARD / "MIRA_Power.kicad_sch")], check=True, capture_output=True)
    draw.Sheet.lib = kicad.Lib(CARD); draw.Sheet.pins_of, draw.Sheet.nets_of = kicad.netlist(X); draw.Sheet.tone = staticmethod(tones.tone)


if __name__ == "__main__":
    setup("-f" in sys.argv); mod, out = sys.argv[1], Path(sys.argv[2]); css = (HERE / "page.css").read_text(); body = ""
    for s in importlib.import_module(mod).make():
        svg = s.finish(); body += f'<div class="pic" id="{s.key}">{svg}</div>'
        for w in s.warn:
            print(s.key, w)
    out.write_text(f'<!doctype html><meta charset="utf-8"><style>{css}</style><body class="pv">{body}')
