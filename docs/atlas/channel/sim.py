"""Channel simulation for the atlas: every pin current of every part of CH0, over time.

    python3 docs/atlas/channel/sim.py      ->  docs/atlas/channel/build/sim_<scenario>.json

The circuit is the CH0 sheet straight from the schematic (hardware/sim/kicad2spice.py). A 0 V source
is put in front of every pin of every part, so the simulation reports the current INTO each pin.
From these the atlas works out the current in every wire of the schematic and every track of the board.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "hardware" / "sim"))
sys.path.insert(0, str(ROOT / "hardware" / "sim" / "checks"))
import kicad2spice as k2s          # noqa: E402
import spice                       # noqa: E402
import afe_channel_dc as dc        # noqa: E402

SCH = "hardware/AFE/MIRA_AFE.kicad_sch"
SHEET = "/Channels/CH0/"
OUT = Path(__file__).resolve().parent / "build"

# range -> RNG line levels (TMUX6111: a switch is ON with logic 0), resistor and name
RANGES = {1: ("RNG1", "5 мА"), 2: ("RNG2", "50 мкА"), 3: ("RNG3", "500 нА"), 4: (None, "5 нА")}

SCENARIOS = {
    "step50u": dict(title="Шаг напряжения на ячейке 50 кОм, предел 50 мкА",
                    text="Питание ±15 В нарастает за 5 мкс, на 7-й мкс замыкается ключ линии (CONN). ЦАП выставляет 1,00 В; "
                         "на 60-й мкс код ЦАП меняется на 1,25 В. Ток ячейки идёт через резистор предела 20 кОм и измеряется разностным усилителем.",
                    rng=2, rcell=50e3, cline=100e-12, v0=1.0, v1=1.25, tstep=60e-6, tend=200e-6, dt=50e-9),
    "step5m": dict(title="Шаг напряжения на ячейке 500 Ом, предел 5 мА",
                   text="То же включение, ячейка 500 Ом: ток 2,0 → 2,5 мА через резистор предела 1 кОм. Видно, как ток ячейки берётся "
                        "от +15 В через усилитель канала, а нагрузка на ЦАП и масштабирование почти не меняется.",
                   rng=1, rcell=500.0, cline=100e-12, v0=1.0, v1=1.25, tstep=30e-6, tend=60e-6, dt=10e-9),
    "step500n": dict(title="Шаг напряжения на ячейке 5 МОм, предел 500 нА",
                     text="Ячейка 5 МОм, ток 200 → 250 нА через резистор 2 МОм. Ёмкость линии заряжается через резистор предела, "
                          "поэтому после шага видно, как ток сначала уходит в ёмкость, а потом в ячейку.",
                     rng=3, rcell=5e6, cline=100e-12, v0=1.0, v1=1.25, tstep=2e-3, tend=5e-3, dt=2e-6),
    "step5n": dict(title="Шаг напряжения на ячейке 400 МОм, предел 5 нА",
                   text="Все ключи пределов разомкнуты, ток ячейки 2,5 → 3,1 нА идёт через 2 × 100 МОм. Ёмкость линии заряжается сотни миллисекунд. "
                        "ОУ здесь — упрощённая модель OPA197, подогнанная под модель TI на остальных пределах (модель TI на 200 МОм не сходится); она не потребляет ток питания, поэтому ±15 В показывают только ток нагрузки. I_FAST на 4 % ниже тока ячейки: утечки выключенных ключей (в модели по 10–20 пА на вывод) подмешивают ток в линию мимо 200 МОм. Мелкие колебания токов через конденсаторы узла F — свойство упрощённой модели.",
                   rng=4, rcell=400e6, cline=100e-12, v0=1.0, v1=1.25, tstep=0.1, tend=0.4, dt=20e-6,
                   models={"OPA197xDBV": "OPA197_SIMPLE"}),
}


def net(n):
    return k2s.net_name(n)


def deck(sc):
    nl = k2s.load(SCH)
    comps = [c for c in nl.values() if c.sheet == SHEET]
    params = {"U701": {"code": dc.code_for(sc["v0"]), "code2": dc.code_for(sc["v1"]), "tstep": f"{sc['tstep']:.6g}"}}
    lines, libs, meters, skipped = [], set(), [], []
    for c in sorted(comps, key=lambda c: (c.ref[0], int(re.sub(r"\D", "", c.ref)))):
        p = k2s.PARTS.get(sc.get('models', {}).get(c.part, c.part))
        if not p or c.dnp:
            skipped.append(c.ref)
            continue

        def pinnode(pin):
            n0 = net(c.pins.get(pin, f"NC_{c.ref}_{pin}"))
            node = f"{n0}__{c.ref}_{pin}"
            meters.append((f"VA_{c.ref}_{pin}", c.ref, pin, n0))
            lines.append(f"VA_{c.ref}_{pin} {n0} {node} 0")
            return node
        if p["kind"] in ("R", "C"):
            v, _ = k2s.parse_value(c.value)
            lines.append(f"{p['kind']}{c.ref} {pinnode('1')} {pinnode('2')} {v:.9g}")
            continue
        libs.add(p["lib"])
        prm = " ".join(f"{k}={v}" for k, v in params.get(c.ref, {}).items())
        done = set()
        for i, unit in enumerate(p["units"]):
            if all(c.pins.get(pin, "").startswith("unconnected") for pin in unit[1:]):
                continue
            nodes = []
            for pin in unit:
                if pin in done:                       # a pin shared by two units (none today) keeps one meter
                    nodes.append(f"{net(c.pins[pin])}__{c.ref}_{pin}")
                else:
                    nodes.append(pinnode(pin)); done.add(pin)
            lines.append(f"X{c.ref}_{i} {' '.join(nodes)} {p['model']}" + (f" params: {prm}" if prm else ""))
    sel, _ = RANGES[sc["rng"]]
    rng_lv = [f"VR{k} RNG{k}_0 0 {0 if sel == f'RNG{k}' else 3.3}" for k in (1, 2, 3)]
    # supplies through 1 ohm (card rail + filter), so the power-up inrush of the decoupling is realistic
    bench = ["VCC P15Vs 0 PWL(0 0 5u 15)", "RS1 P15Vs P15V 1", "VEE N15Vs 0 PWL(0 0 5u -15)", "RS2 N15Vs N15V 1",
             "V33 P3_3VAs 0 3.3", "RS3 P3_3VAs P3_3VA 1",
             "VCONN CONN0 0 PWL(0 0 6u 0 7u 3.3)", "VBLEED BLEED0 0 0", *rng_lv,
             "VA_CELL LINE0 cell_top 0", f"RCELL cell_top 0 {sc['rcell']}", f"CLINE LINE0 0 {sc['cline']}",
             "RADC_F I_FAST0 0 1e12", "RADC_S I_SLOW0 0 1e12"]
    sources = ["VCC", "VEE", "V33", "VA_CELL"]
    vecs = [f"i({m[0]})" for m in meters] + [f"i({s})" for s in sources]
    nets = sorted({m[3] for m in meters} - {"0"})
    vecs += [f"v({n})" for n in nets]
    dat = OUT / f"sim_{sc['key']}.dat"
    text = "\n".join([f"* atlas channel scenario {sc['key']}", k2s.includes(libs), *bench, *lines,
                      ".options rshunt=1e14", f".tran {sc['dt']} {sc['tend']} 0 {sc['dt']} uic",
                      ".control", "set wr_singlescale", "set wr_vecnames", "run",
                      f"wrdata {dat} " + " ".join(vecs), "echo RESULT done 1", ".endc", ".end"])
    return text, dat, meters, sources, nets, skipped


def frames(sc, dat, meters, sources, nets, n=240):
    rows = [l.split() for l in dat.read_text().splitlines()]
    head, data = rows[0], [list(map(float, r)) for r in rows[1:] if len(r) == len(rows[0])]
    col = {h: i for i, h in enumerate(head)}
    t = [r[0] for r in data]
    # frame times: denser around the events (CONN, the DAC step), so the animation shows the transients
    ev = [0, 5e-6, 7e-6, sc["tstep"], sc["tend"]]
    pick, k = [], 0
    for a, b in zip(ev, ev[1:]):
        m = max(8, int(n * 0.25)) if b - a < 0.2 * sc["tend"] else int(n * 0.25)
        for j in range(m):
            tt = a + (b - a) * (j / m) ** 2.2 if a > 0 else a + (b - a) * j / m
            while k < len(t) - 1 and t[k] < tt: k += 1
            pick.append(k)
    pick.append(len(t) - 1)
    pick = sorted(set(pick))
    def series(name):
        i = col[name.lower()] if name.lower() in col else col[name]
        return [data[j][i] for j in pick]
    cur = {f"{m[1]}.{m[2]}": series(f"i({m[0]})") for m in meters}
    src = {s: series(f"i({s})") for s in sources}
    vol = {n_: series(f"v({n_})") for n_ in nets}
    return dict(t=[t[j] for j in pick], pins=cur, sources=src, volts=vol)


def run(key):
    sc = dict(SCENARIOS[key], key=key)
    OUT.mkdir(exist_ok=True)
    text, dat, meters, sources, nets, skipped = deck(sc)
    spice.run(f"atlas_{key}", text)
    f = frames(sc, dat, meters, sources, nets)
    f.update(key=key, title=sc["title"], text=sc["text"], skipped=skipped,
             pin_net={f"{m[1]}.{m[2]}": m[3] for m in meters})
    (OUT / f"sim_{key}.json").write_text(json.dumps(f))
    return f


if __name__ == "__main__":
    for key in (sys.argv[1:] or SCENARIOS):
        f = run(key)
        i = len(f["t"]) - 1
        print(key, "frames", len(f["t"]), "pins", len(f["pins"]), "skipped", f["skipped"])
        print("  at end: I(cell) %.3f uA, V(LINE) %.4f V, V(VSET) %.4f V, V(I_FAST) %.4f V, I(+15V) %.3f mA" % (
            -f["sources"]["VA_CELL"][i] * -1e6, f["volts"]["LINE0"][i], f["volts"]["VSET"][i], f["volts"]["I_FAST0"][i], -f["sources"]["VCC"][i] * 1e3))
