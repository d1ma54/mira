"""Build the channel page of the atlas: diagram, schematic and board of CH0 with the simulated currents.

    python3 docs/atlas/channel/build.py      ->  docs/atlas/channel.html   (one file, no external scripts)

Steps: sim.py (ngspice, current into every pin) -> sch_flow.py / pcb_flow.py (current in every wire and
track, Kirchhoff) -> this file (diagram flows per block, page). Everything comes from the repo:
the channel sheet, the board, the simulation models.
"""
import collections, json, math, re, subprocess, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "hardware" / "sim"))
import sim as simmod, sch_flow, pcb_flow, sch_geom, blocks as B

OUT = HERE.parent / "channel.html"

def sig(x):               # 3 significant digits, short
    if x == 0 or not math.isfinite(x) or abs(x) < 1e-16: return 0
    return float(f"{x:.3g}")

class Table:
    """identical current series (tracks in one chain carry the same current) are stored once"""
    def __init__(self): self.rows, self.ix = [], {}
    def add(self, series):
        k = tuple(sig(v) for v in series)
        if k not in self.ix: self.ix[k] = len(self.rows); self.rows.append(list(k))
        return self.ix[k]

def schematic_svg():
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["kicad-cli", "sch", "export", "svg", "-o", d, str(ROOT / "hardware/AFE/MIRA_AFE.kicad_sch")], check=True, capture_output=True)
        s = (Path(d) / "MIRA_AFE-Channels-CH0.svg").read_text()
    s = s[s.index("<svg"):]
    s = re.sub(r"(\d+\.\d{2})\d+", r"\1", s)                    # coordinates to 0.01 mm
    s = re.sub(r"\n\s*", " ", s)
    s = re.sub(r"<title>.*?</title>|<desc>.*?</desc>", "", s)
    s = s.replace("<svg", '<svg id="schsvg"', 1)
    return s

def diagram(sim):
    """Current into each block from each net, per frame (sum of the block's pin currents)."""
    g = sch_geom.load(ROOT / "hardware/AFE/channel.kicad_sch", sch_flow.ch0)
    pos = {s["ref"]: s["at"] for s in g["symbols"] if s["ref"] and not s["power"]}
    blk = {r: b["id"] for b in B.BLOCKS for r in b["refs"]}
    ics = {r: b["id"] for b in B.BLOCKS for r in b["refs"] if r.startswith("U")}
    for r in pos:                                   # decoupling and leftovers: the nearest IC on the sheet
        if r not in blk:
            near = min(ics, key=lambda u: math.dist(pos[u], pos[r])); blk[r] = ics[near]
    F = len(sim["t"]); into = collections.defaultdict(lambda: [0.0] * F)
    for key, cur in sim["pins"].items():
        r = key.split(".")[0]; n = sim["pin_net"][key]
        if r in blk:
            acc = into[(blk[r], n)]
            for i, v in enumerate(cur): acc[i] += v
    netsum = collections.defaultdict(lambda: [0.0] * F)
    for (b_, n), cur in into.items():
        for i, v in enumerate(cur): netsum[n][i] += v
    flows = []
    for (b_, n), cur in into.items():
        if n in B.SIGNALS or n in ("P15V", "N15V", "P3_3VA", "0"):
            if max(abs(v) for v in cur) > 0: flows.append(dict(block=b_, net=n, i=[sig(v) for v in cur]))
    ext = {n: [sig(-v) for v in netsum[n]] for n in ("LINE0", "P15V", "N15V", "P3_3VA", "0", "I_FAST0", "I_SLOW0")}
    parts = {b["id"]: sorted([r for r, x in blk.items() if x == b["id"]], key=lambda r: (r[0], int(r[1:]))) for b in B.BLOCKS}
    return dict(flows=flows, external=ext, parts=parts, sym=pos)

def main():
    scen = []
    for key in simmod.SCENARIOS:
        s = simmod.run(key)
        sch = sch_flow.build(s); pcb = pcb_flow.build(s); dg = diagram(s)
        tab = Table()
        si = [tab.add(seg["i"]) for seg in sch["segments"]]; pi = [tab.add(t["i"]) for t in pcb["tracks"]]
        sc = simmod.SCENARIOS[key]
        scen.append(dict(key=key, title=s["title"], text=s["text"], t=[sig(x) for x in s["t"]],
                         events=[(0, "питание"), (7e-6, "CONN"), (sc["tstep"], "шаг ЦАП")] if sc["tstep"] > 20e-6 else [(sc["tstep"], "шаг ЦАП")],
                         volts={n: [sig(v) for v in vs] for n, vs in s["volts"].items()},
                         pins={k: [sig(v) for v in vs] for k, vs in s["pins"].items()}, pin_net=s["pin_net"],
                         series=tab.rows, sch=si, pcb=pi,
                         diagram=dg))
    geo = dict(sch=dict(pins=sch["pins"], labels=sch["labels"], segments=[dict(a=x["a"], b=x["b"], net=x["net"]) for x in sch["segments"]]),
               pcb=dict(box=pcb["box"], axis=pcb["axis"], pads=pcb["pads"], vias=pcb["vias"], footprints=pcb["footprints"],
                        tracks=[dict(net=t["net"], layer=t["layer"], w=t["w"], path=t["path"]) for t in pcb["tracks"]]),
               blocks=B.BLOCKS, terminals=B.TERMINALS, routes=B.ROUTES, control=B.CONTROL, power=B.POWER, parts=dg["parts"], sym=dg["sym"])
    ver = json.loads((ROOT / "hardware/AFE/MIRA_AFE.kicad_pro").read_text()).get("text_variables", {}).get("VERSION", "")
    data = json.dumps(dict(geo=geo, scenarios=scen, version=ver), ensure_ascii=False, separators=(",", ":"))
    html = (HERE / "page.html").read_text()
    html = html.replace("/*DATA*/", data.replace("</", "<\\/")).replace("<!--SCHSVG-->", schematic_svg()).replace("{VERSION}", ver)
    OUT.write_text(html)
    print("written", OUT, f"{OUT.stat().st_size / 1e6:.2f} MB")

if __name__ == "__main__":
    main()
