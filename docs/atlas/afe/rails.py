"""Supplies for the tab «Цепи»: the tree from the slot to the chips, what a tester must show and what stands in front of every rail.

The page builds from it the table «что должно быть и где мерить» and the list «если здесь пусто». Values are those of the walk «Питание».
"""
RAILS = [  # net, depth in the tree, what must be there, current, the part in front of it, its kind, other points worth a look: (net, value, what it is)
    ("Net-(FB101-Pad1)", 0, "+18 В", "", "J101", "slot", ()),
    ("Net-(D101-K)", 1, "+18 В", "76 мА, до 172 мА", "FB101", "bead", ()),
    ("Net-(D105-K)", 2, "+15 В", "", "U106", "ldo", (("Net-(U106-ADJ)", "13,7 В", "вывод ADJ"),)),
    ("+15V", 3, "+15 В", "", "R123", "bead", ()),                          # a resistor in the line is shown the way a bead is
    ("Net-(FB102-Pad1)", 0, "−18 В", "", "J101", "slot", ()),
    ("Net-(D102-A)", 1, "−18 В", "76 мА, до 172 мА", "FB102", "bead", ()),
    ("Net-(U107-VOUT)", 2, "−15 В", "", "U107", "ldo", (("Net-(U107-ADJ)", "−13,8 В", "вывод ADJ"),)),
    ("-15V", 3, "−15 В", "", "R133", "bead", ()),
    ("Net-(FB103-Pad1)", 0, "+5 В", "", "J101", "slot", ()),
    ("+5V", 1, "+5 В", "553 мА, до 696 мА", "FB103", "bead", ()),
    ("+1V1", 2, "1,1 В", "150 мА, до 350 мА, оценка", "U101", "buck", (("Net-(U101-EN)", "5 В", "разрешение EN"), ("Net-(U101-FB)", "0,6 В", "обратная связь FB"))),
    ("+1V8", 2, "1,8 В", "558 мА, до 638 мА", "U102", "buck", (("Net-(U102-EN)", "5 В", "разрешение EN"), ("Net-(U102-FB)", "0,6 В", "обратная связь FB"))),
    ("Net-(D410-K2)", 3, "1,8 В", "", "FB401", "bead", ()),
    ("Net-(C468-Pad1)", 3, "1,8 В", "", "FB402", "bead", ()),
    ("Net-(D510-K2)", 3, "1,8 В", "", "FB501", "bead", ()),
    ("Net-(C568-Pad1)", 3, "1,8 В", "", "FB502", "bead", ()),
    ("+3.3VA", 2, "3,3 В", "192 мА, до 240 мА", "U105", "ldo", ()),
    ("/Precise ADCs/AVCC_A", 2, "5 В", "около 43 мА", "FB301", "bead", ()),
    ("/Precise ADCs/AVCC_B", 2, "5 В", "около 43 мА", "FB302", "bead", ()),
    ("Net-(FB104-Pad1)", 0, "+3,3 В", "", "J101", "slot", ()),
    ("+3V3", 1, "+3,3 В", "330 мА, до 470 мА", "FB104", "bead", ()),
    ("+2V5", 2, "2,5 В", "60 мА, до 110 мА", "U103", "ldo", ()),
    ("Net-(C210-Pad1)", 3, "2,5 В", "", "FB201", "bead", ()),
    ("+2V8", 2, "2,8 В", "234 мА, до 270 мА", "U104", "ldo", ()),
]


def data(nets, src, supply, index):
    """[net, depth, volts, current, part, kind, parent rail, pins of the part on the parent, contacts or pins that feed the net, points]; stops if the schematic is different"""
    pins = {n: [(a, b) for a, b, _ in q] for n, q in nets.items()}; out, last = [], {}
    assert {r[0] for r in RAILS} == supply - {"GND"}, ("supplies", {r[0] for r in RAILS} ^ (supply - {"GND"}))
    for k, (n, depth, volt, amp, part, kind, points) in enumerate(RAILS):
        last[depth] = k; up = last[depth - 1] if depth else -1; feed = sorted(src[n], key=lambda q: (len(q[1]), q[1]))
        front = [b for a, b in pins[RAILS[up][0]] if a == part] if depth else []
        if kind == "buck":                                                  # the switch feeds the coil, the coil feeds the rail
            coil = feed[0][0]; assert len(feed) == 1 and any({part, coil} <= {a for a, _ in q} for m, q in pins.items() if m not in supply), (n, feed)
        else:
            assert {a for a, _ in feed} == {part}, (n, feed)
        assert front or not depth, (n, "is not fed from", RAILS[up][0]); assert all(any(a in (part, feed[0][0]) for a, _ in pins[m]) for m, *_ in points), n
        out.append([index[n], depth, volt, amp, part, kind, up, front, [".".join(q) for q in feed], [[index[m], v, t] for m, v, t in points]])
    return out
