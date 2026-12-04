"""AFE: can channel CH0 reach the working range ±2.5 V (spec 3.4) at the DAC end codes?

The DAC full-scale current has a ±5 % gain error with the internal reference (MS9714 datasheet),
so the nominal swing must reach 2.5 V / 0.95 = 2.63 V to cover a low-gain part.
"""
import afe_channel_dc as ch
import spice

GAIN_ERR = 0.05
NEED = 2.5


def run():
    out = {}
    for code in (0, 16383):
        ch_code = ch.code_for
        ch.code_for = lambda v, c=code: c
        try:
            f, text = ch.deck(1, 1e3, 0, 60e-6, 50e-9)
        finally:
            ch.code_for = ch_code
        out[code] = spice.run(f"afe_vset_{code}", text)["vl"]
    lo, hi = out[0], out[16383]
    worst = min(abs(lo), abs(hi)) * (1 - GAIN_ERR)
    rows = [("Напряжение линии, код 16383", f"{hi:+.4f} В", "номинальный ЦАП"),
            ("Напряжение линии, код 0", f"{lo:+.4f} В", ""),
            ("Худший случай, ЦАП с усилением −5 %", f"±{worst:.3f} В", f"нужно ±{NEED} В"),
            ("Запас сверх ±2,5 В в худшем случае", f"{worst / NEED * 100 - 100:+.1f} %",
             f"R701 = {ch.rset() / 1e3:g} кОм задаёт ток шкалы ЦАП" + ("; нужен меньший R701" if worst < NEED else ""))]
    return {"name": "Канал CH0 AFE: диапазон напряжения ±2,5 В (ТЗ 3.4)", "passed": worst >= NEED,
            "limit": "±2,5 В при ошибке усиления ЦАП −5 %", "rows": rows}
