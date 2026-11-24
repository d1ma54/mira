"""KiCad schematic -> SPICE netlist fragment.

The circuit comes from the board schematic itself: kicad-cli exports the netlist, every part is
mapped to a model by its symbol name (models/parts.json). Nothing is redrawn by hand, so a change
in the schematic reaches the simulation on the next run.

    nl = load("hardware/AFE/MIRA_AFE.kicad_sch")
    frag = fragment(nl, sheet="/Channels/CH0/")            # one channel
    frag = fragment(nl, refs=["R714", "R715", "U707"])     # a single block
"""
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
BUILD = HERE / "build"
PARTS = json.loads((HERE / "models" / "parts.json").read_text())
SI = {"f": 1e-15, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "m": 1e-3, "R": 1, "k": 1e3, "K": 1e3, "M": 1e6, "G": 1e9}


@dataclass
class Comp:
    ref: str
    value: str
    part: str
    sheet: str
    pins: dict = field(default_factory=dict)   # pin number -> net name
    dnp: bool = False                          # "do not populate": left out of the simulation


def load(sch):
    """Export the netlist of a schematic (cached by modification time) and parse it."""
    sch = (ROOT / sch).resolve() if not Path(sch).is_absolute() else Path(sch)
    BUILD.mkdir(exist_ok=True)
    xml = BUILD / (sch.stem + ".xml")
    if not xml.exists() or xml.stat().st_mtime < max(p.stat().st_mtime for p in sch.parent.glob("*.kicad_sch")):
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(xml), str(sch)],
                       check=True, capture_output=True)
    root = ET.parse(xml).getroot()
    comps = {}
    for c in root.find("components"):
        comps[c.get("ref")] = Comp(c.get("ref"), c.findtext("value") or "", c.find("libsource").get("part"),
                                   c.find("sheetpath").get("names"),
                                   dnp=any(p.get("name") == "dnp" for p in c.findall("property")))
    for n in root.find("nets"):
        for nd in n.findall("node"):
            if nd.get("ref") in comps:
                comps[nd.get("ref")].pins[nd.get("pin")] = n.get("name")
    return comps


def parse_value(text):
    """'10k 0.1%' -> (10000.0, 0.001); '2.2p C0G' -> (2.2e-12, None); 'TBD' -> (None, None)."""
    m = re.match(r"\s*([0-9.]+)\s*([fpnuµmRkKMG]?)", text)
    if not m:
        return None, None
    v = float(m[1]) * SI.get(m[2], 1) if m[2] else float(m[1])
    t = re.search(r"([0-9.]+)\s*%", text)
    return v, (float(t[1]) / 100 if t else None)


def net_name(net):
    """Spice-safe net name: the last path component, ground is 0."""
    if net in ("GND", "GNDA", "AGND"):
        return "0"
    name = net.rsplit("/", 1)[-1] if net.startswith("/") else net
    name = name.replace("+", "P").replace("-", "N").replace(".", "_")
    return re.sub(r"[^A-Za-z0-9_]", "_", name)


@dataclass
class Fragment:
    text: str
    libs: set
    nets: set
    skipped: list
    sources: dict      # ref -> vendor / behavioural / simplified


def fragment(comps, sheet=None, refs=None, vary=None, params=None, temp_rise=0.0, suffix="", models=None):
    """SPICE lines for the selected parts.

    vary(ref, nominal, tol) -> value: Monte Carlo hook for R and C (default: nominal).
    params: {ref: {name: value}} passed to X models (e.g. the DAC code).
    temp_rise: resistors drift by tc x temp_rise (tc from vary when it returns a pair).
    suffix: appended to every internal net and ref, so several copies fit in one deck.
    models: {symbol part: parts.json key} swaps a model, e.g. the simplified OPA197 where the vendor one fails.
    """
    params = params or {}
    sel = [c for c in comps.values() if (sheet is None or c.sheet == sheet) and (refs is None or c.ref in refs)]
    lines, libs, nets, skipped, src = [], set(), set(), [], {}

    def n(net):
        s = net_name(net)
        if s != "0" and suffix and not re.match(r"^(P|N)\d", s):     # keep supplies shared
            s += suffix
        nets.add(s)
        return s

    for c in sorted(sel, key=lambda c: (c.ref[0], int(re.sub(r"\D", "", c.ref) or 0))):
        p = PARTS.get((models or {}).get(c.part, c.part))
        if c.dnp:
            skipped.append(f"{c.ref} {c.value}: not populated (DNP)")
            continue
        if not p:
            skipped.append(f"{c.ref} {c.value} ({c.part}): no model")
            continue
        if p["kind"] in ("R", "C"):
            v, tol = parse_value(c.value)
            if v is None:
                skipped.append(f"{c.ref} {c.value}: value not set")
                continue
            tol = p["default_tol"] if tol is None else tol
            if vary:
                v = vary(c.ref, v, tol)
            if isinstance(v, tuple):         # (value, tc)
                v = v[0] * (1 + v[1] * temp_rise)
            a, b = (n(c.pins.get("1", "NC_" + c.ref)), n(c.pins.get("2", "NC_" + c.ref)))
            lines.append(f"{p['kind']}{c.ref}{suffix} {a} {b} {v:.9g}")
            continue
        libs.add(p["lib"])
        src[c.ref] = p["source"]
        prm = " ".join(f"{k}={v}" for k, v in params.get(c.ref, {}).items())
        for i, unit in enumerate(p["units"]):
            if all(c.pins.get(pin, "").startswith("unconnected") for pin in unit[1:]):
                continue                    # unused switch or amplifier section
            pins = " ".join(n(c.pins.get(pin, f"NC_{c.ref}_{pin}")) for pin in unit)
            lines.append(f"X{c.ref}_{i}{suffix} {pins} {p['model']}" + (f" params: {prm}" if prm else ""))
    return Fragment("\n".join(lines), libs, nets, skipped, src)


def includes(libs):
    return "\n".join(f".include {HERE / 'models' / lib}" for lib in sorted(libs))
