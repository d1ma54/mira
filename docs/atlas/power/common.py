"""Pieces that several sheets share, so that equal things look equal on every page"""
import re

from draw import CODE, ROLE


def caption(s, x, y, title, *codes):
    """one caption for capacitors that do the same work; y is the line they hang on"""
    y += 9.6 / s.low; s.note(x, y, title, a="middle", cls="role", size=ROLE, bold=600, step=1.95); s.note(x, y + 1.95 * (title.count("|") + 1) / s.low, "|".join(codes), a="middle", cls="code")


def row(s, x, y, step, *refs, d="v"):
    """capacitors side by side under a line at the height y, each to the ground"""
    for i, r in enumerate(refs):
        flip = s.net(r, "1") == "GND"; s.part(r, x + step * i, y + 3, "v-" if flip else "v", "", ""); s.gnd(f"{r}.{1 if flip else 2}")


def meter(s, m, cap, x, y, line, top, w=22, off=(8, 14, 18.5), to=28, role=None, alert=0, far=0):
    """the chip that reads the shunt above it: three wires up to the line, its supply on the left, its words on the right"""
    a0, a1 = s.net(m, "2"), s.net(m, "1"); aon = s.full("+3V3_AON"); left = "VS@6.5" + "".join(f" {n}@{6.5 + 4 * (i + 1)}" for i, n in enumerate([n for n, q in (("A0", a0), ("A1", a1)) if q == aon])); low = [n for n, q in (("A0", a0), ("A1", a1)) if q == "GND"] + ["GND"]
    data = a0 not in (aon, "GND"); right = "SDA@6 SCL@12 ALERT@18.5" if not data else "SDA@5.5 A0@9 SCL@13.2 ALERT@20.2"; b = " ".join(f"{n}@{w / 2 + (i - (len(low) - 1) / 2) * 6.5:g}" for i, n in enumerate(low)); h = 23 if not data else 24
    if alert:
        right = re.sub(r"ALERT@[\d.]+", f"ALERT@{alert}", right); h = alert + 4.5
    own = s.net(m, "8") != s.net(m, "9") and not far                                          # the voltage is read at another place than the current
    s.chip(m, x, y, w, h, t=f"IN+@{off[0]} IN-@{off[1]}" + ("" if own else f" VBUS@{off[2]}"), l=left + (" VBUS@19" if own else ""), r=right, b=b, title=9.5, role=role)
    s.wire(f"{m}.IN+", (None, line)); s.wire(f"{m}.IN-", (None, line)); own or s.wire(f"{m}.VBUS", (None, top), (far or x + off[1], None), *([(None, line)] if far else []))
    cx = x - 7; s.part(cap, cx, y + 9.5, "v", "l", "Запас"); s.wire(f"{m}.VS", (cx, None)); s.vcc((cx, y + 6.5)); s.gnd(f"{cap}.2", *[f"{m}.{n}" for n in low])
    for i, n in enumerate([n for n in ("A0", "A1") if f"{n}@" in left]):
        s.wire(f"{m}.{n}", (x - 3.5, None), (None, y + 6.5))
    px = x + to
    if data:
        s.wire(f"{m}.A0", (x + w + 2, None), (None, y + 5.5))
    a = [q.rsplit("@", 1) for q in right.split()]; at = {n: y + float(v) for n, v in a}
    for n, word, net, sub in (("SDA", "числа", "MON_SDA", "контроллеру"), ("SCL", "такт", "MON_SCL", "от контроллера")):
        s.wire(f"{m}.{n}", (px, None)); s.port((px, at[n]), word, "r", net, sub=sub, inn=n == "SCL")
    alert = s.net(m, "3"); s.wire(f"{m}.ALERT", (px, None)); return px, at["ALERT"], alert


def inside(s, tone, *P, arrow=None):
    """a line that runs inside a chip, over its body; P: corners (None keeps the last value), arrow: (x, y, direction)"""
    Q = []
    for x, y in P:
        Q.append((Q[-1][0] if x is None else x, Q[-1][1] if y is None else y))
    s.inner = getattr(s, "inner", []); s.inner.append(f'<g class="net t-{tone}"><path class="thin" d="M{"L".join(f"{x * 10:.1f} {y * 10:.1f}" for x, y in Q)}"/>' + (f'<path class="arr" d="{s.head(*arrow)}"/>' if arrow else "") + "</g>")


def knob(x, y0, y1, open=1):
    """a switch that stands upright, drawn by hand: from y0 to y1"""
    return f'<path class="knife" d="M{x * 10:.0f} {y1 * 10:.0f}L{(x + 1.7 * open) * 10:.0f} {(y0 + .4 * open) * 10:.0f}"/><circle cx="{x * 10:.0f}" cy="{y0 * 10:.0f}" r="4.6"/><circle cx="{x * 10:.0f}" cy="{y1 * 10:.0f}" r="4.6"/>'


