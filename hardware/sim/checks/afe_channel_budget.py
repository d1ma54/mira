"""AFE: error budget of channel CH0 from datasheet figures — noise, charge injection, temperature.

These are calculations, not SPICE: ngspice cannot find the DC operating point of the TI model, so
.noise is not available, and the switch models have no charge injection. Every figure states its
source. Values come from the schematic (range resistors, compensation capacitors).
"""
import math

import afe_channel_dc as ch
import kicad2spice as k2s

K, T, Q = 1.380649e-23, 298.15, 1.602e-19
# Datasheet figures
OPA197_EN = 5.5e-9        # V/sqrt(Hz) at 1 kHz
OPA197_IN = 1.5e-15       # A/sqrt(Hz), input current noise (typical)
TMUX_QINJ = 0.6e-12       # C per switch, charge injection of TMUX6112 (line) and TMUX6111 (range), CL 1 nF, Vs 0 V
TMUX_LEAK = {25: (5e-12, 20e-12)}     # A per terminal of either switch, typ and max at 25 C; 85 C max 140 pA
RNG_RON = (120.0, 135.0)  # ohm: range switch TMUX6111 at +-15 V, Vs 0 V, typ and max at 25 C
RNG_DRIFT, RNG_FLAT = 0.0052, 23.0    # 1/C at Vs 0 V; ohm, change of Ron over Vs = -10...+10 V, typ (max 33)
LEAK_DOUBLING = 18.0      # C: TMUX6112 typ 5 pA at 25 C -> ~50 pA at 85 C, i.e. x2 every ~18 C
# Terminals whose leakage ends up in the measured current on the 5 nA range: the loop holds the line
# voltage, so any current injected at F, the line or SENSE returns through 200 MOhm.
# TMUX6112: S1 (F), D1/D2 (line), S2 (SENSE), S3 (bleed, via 1 kOhm to the line) = 5; TMUX6111: D1, D2, D4 = 3.
# The inputs of U703 (SENSE) and U706 (F) take their bias current from the same nodes: OPA197, 5 pA typ, 20 pA max at 25 C.
N_TMUX, N_RNG, N_OPA = 5, 3, 2
FS = {1: 5e-3, 2: 50e-6, 3: 500e-9, 4: 5e-9}


def run():
    nl = k2s.load(ch.SCH)
    val = lambda ref: k2s.parse_value(nl[ref].value)[0]
    R = {1: val("R708"), 2: val("R709"), 3: val("R710"), 4: val("R711") + val("R719")}   # 5 nA: 2 x 100 MOhm in series
    C = {1: 0.0, 2: val("C705"), 3: val("C706") or 0.0, 4: 0.0}
    cf4 = val("C707")
    rows = []

    # 1. Noise on the 5 nA range: thermal noise of 200 MOhm, amplifier current noise, shot noise of leakage,
    #    amplifier voltage noise driving the line capacitance. Bandwidth set by 200 MOhm x C707.
    bw = 1 / (2 * math.pi * R[4] * cf4)
    nbw = bw * math.pi / 2
    i_r = math.sqrt(4 * K * T / R[4])
    i_shot = math.sqrt(2 * Q * 4 * TMUX_LEAK[25][0])
    i_white = math.sqrt(i_r ** 2 + 2 * OPA197_IN ** 2 + i_shot ** 2)
    for cl in (30e-12, 300e-12):
        i_c = OPA197_EN * 2 * math.pi * cl * math.sqrt(bw ** 3 / 3)
        tot = math.sqrt(i_white ** 2 * nbw + i_c ** 2)
        avg = tot / math.sqrt(max(1, 10e-3 * 2 * nbw))    # averaging 10 ms
        rows.append((f"Шум, предел 5 нА, линия {cl * 1e12:g} пФ", f"{tot * 1e12:.2f} пА СКЗ в полосе {bw:.0f} Гц",
                     f"{avg * 1e12:.2f} пА при усреднении 10 мс; 200 МОм дают {i_r * 1e15:.1f} фА/√Гц"))

    # 2. Charge injection
    for cl in (10e-12, 30e-12, 100e-12):
        rows.append((f"Скачок линии при отключении (Hi-Z), линия {cl * 1e12:g} пФ", f"{2 * TMUX_QINJ / cl * 1e3:.0f} мВ",
                     "TMUX6112, на линию размыкаются два ключа по 0,6 пКл; линия остаётся с этим напряжением"))
    for rng in (2, 3, 4):
        q_t = TMUX_QINJ / FS[rng]
        rows.append((f"Переключение на предел {ch.FULL[rng]}: заряд ключа TMUX6111", f"{TMUX_QINJ * 1e12:g} пКл",
                     f"равно полному току предела за {q_t * 1e6:.2g} мкс; выбрасывается в узел F, контур его отрабатывает"))

    # 3. Leakage vs temperature on the 5 nA range: 5 line-switch and 3 range-switch terminals reach F / line.
    def leak(temp, which):
        f = 2 ** ((temp - 25) / LEAK_DOUBLING)
        return (N_TMUX + N_RNG + N_OPA) * TMUX_LEAK[25][which] * f
    for which, name in ((0, "типовые"), (1, "гарантированный максимум")):
        l25, l45, l70 = leak(25, which), leak(45, which), leak(70, which)
        drift = leak(55, which) - leak(45, which)
        rows.append((f"Утечки на пределе 5 нА, {name}", f"{l25 * 1e12:.2g} / {l45 * 1e12:.2g} / {l70 * 1e12:.2g} пА при 25 / 45 / 70 °C",
                     f"после калибровки при 45 °C уход +10 °C даёт {drift * 1e12:.2g} пА = {drift / FS[4] * 100:.2g} % шкалы"))

    # 4. Range switch Ron is inside the measured resistance (R + Ron): its change with voltage and temperature.
    for rng in (1, 2):
        tot = R[rng] + RNG_RON[0]
        d_tol, d_temp, d_flat = (RNG_RON[1] - RNG_RON[0]) / tot, RNG_RON[0] * RNG_DRIFT * 10 / tot, RNG_FLAT / tot
        rows.append((f"Ron ключа предела, предел {ch.FULL[rng]}", f"{d_tol * 100:.2g} % разброс от детали к детали",
                     f"калибруется; уход ≈ {d_temp * 100:.2g} % на 10 °C, от напряжения на выходе ±10 В до {d_flat * 100:.2g} % (поправка по U_out)"))

    # 5. Current bandwidth on each range (range resistor x its capacitor)
    for rng in (2, 3, 4):
        c = C[rng] if rng != 4 else cf4
        tau = R[rng] * c
        rows.append((f"Постоянная времени тока, предел {ch.FULL[rng]}", f"{tau * 1e6:.3g} мкс",
                     f"{nl['C705' if rng == 2 else 'C706' if rng == 3 else 'C707'].value} на {R[rng]:.3g} Ом"))
    return {"name": "Канал CH0 AFE: шум, инжекция заряда, температура (расчёт по даташитам)", "passed": True,
            "limit": "оценка, без нормы до решения ТЗ 3.9", "rows": rows}
