"""AFE: Monte Carlo of the whole channel CH0 — every R and C of the sheet within its tolerance.

Each run draws all values uniformly within the tolerance written in the schematic (1 % resistors,
0.1 % precision ones, capacitors +-10 % unless stated). Per run:
  - step 1.00 -> 1.25 V on all four ranges with the worst line, 300 pF: overshoot and ringing;
  - line voltage at the DAC end codes, with the DAC gain error -5 % on top (spec 3.4: +-2.5 V).
Ranges 1-3 use the TI OPA197 model, range 4 the simplified one (see afe_channel_step).
"""
import random
from concurrent.futures import ThreadPoolExecutor

import afe_channel_dc as ch
import afe_channel_step as st
import spice

N = 40
CL = 300e-12
SEED0 = 5000


def vary_for(seed):
    rnd = random.Random(seed)
    cache = {}

    def vary(ref, v, tol):
        if ref not in cache:
            cache[ref] = v * (1 + rnd.uniform(-tol, tol))
        return cache[ref]
    return vary


def one_step(args):
    seed, rng = args
    rcell, t, step = st.RANGES[rng]
    name = f"afe_mc_step_{rng}_{seed}"
    models = st.SIMPLE if rng == 4 else None
    text, out = st.deck(rng, rcell, CL, t, step, name, models, None, vary_for(seed))
    spice.run(name, text, timeout=150)                     # a set normally takes seconds
    return seed, rng, st.analyse(out, st.T0 + t / 4, st.T0 + t * 1.25)


def one_swing(args):
    seed, code = args
    f, text = ch.deck(1, 1e3, 0, 60e-6, 50e-9, vary_for(seed), code)
    return seed, code, spice.run(f"afe_mc_vset_{code}_{seed}", text, timeout=60)["vl"]     # a stuck set goes on with Gear


def run():
    seeds = range(SEED0, SEED0 + N)
    with ThreadPoolExecutor(max_workers=8) as ex:
        steps = list(ex.map(one_step, [(s, r) for s in seeds for r in st.RANGES]))
        swings = list(ex.map(one_swing, [(s, c) for s in seeds for c in (0, 16383)]))
    rows, ok = [], True
    for rng in st.RANGES:
        over = [a[2] for s, r, a in steps if r == rng]
        ring = [a[3] for s, r, a in steps if r == rng]
        settle = [a[4] for s, r, a in steps if r == rng]
        passed = max(over) <= st.MAX_OVERSHOOT and max(ring) <= st.MAX_RING
        ok &= passed
        rows.append((f"Предел {ch.FULL[rng]}, линия 300 пФ: выброс, худший из {N}", f"{max(over):+.1f} % (от {min(over):+.1f})",
                     f"установление до 1 % до {st.fmt_t(max(settle))}, звон {max(ring):.2f} %" + ("" if passed else " — **не годится**")))
    v = {}
    for s, c, vl in swings:
        v.setdefault(s, {})[c] = vl
    worst = min(min(abs(x[0]), abs(x[16383])) for x in v.values()) * (1 - 0.05)
    ok &= worst >= 2.5
    rows.append((f"Размах линии, худший из {N} с ЦАП −5 %", f"±{worst:.3f} В", "нужно ±2,5 В (ТЗ 3.4)"))
    return {"name": f"Канал CH0 AFE: Монте-Карло всех R и C ({N} наборов)", "passed": ok,
            "limit": f"выброс ≤ {st.MAX_OVERSHOOT:g} %, звон ≤ {st.MAX_RING:g} %, размах ≥ ±2,5 В", "rows": rows}
