"""AFE: Monte Carlo of channel CH0 on the 5 mA range with an empty line, 300 pF — the worst case of the overshoot.

The cell in the high-resistance state does not damp the loop. All R and C are drawn within their tolerance as in
afe_channel_mc; the second row shows the same sets with C704 at its old value, 2.2 pF, for information.
"""
import re
from concurrent.futures import ThreadPoolExecutor

import afe_channel_mc as mc
import afe_channel_step as st
import spice


def job(args):
    seed, old = args
    _, t, step = st.RANGES[1]
    name = f"afe_mc_open_{'old' if old else 'new'}_{seed}"
    text, out = st.deck(1, st.OPEN, mc.CL, t, step, name, None, None, mc.vary_for(seed))
    if old:
        text, n = re.subn(r"(?m)^(C+704 \S+ \S+ )(\S+)", lambda m: m[1] + f"{float(m[2]) * 2.2 / 4.7:.6g}", text)
        assert n == 1, "C704 not found"
    spice.run(name, text, timeout=150)
    return old, st.analyse(out, st.T0 + t / 4, st.T0 + t * 1.25)


def run():
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(job, [(s, o) for s in range(mc.SEED0, mc.SEED0 + mc.N) for o in (False, True)]))
    new, old = ([a for o, a in res if o == k] for k in (False, True))
    over, ring = max(a[2] for a in new), max(a[3] for a in new)
    ok = over <= st.MAX_OVERSHOOT and ring <= st.MAX_RING
    return {"name": f"Канал CH0 AFE: предел 5 мА, пустая линия 300 пФ, разброс деталей ({mc.N} наборов)", "passed": ok,
            "limit": f"выброс ≤ {st.MAX_OVERSHOOT:g} %, звон ≤ {st.MAX_RING:g} %", "rows": [
                ("Выброс, худший набор", f"{over:+.1f} % (от {min(a[2] for a in new):+.1f})", f"установление до 1 % до {st.fmt_t(max(a[4] for a in new))}, звон {ring:.2f} %"),
                ("То же с прежним C#04, 2,2 пФ (для сведения)", f"{max(a[2] for a in old):+.1f} %", "поэтому 31.12.2026 стало 4,7 пФ")]}
