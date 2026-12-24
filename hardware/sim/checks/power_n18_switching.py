"""Power: cycle-by-cycle model of the -18 V inverting converter (TPS54560, peak current mode).

Independent of the averaged model: every switching period is computed. Start-up with the internal soft start,
load step, ripple before and after the filter, peak inductor current. Slope compensation is not in the datasheet:
half of the inductor down-slope is assumed.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from numba import njit

import smps

DT, FS = 10e-9, 400e3
TSS = 1024 / FS / 0.8                      # 10-90 % of the soft start takes 1024 periods


@njit(cache=True, nogil=True)
def sim(p, vin, i0, i1, tstep, tend, cla, every):
    beta, vref, gm, gps, ro, rc, cc, cp, ind, cce, epo, lf, cf, eda = p
    n = int(tend / DT); m = n // every
    out = np.zeros((m, 5)); per = int(round(1 / FS / DT))
    il = v1 = v2 = ifl = v3 = v4 = va = vcc = vcomp = 0.0
    c1, c2 = cce, 100e-6                    # before the filter: ceramics, polymer (epo)
    c3, c4 = cf + 1e-9, 100e-6              # slot side: ceramics, electrolytic (eda)
    on = False; slope = 0.5 * 18.5 / ind; ipk = 0.0
    for k in range(n):
        t = k * DT; ph = k % per
        io = i0 if t < tstep else i1
        if v3 < 1.0: io = io * v3           # the LDOs do not draw current from a dead rail
        if ph == 0: on = True
        lim = min(max(vcomp - 0.6, 0.0) * gps, 7.5)
        if on and ph > 13 and il + slope * ph * DT >= lim: on = False
        if ph > per - 14: on = False
        # output voltages are magnitudes of the negative rail; il > 0 always (non-synchronous)
        if on: il += (vin - 0.092 * il) / ind * DT; idc = 0.0
        else:
            idc = il; il = max(il - (v1 + 0.55 + 0.05 * il) / ind * DT, 0.0)
        if il > ipk: ipk = il
        i2 = (v1 - v2) / epo; v1 += (idc - i2 - ifl) / c1 * DT; v2 += i2 / c2 * DT
        ifl += (v1 - v3 - 0.018 * ifl) / lf * DT
        i4 = (v3 - v4) / eda; ila = 0.0
        if cla > 0: ila = (v3 - va) / 0.02; va += ila / cla * DT
        v3 += (ifl - io - i4 - ila) / c3 * DT; v4 += i4 / c4 * DT
        ref = min(vref, vref * t / 3.2e-3)
        ie = min(max(gm * (ref - beta * v1), -30e-6), 30e-6)
        irc = (vcomp - vcc) / rc; vcomp += (ie - irc - vcomp / ro) / cp * DT; vcc += irc / cc * DT
        if vcomp < 0: vcomp = 0.0
        if vcomp > 2.0: vcomp = 2.0
        if k % every == 0 and k // every < m:
            q = k // every; out[q, 0] = t; out[q, 1] = v1; out[q, 2] = v3; out[q, 3] = il; out[q, 4] = ipk
    return out


def case(r, vin, i0, i1, cla, ccer=5.5e-6, epo=0.03, eda=0.6):
    p = np.array([r.rbot / (r.rtop + r.rbot), r.vref, r.gm, r.gps, r.ro, r.rc, r.cc, r.cp, r.ind, r.ncer * ccer, epo, r.lf, r.ncer2 * ccer, eda])
    o = sim(p, float(vin), i0, i1, 0.020, 0.032, cla, 5)
    t, v1, v3, il, ipk = o.T
    pre = (t > 0.019) & (t < 0.020); end = t > 0.0318; post = t > 0.020
    v0 = v3[pre].mean(); ve = v3[end].mean()
    return dict(vin=vin, i1=i1, cla=cla, over=v3[t < 0.019].max() / v0 - 1, dev=max(v0 - v3[post].min(), v3[post].max() - v0), v=ve,
                r1=np.ptp(v1[end]), r3=np.ptp(v3[end]), ipk=il[post].max(), ipk0=ipk[t < 0.019].max())


def run():
    r = smps.rails()[1]
    cases = [(vin, i0, i1, cla) for vin in (18, 30) for i0, i1 in ((0.28, 0.60), (0.3, 1.2)) for cla in (0.0, 80e-6)]
    case(r, 24, 0.1, 0.1, 0.0)
    with ThreadPoolExecutor() as ex:
        res = list(ex.map(lambda a: case(r, *a), cases))
    small, big = [x for x in res if x["i1"] == 0.60], [x for x in res if x["i1"] == 1.2]
    ripple = max(x["r3"] for x in res); over = max(x["over"] for x in res); dev = max(x["dev"] for x in small); ipk = max(max(x["ipk"], x["ipk0"]) for x in res)
    rows = [("Напряжение под нагрузкой", f"−{min(x['v'] for x in res):.2f}…−{max(x['v'] for x in res):.2f} В", "вход 18 и 30 В, 0,6 и 1,2 А"),
            ("Выброс при пуске", f"{over * 100:.1f} %", "плавный пуск микросхемы"),
            ("Просадка: все 64 канала включают по 5 мА (+0,32 А)", f"{dev * 1e3:.0f} мВ", "худший случай"),
            ("Просадка при скачке 0,3 → 1,2 А", f"{max(x['dev'] for x in big) * 1e3:.0f} мВ", "для сведения"),
            ("Пульсации до фильтра", f"{max(x['r1'] for x in res) * 1e3:.0f} мВ", "от пика до пика, 400 кГц"),
            ("Пульсации у слота без карт AFE", f"{max(x['r3'] for x in res if not x['cla']) * 1e3:.1f} мВ", "от пика до пика"),
            ("Пульсации у слота с четырьмя AFE", f"{max(x['r3'] for x in res if x['cla']) * 1e3:.1f} мВ", "80 мкФ керамики на картах"),
            ("Наибольший ток дросселя", f"{ipk:.1f} А", "дроссель 8 А, ограничение микросхемы 7,5 А")]
    return {"name": "Питание: −18 В по тактам", "passed": bool(over < 0.05 and dev < 0.5 and ripple < 10e-3 and ipk < 8), "rows": rows,
            "limit": "выброс ≤ 5 %, просадка при +0,32 А ≤ 0,5 В, пульсации у слота ≤ 10 мВ, ток дросселя < 8 А"}
