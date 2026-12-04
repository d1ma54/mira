"""Geometry of one channel-sheet instance: wires, pin points, labels, power symbols (sheet mm, y down).

    g = load(ROOT / "hardware/AFE/channel.kicad_sch", instance="/Channels/CH0/")
"""
import math
import re
from pathlib import Path

from sx import parse, find

def val(node, head, i=1):
    f = find(node, head)
    return f[0][i] if f else None

def _xf(at, rot, mx, my, px, py):
    # library coordinates are y-up; schematic is y-down
    x, y = px, -py
    if my: x = -x
    if mx: y = -y
    a = math.radians(-rot)                 # schematic rotation is counter-clockwise on screen
    c, s = math.cos(a), math.sin(a)
    return (round(at[0] + x * c - y * s, 3), round(at[1] + x * s + y * c, 3))

def load(path, instance_names):
    t = parse(Path(path).read_text())
    libs = {s[1].strip('"'): s for s in find(find(t, "lib_symbols")[0], "symbol")}
    wires = []
    for w in find(t, "wire"):
        pts = [(float(p[1]), float(p[2])) for p in find(find(w, "pts")[0], "xy")]
        for a, b in zip(pts, pts[1:]): wires.append((a, b))
    junctions = [(float(val(j, "at", 1)), float(val(j, "at", 2))) for j in find(t, "junction")]
    labels = []
    for kind in ("label", "global_label", "hierarchical_label"):
        for l in find(t, kind):
            at = find(l, "at")[0]
            labels.append(dict(kind=kind, name=l[1].strip('"'), at=(float(at[1]), float(at[2]))))
    syms = []
    for s in find(t, "symbol"):
        lib = val(s, "lib_id").strip('"'); at = find(s, "at")[0]
        pos = (float(at[1]), float(at[2])); rot = float(at[3]) if len(at) > 3 else 0.0
        mir = val(s, "mirror"); mx, my = mir == "x", mir == "y"
        # the instance for our sheet path: reference and unit
        ref, unit = None, int(val(s, "unit") or 1)
        for proj in find(find(s, "instances")[0], "project"):
            for p in find(proj, "path"):
                ref_ = val(p, "reference").strip('"'); unit_ = int(val(p, "unit"))
                if instance_names(p[1].strip('"'), ref_): ref, unit = ref_, unit_
        L = libs[lib]; base = lib.split(":")[-1]
        pins = []
        for u in find(L, "symbol"):
            m = re.match(r'"?(.*)_(\d+)_(\d+)"?$', u[1])
            if not m or int(m.group(2)) not in (0, unit): continue
            for p in find(u, "pin"):
                pa = find(p, "at")[0]
                pins.append(dict(num=val(p, "number").strip('"'), name=val(p, "name").strip('"'),
                                 at=_xf(pos, rot, mx, my, float(pa[1]), float(pa[2]))))
        power = lib.startswith("power:") or (find(L, "power") != [])
        value = None; texts = []
        for pr in find(s, "property"):
            name = pr[1].strip('"')
            if name == "Value": value = pr[2].strip('"')
            eff = find(pr, "effects")
            if name in ("Reference", "Value") and not (eff and find(eff[0], "hide")):
                pa = find(pr, "at")[0]; j = find(eff[0], "justify") if eff else []
                texts.append(dict(at=(float(pa[1]), float(pa[2])), n=len(pr[2].strip('"')), justify=(j[0][1] if j and j[0][1] in ("left", "right") else "center"),
                                  vertical=(float(pa[3]) if len(pa) > 3 else 0) % 180 == 90))
        syms.append(dict(lib=lib, ref=ref, unit=unit, at=pos, rot=rot, mirror=mir, pins=pins, power=power, value=value, texts=texts))
    return dict(wires=wires, junctions=junctions, labels=labels, symbols=syms)
