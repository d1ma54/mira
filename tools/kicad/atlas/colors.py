"""Layer colours for the atlas: every copper layer has its own colour, far from the others, and a highlighted net keeps it instead of going pale.
colors.py [CONFIG]: writes the theme «MIRA» and turns it on. KiCad must be closed: it writes its settings on the way out. colors.py --off: the usual colours."""
import json
import shutil
import sys
from pathlib import Path

LAYERS = {"f": "#FF3B30", "in1": "#3DDC53", "in2": "#B07A4A", "in3": "#FFD21F", "in4": "#E85BFF", "in5": "#8F98B3", "in6": "#1FE0E8", "b": "#4D8DFF"}
OWN = {"conflicts_shadow": "rgba(0, 255, 60, 0.8)",                             # деталь под мышью (panel.paint)
       "user_5": "rgba(200, 200, 200, 0.5)", "user_6": "rgba(140, 180, 255, 0.5)"}   # рисунки деталей (parts.py) полупрозрачны: свои чуть темнее питания, чужие не режут горящие дорожки
FACTOR = .2                                                                 # подсветка: 0,2 вместо 0,5 — своё почти в полный цвет, чужое темнее


def main(argv):
    off = "--off" in argv; argv = [a for a in argv if a != "--off"]; cfg = Path(argv[0]) if argv else Path.home() / ".config/kicad/10.0"
    p = cfg / "pcbnew.json"; j = json.loads(p.read_text()); keep = cfg / "pcbnew.before-mira.json"
    if not keep.exists():
        shutil.copy2(p, keep)
    if off:
        old = json.loads(keep.read_text()); j["appearance"]["color_theme"] = old["appearance"]["color_theme"]; j["graphics"] = old["graphics"]
    else:
        rgb = {k: "rgb({}, {}, {})".format(*(int(v[i:i + 2], 16) for i in (1, 3, 5))) for k, v in LAYERS.items()}
        (cfg / "colors").mkdir(exist_ok=True); (cfg / "colors" / "mira.json").write_text(json.dumps({"board": {"copper": rgb, **OWN}, "meta": {"name": "MIRA", "version": 5}}, indent=2))
        j.setdefault("appearance", {})["color_theme"] = "mira"; j.setdefault("graphics", {})["highlight_factor"] = FACTOR
    p.write_text(json.dumps(j, indent=2)); print("ok:", j["appearance"]["color_theme"], j["graphics"])


if __name__ == "__main__":
    main(sys.argv[1:])
