"""Build the DAC page of the atlas: docs/atlas/dac.html (one file, no external scripts).

    python3 docs/atlas/dac/build.py

The model (model.js) follows the MS9714 datasheet; `node docs/atlas/dac/test_model.js` checks it against
the datasheet numbers. How the DAC is connected in the AFE channel is read from the schematic (U701, CH0).
"""
import json, re, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "hardware" / "sim"))
import kicad2spice as k2s

def main():
    nl = k2s.load("hardware/AFE/MIRA_AFE.kicad_sch")
    v = lambda r: k2s.parse_value(nl[r].value)[0]
    u = nl["U701"]
    short = lambda n: n.split("/")[-1].replace("Net-(U701-", "").rstrip(")")
    nets = {int(p): short(n) for p, n in u.pins.items()}
    ctx = dict(rset=v("R701"), rsetv=nl["R701"].value, ra=v("R702"), rb=v("R703"), comp2=v("C703"), nets=nets)
    page = (HERE / "page.html").read_text()
    ver = json.loads((ROOT / "hardware/AFE/MIRA_AFE.kicad_pro").read_text()).get("text_variables", {}).get("VERSION", "")
    page = page.replace("/*CTX*/", json.dumps(ctx, ensure_ascii=False)).replace("/*MODEL*/", (HERE / "model.js").read_text()).replace("{VERSION}", ver)
    out = HERE.parent / "dac.html"; out.write_text(page)
    t = subprocess.run(["node", str(HERE / "test_model.js")], capture_output=True, text=True) if subprocess.run(["which", "node"], capture_output=True).returncode == 0 else None
    print("written", out, f"{out.stat().st_size / 1e3:.0f} kB", "| RSET", ctx["rset"], "RLOAD", ctx["ra"], ctx["rb"])

if __name__ == "__main__":
    main()