def halt(s, x, y, x0, top, title, words, to, tone="sigb"):
    """a guard from another page that pulls a wire to zero: a box with a switch to the ground. x: where the switch stands, y: the wire it hangs on, x0 and top: the corner of the box"""
    h = 9 + 1.85 * (words.count("|") - 1); low = top + h; s.line(tone, (x, y), (x, top), dots=((x, y),)); s.solid.append(([x0, top, x + 2.3, low], title))
    t = s.text(x0 + 1.2, top + 2.9, title, ROLE, "bt", "start", 600) + "".join(s.text(x0 + 1.2, top + 5.1 + 1.85 * i, q, CODE, "bw", "start", 400) for i, q in enumerate(words.split("|")))
    s.over.append(f'<g class="block t-sig go" data-to="{to}"><rect class="bb" x="{x0 * 10:.0f}" y="{top * 10:.0f}" width="{(x + 2.3 - x0) * 10:.0f}" height="{h * 10:.0f}" rx="5"/>{t}</g><g class="net t-{tone}"><path class="thin" d="M{x * 10:.0f} {top * 10:.0f}V{(top + h / 2 - 2) * 10:.0f}"/></g><g class="inside">{knob(x, top + h / 2 - 2, top + h / 2 + 1.4)}</g><g class="net t-gnd"><path class="thin" d="M{x * 10:.0f} {(top + h / 2 + 1.4) * 10:.0f}V{(low + 1) * 10:.0f}"/></g><path class="gnd" d="M{(x - 1) * 10:.0f} {(low + 1) * 10:.0f}H{(x + 1) * 10:.0f}L{x * 10:.0f} {(low + 2) * 10:.0f}z"/>')


def grip(s, u, vin, sw, boot, cap, v, more, choke, words, to):
    """the switch while the push lasts: the capacitor stands on the wire of the pushes and gives a few volts more than this wire has"""
    y, l, r, g, top = 16, 30, 64, 33, 7; c = (l + r) / 2
    s.chip(u, l, top, r - l, 41, l=f"{vin}@{y - top}", r=f"{sw}@{y - top} {boot}@{g - top}:=запас", role="Преобразователь", title=32, partial=1, knife=f"{vin} {sw} {boot}"); (xl, tl), (xr, tr) = s.sides(u, y); s._in(u, [(tl, xl, c - 3, y), (tr, c + 3, xr, y)], [], None, [], ()); s.inner.append(f'<g class="inside"><circle cx="{c * 10 - 30:.0f}" cy="{y * 10:.0f}" r="8"/><circle cx="{c * 10 + 30:.0f}" cy="{y * 10:.0f}" r="8"/><path class="knife" style="stroke-width:7;stroke-linecap:round" d="M{c * 10 - 40:.0f} {y * 10 + 12.5:.1f}H{c * 10 + 40:.0f}"/></g>'); s.note(c, y - 4.4, "Выключатель замкнут:", a="middle", size=ROLE, cls="role", bold=600); s.note(c, y - 2.3, "идёт толчок", a="middle", size=CODE, cls="say")
    s.port((14, y), "24 В", "l", v, big=1); s.wire((14, y), f"{u}.{vin}", main=1); s.arrow(23, y)
    s.wire(f"{u}.{sw}", (95, None), main=1); s.block(95, y - 4.6, 19.4, 9.2, choke, words, to=to, z=1); s.arrow(91.5, y); s.note(78, y - 1.5, "сейчас 24 В", a="middle", cls="role", size=ROLE, bold=600)
    s.part(cap, 82, (y + g) / 2, "v-", "r", f"Запас {more} В:|заряжен в паузу"); s.wire(f"{u}.{boot}", (82, None), f"{cap}.1"); s.wire((82, y), f"{cap}.2"); s.note(73, g - 1.4, f"24 + {more} = {24 + more} В", a="middle", cls="role", size=ROLE, bold=600)
    inside(s, "sigc", (r, g), (c, g), (c, y + 3), arrow=(c, y + 2.9, "u")); s.note((r + 82) / 2, g + 2.6, f"в паузу отсюда|заряжают {cap}", a="middle", size=CODE, cls="say", step=1.8); s.note(c - 1.2, y + 7, "держит|включённым", a="end", size=CODE, cls="say", step=1.8)
    s.legend(4, 54, way=0); return s


def probe(s, ref, x, y, side="t"):
    """a place for the probe on a wire: the circle above it or, with b, below it"""
    s.part(ref, x, y, "v" if side == "t" else "v-", side, "", val="")
