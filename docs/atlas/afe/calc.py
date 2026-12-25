"""Numbers of the AFE page, computed from the values in the schematic."""
import math

VREF, IFS_MIN = 1.2, 2e-3
RON_RANGE, RON_LINE, R4 = 125.0, 120.0, 200e6            # TMUX6111 and TMUX6112, typical at 0 V


def par(*a):
    return 1 / sum(1 / x for x in a)


def num(text):
    v = text.split()[0]
    return float(v.rstrip("kMRpnu")) * {"k": 1e3, "M": 1e6, "p": 1e-12, "n": 1e-9, "u": 1e-6}.get(v[-1], 1)


def compute(nl):
    r = lambda ref: num(nl.comp[ref]["value"])
    rs, rl, r4, r5 = r("R701"), r("R702"), r("R704"), r("R705")
    ifs = 32 * VREF / rs

    def node(code, ifs=ifs):
        ia, ib = ifs * code / 16384, ifs * (16383 - code) / 16384
        va = ia * par(rl, r4 + r5); vp = va * r5 / (r4 + r5); vb = (ib + vp / r4) / (1 / rl + 1 / r4)
        return dict(ia=ia, ib=ib, va=va, vb=vb, vset=vp - (vb - vp) * r5 / r4)

    vfs = node(16383)["vset"] * 16384 / 16383
    slsb = 2 / 4096 / (2 * r("R411") / r("R410"))
    ranges = []
    for name, res, cap, fs, lsb, ta in (("5 мА", "R708", "C724", 5e-3, 20 / 65536, 70e-6), ("50 мкА", "R709", "C705", 50e-6, 5 / 65536, 130e-6),
                                        ("500 нА", "R710", "C706", 500e-9, 5 / 65536, 130e-6), ("5 нА", None, "C707", 5e-9, 5 / 65536, 130e-6)):
        rv = r(res) if res else R4
        re = par(rv + RON_RANGE, R4) if res else R4
        ranges.append(dict(n=name, fs=fs, re=re, lsb=lsb, tau=rv * r(cap), ta=ta, short=14.9 / (re + RON_LINE), ufs=fs * re))
    return dict(ifs=ifs, node=node, vfs=vfs, slsb=slsb, ranges=ranges, worst_va=node(16383, 32 * 1.32 / (rs * .99))["va"],
                lm=(1.25 * (1 + r("R121") / r("R120")) + 50e-6 * r("R121"), 1.25 * (1 + r("R131") / r("R130")) + 65e-6 * r("R131")),
                buck=(.6 * (1 + r("R111") / r("R112")), .6 * (1 + r("R114") / r("R115"))), vx=.9 * r("R495") / (r("R494") + r("R495")))
