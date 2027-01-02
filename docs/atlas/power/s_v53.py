"""+5 V and +3.3 V: two equal converters, one function for both"""
import tones as T
from common import caption, grip, halt, inside, meter, probe, row
from draw import CODE, ROLE, Sheet

V5 = dict(k="v5", mid=T.M5, zap="D205", top2="11 В", lim="U207", la="R219", lb="R220", lc="R221", ri="R222", rt="R223", ci="C233", ct="C234", cv="C235", co="C236", ov="5,49 В", uv="4,1 В", amp="4 А", v="5 В", bus="+5V", raw=T.P5, sw=T.SW5, u="U201", cin="C201 C202 C203", cb="C206", l="L201", bank="C208 C209 C210 C211 C212", r="R205", m="U202", cm="C214", cout="C213", tvs="D106", top="R202", low="R203", ff="C207", vcc="C204", ss="C205", bias="R215", cbias="C229", en="R213", pd="R201", pg="R204", tp="TP104", tpg="TP201",
          lamp="D201", rl="R206", EN="EN_5V", PG="PG_5V", duty=.21, lv=".21", a0="vcc", g="U205", gs="R217", gc="C231", dio="D203", sn="Net-(U205-SENSE)", top_="5,45 В")
V3 = dict(k="v3", mid=T.M3, zap="D206", top2="10 В", lim="U208", la="R224", lb="R225", lc="R226", ri="R227", rt="R228", ci="C237", ct="C238", cv="C239", co="C240", ov="3,59 В", uv="2,9 В", amp="3,3 А", v="3,3 В", bus="+3V3", raw=T.P3, sw=T.SW3, u="U203", cin="C215 C216 C217", cb="C220", l="L202", bank="C222 C223 C224 C225 C226", r="R211", m="U204", cm="C228", cout="C227", tvs="D107", top="R208", low="R209", ff="C221", vcc="C218", ss="C219", bias="R216", cbias="C230", en="R214", pd="R207", pg="R210", tp="TP105", tpg="TP202",
          lamp="D202", rl="R212", EN="EN_3V3", PG="PG_3V3", duty=.14, lv=".14", a0="sda", g="U206", gs="R218", gc="C232", dio="D204", sn="Net-(U206-SENSE)", top_="3,6 В")


def way(q):
    """from 24 V to the slot on one line, and the meter under its shunt"""
    u, y = q["u"], 25; say = {u: "Преобразователь:|быстро включает|и выключает 24 В", q["l"]: "Дроссель:|сглаживает толчки", q["r"]: "По нему|меряют ток", q["m"]: "Меряет ток|и напряжение", q["lim"]: "Отсечка:|лишнее не пустит"}
    s = Sheet(q["k"] + "a", 120, 77, say, {u: 2, q["l"]: 3, q["lim"]: 4}, low=.96); a, b, c = q["cin"].split(); B = q["bank"].split()
    s.port((9.5, y), "24 В", "l", "+24V", big=1, step=1)
    row(s, 14, y, 4.5, a, b, c); caption(s, 18.5, y, "Запас у входа", f"{a}, {b} · 10 мкФ", f"{c} · 100 нФ")
    s.chip(u, 29, y - 7, 17, 21, l="PVIN@7", r="SW@7", b="PGND@6.6", title="t", partial=1, knife="PVIN SW PGND"); s.knives(u, 35.6, 40.2, y, y + 14)
    s.part(q["l"], 57.5, y, "h", "t")
    row(s, 65, y, 3.8, *B); caption(s, 72.6, y, "Делают ровным", f"{B[0]}–{B[-1]}", "5 по 47 мкФ")
    s.part(q["r"], 86, y, "h", "t"); row(s, 93.6, y, 1, q["cout"]); caption(s, 93.6, y, "Запас", q["cout"], "47 мкФ"); g = q["lim"]; s.chip(g, 98.2, y - 4, 9.3, 8, l="IN@4:_", r="OUT@4:_", title="t", val="", partial=1, knife="IN OUT"); s.knife(g, 99.2, 106.4, y)
    s.port((112, y), q["v"], "r", q["bus"], big=1, step=5, sub="в слот")
    s.wire((9.5, y), f"{u}.PVIN", main=1); s.wire(f"{u}.SW", f"{q['l']}.1", main=1); s.wire(f"{q['l']}.2", f"{q['r']}.1", main=1); s.wire(f"{q['r']}.2", f"{g}.IN", main=1); s.wire(f"{g}.OUT", (112, y), main=1)
    s.gnd(f"{u}.PGND")
    s.arrow(26, y); s.arrow(51.5, y); s.arrow(62.6, y)
    px, py, al = meter(s, q["m"], q["cm"], 66, 45, y, 41.5, w=33, off=(16, 24, 30), to=36.5, far=109.7); s.port((px, py), "отключить|24 В", "r", al, sub="на входе карты")
    s.scope(5, 3, 17, "1", "Ровные 24 В", "", "+24V", top="24"); s.scope(53, 3, 17, "pulses", "Толчки: то 24 В, то 0", "400 тысяч раз в секунду", q["sw"], top="24", duty=q["duty"]); s.scope(99, 3, 17, q["lv"], f"Ровные {q['v']}", "", q["bus"], top="24")
    s.legend(4, 74.8, "gnd", "aon")
    return s


def start(q):
    """on, off and slowly: what comes to the chip from outside; the choke behind it is one box"""
    u = q["u"]; s = Sheet(q["k"] + "b", 117, 62, {}); y = 14; stop = s.pins_of[q["dio"], "2"]; l, r = 47, 71; on = {stop, s.full(q["EN"])}; slow = s.pins_of[q["ss"], "1"]; s.tone = lambda n: "sigb" if n in on else "sigc" if n == slow else T.tone(n)
    s.chip(u, l, 8, r - l, 43, l="PVIN@6 EN@18 SS/TRK@37.5:=плавный_старт", r="SW@6", b="AGND/EP@12", role="Преобразователь", title=23, partial=1, knife="PVIN SW"); s.knife(u, l + 2, r - 2, y, click=1); s.note((l + r) / 2, y + 3.5, "выключатель щёлкает", a="middle", size=CODE)
    s.port((37, y), "24 В", "l", "+24V", big=1); s.wire((37, y), f"{u}.PVIN", main=1)
    e = 26; s.port((14.5, e), "включить", "l", q["EN"], sub="от контроллера"); s.part(q["en"], 30.5, e, "h", "t", "Чтобы «стоп» был|сильнее команды"); s.part(q["pd"], 18.8, e + 8.5, "v", "l", "Держит ноль,|пока нет команды"); s.wire((14.5, e), f"{q['en']}.1"); s.wire(f"{q['pd']}.1", (None, e)); s.wire(f"{q['en']}.2", f"{u}.EN"); s.gnd(f"{q['pd']}.2")
    halt(s, 43.7, e, 20.9, 29.6, f"«Стоп»: защита {q['g']}", f"на выходе больше|{q['top_']} — замкнёт|этот провод на ноль", q["k"] + "c"); s.arrow(25, e)
    s.part(q["ss"], 39.4, 50.2, "v", "l", "Включает плавно,|за 0,01 секунды"); s.wire(f"{u}.SS/TRK", (39.4, None), f"{q['ss']}.1"); s.gnd(f"{q['ss']}.2", f"{u}.AGND/EP")
    s.wire(f"{u}.SW", (83.4, None), main=1); s.labels.append((s.at(f"{u}.SW"), q["sw"])); s.arrow(78, y); s.block(83.4, y - 4.6, 19.4, 9.2, f"Дроссель {q['l']}", f"из толчков|делает {q['v']}", to=q["k"] + "a", z=1); s.line(T.tone(q["bus"]), (102.8, y), (108, y), main=1, arrows=((105.8, y, "r"),)); s.port((108, y), q["v"], "r", q["bus"], big=1, sub="в слот"); s.ports.pop()
    s.legend(4, 59.5, "gnd")
    return s


def own(q):
    """what the chip itself lives on: inside it makes about 3 V for itself, first from the input, then from the finished output"""
    u = q["u"]; s = Sheet(q["k"] + "e", 117, 64, {}); y = 14; l, r = 21, 55; b, m, x = 44, 54, 100; c, f, w = 38, 29, 9.4
    own_, back = s.pins_of[q["vcc"], "1"], s.pins_of[q["bias"], "1"]; s.tone = lambda n: "sigc" if n == own_ else T.tone(q["raw"]) if n == back else T.tone(n)
    s.chip(u, l, 8, r - l, 48, l="PVIN@6", r=f"SW@6 VCC@{f - 8}:_ BIAS@{b - 8}:=от_выхода", b="AGND/EP@17", role="Преобразователь", title=38.4, partial=1, knife="PVIN SW BIAS"); s.knife(u, l + 2, r - 2, y, click=1); s.note(c, y - 3.4, "выключатель щёлкает", a="middle", size=CODE)
    s.port((11.5, y), "24 В", "l", "+24V", big=1); s.wire((11.5, y), f"{u}.PVIN", main=1); s.gnd(f"{u}.AGND/EP")
    inside(s, "v24", (24, y), (24, f), (c - w, f), arrow=(c - w - 1.5, f, "r")); inside(s, T.tone(q["raw"]), (r, b), (c, b), (c, f + 3), arrow=(c, f + 6.4, "u")); inside(s, "sigc", (c + w, f), (r, f)); s.note(25.2, f - 4.6, "сначала", size=CODE, cls="say"); s.note(c + 1.5, b - 3.2, "потом", size=CODE, cls="say")
    s.inner.append(f'<g class="t-sigc"><rect x="{(c - w) * 10:.0f}" y="{(f - 3) * 10:.0f}" width="{w * 20:.0f}" height="60" rx="5" style="fill:var(--body);stroke:var(--c);stroke-width:2.2"/></g>'); s.note(c, f - .4, "Своё питание: 3 В", a="middle", cls="role", size=ROLE, bold=600); s.note(c, f + 1.7, "для схем внутри", a="middle", cls="say", size=CODE)
    s.wire(f"{u}.SW", (x - 9.7, None), main=1); s.labels.append((s.at(f"{u}.SW"), q["sw"])); s.arrow(75, y); s.block(x - 9.7, y - 4.6, 19.4, 9.2, f"Дроссель {q['l']}", f"из толчков|делает {q['v']}", to=q["k"] + "a", z=1); s.line(T.tone(q["raw"]), (x, y + 4.6), (x, b), main=1, arrows=((x, 30, "d"),)); s.wire((x, b), (x, m), main=1); s.port((x, m), q["v"], "b", q["raw"], big=1)
    s.part(q["vcc"], 64, f + 3.6, "v", "r", "Запас 3 В"); s.wire(f"{u}.VCC", (64, None), f"{q['vcc']}.1"); s.arrow(60.2, f); s.gnd(f"{q['vcc']}.2")
    s.part(q["bias"], 86, b, "h", "b", f"Готовые {q['v']}|питают {u}"); s.wire(f"{u}.BIAS", f"{q['bias']}.1"); s.wire(f"{q['bias']}.2", (x, None)); s.arrow(94, b, "l"); s.arrow(76, b, "l"); row(s, 64, b, 1, q["cbias"]); s.note(66.2, b + 5.2, f"Запас {q['v']}", cls="role", size=ROLE, bold=600); s.note(66.2, b + 7.2, f"{q['cbias']} · 1 мкФ", cls="code")
    s.legend(4, 61.5, "gnd"); s.tints(77, 61.5, (own_, "своё питание, 3 В"))
    return s


def hold(q):
    """the switch of the chip while the push lasts"""
    s = Sheet(q["k"] + "f", 117, 56.5, {}); up = s.pins_of[q["cb"], "1"]; s.tone = lambda n: "sigc" if n == up else T.tone(n)
    grip(s, q["u"], "PVIN", "SW", "BOOT", q["cb"], "+24V", 3, f"Дроссель {q['l']}", f"из толчков|делает {q['v']}", q["k"] + "a"); s.labels.append((s.at(f'{q["u"]}.SW'), q["sw"])); s.tints(24, 54, ("+24V", "24 В"), (q["sw"], "толчки, сейчас 24 В"), (up, "27 В: держат выключатель")); return s


def volts(q):
    """the loop: a small part of the output goes back to the chip, and it corrects"""
    u = q["u"]; s = Sheet(q["k"] + "d", 117, 66, {}); fb = s.pins_of[u, "12"]; s.tone = lambda n: "sigb" if n == fb else T.tone(n); y = 15; l, r, x = 22, 46, 87; f = 32
    s.port((14, y), "24 В", "l", "+24V", big=1); s.chip(u, l, 8, r - l, 49, l="PVIN@7", r=f"SW@7 FB@{f - 8} PGOOD@42", b="AGND/EP@12", role="Преобразователь", title=15, partial=1, knife="PVIN SW"); s.wire((14, y), f"{u}.PVIN", main=1); s.knife(u, l + 2, r - 2, y, click=1); s.note((l + r) / 2, y + 3.5, "выключатель щёлкает", a="middle", size=CODE)
    s.part(q["l"], 57, y, "h", "t", "Дроссель"); s.part(q["r"], 73, y, "h", "t", "Датчик|тока"); s.wire(f"{u}.SW", f"{q['l']}.1", main=1); s.wire(f"{q['l']}.2", f"{q['r']}.1", main=1); s.port((106, y), q["v"], "r", q["mid"], big=1, sub=f"через {q['lim']}|в слот", to=q["k"] + "g"); s.wire(f"{q['r']}.2", (106, y), main=1); s.arrow(50.6, y); s.arrow(82, y); s.arrow(101, y)
    s.part(q["top"], x, 23, "v", "l", ""); s.part(q["low"], x, 41, "v", "l", ""); s.wire((x, y), f"{q['top']}.1"); s.wire(f"{q['top']}.2", f"{q['low']}.1"); s.wire(f"{u}.FB", (x, None)); s.gnd(f"{q['low']}.2"); s.note(x + 1.6, 33, f"Два резистора:|из {q['v']} делают 1 В", cls="role", size=ROLE, bold=600, step=1.95)
    s.part(q["ff"], 96, 23, "v", "r", "Сразу передаёт|быстрые скачки"); s.wire(f"{q['ff']}.1", (None, y)); s.wire(f"{q['ff']}.2", (None, 28.5), (x, None)); s.arrow(68, f, "l"); s.note(68, f - 2.1, "сейчас 1 В: всё верно", a="middle", cls="role", size=ROLE, bold=600); s.note(68, f + 2.9, "меньше — U" + u[1:] + " добавит, больше — убавит", a="middle", size=CODE)
    g = 50; s.part(q["pg"], 56, g - 4.5, "v-", "r", "Держит 3,3 В,|пока всё в норме"); s.vcc(f"{q['pg']}.2", "дежурные 3,3 В" if q["k"] == "v3" else "3,3 В"); s.wire(f"{q['pg']}.1", (56, g)); s.wire(f"{u}.PGOOD", (92, None)); s.port((92, g), f"{q['v']} в норме", "r", q["PG"], sub="контроллеру|и схеме STOP"); probe(s, q["tpg"], 83, g, "b"); s.gnd(f"{u}.AGND/EP")
    s.legend(4, 63.5, "gnd", "aon")
    return s


def guard(q):
    """the watch over the output that works without the program: one line stops the converter and the 24 V at the input"""
    u, g, k = q["u"], q["g"], q["gs"]; s = Sheet(q["k"] + "c", 117, 66, {}); y = 21; stop = s.full("EFUSE_SHDN_N"); s.tone = lambda n: "sigb" if n == stop else T.tone(s.pins_of[q["gs"], "2"]) if n == s.pins_of[g, "3"] else T.tone(n)
    s.port((18, y), f"{q['v']}|с дросселя", "l", q["raw"], big=1, sub=f"выход {u}"); s.part(q["zap"], 22, y + 9.5, "u", "l", f"Срезает всплеск|до {q['top2']}"); s.wire(f"{q['zap']}.K", (None, y)); s.gnd(f"{q['zap']}.A"); s.part(k, 29.3, y, "h-", "t", "Чтобы вход|не сгорел"); s.wire((18, y), f"{k}.2")
    s.chip(g, 42, 12, 26, 22, l=f"SENSE@9 SET@17:=выбор_предела", r="OV@9", t="VDD@6", b="GND@13", title="", val="", partial=1); s.wire(f"{k}.1", f"{g}.SENSE")
    s.note(55.5, 19.6, f"Больше|{q['top_']}?", a="middle", cls="role", size=2, bold=600, step=2.4); s.note(55.5, 25.6, f"{g} · TPS3702", a="middle", cls="code")
    s.wire(f"{g}.VDD", (None, 7)); s.vcc((48, 7), "дежурные 3,3 В" if q["k"] == "v3" else "3,3 В"); s.part(q["gc"], 37, 10, "v", "l", f"Запас для {g}"); s.wire((48, 7), (37, None), f"{q['gc']}.1"); s.gnd(f"{q['gc']}.2", f"{g}.GND")
    s.wire(f"{g}.SET", (37.5, None)); s.gnd((37.5, 29)); s.note(35.6, 32.8, f"на земле:|предел {q['top_']}", a="middle", size=CODE)
    s.wire(f"{g}.OV", (94, None)); s.port((94, y), "отключить 24 В|на входе", "r", "EFUSE_SHDN_N", sub="это сделает U101", to="in2"); s.note(81, y - 3.2, "ноль на проводе:|команда «стоп»", a="middle", cls="role", size=ROLE, bold=600, step=1.95)
    e = 49; s.part(q["dio"], 76, 35, "u", "r", "Утягивает «включить»|к нулю"); s.wire(f"{q['dio']}.K", (None, y)); s.wire(f"{q['dio']}.A", (None, e))
    s.port((22, e), "включить", "l", q["EN"], sub="от контроллера"); s.part(q["en"], 62, e, "h", "t", "Чтобы «стоп» был|сильнее команды"); s.wire((22, e), f"{q['en']}.1"); s.chip(u, 90, 41, 20, 15, l="EN@8", title="", val="", partial=1); s.note(101, 44.5, "Преобразователь", a="middle", cls="role", size=ROLE, bold=600); s.note(101, 46.4, f"{u}: делает {q['v']}", a="middle", cls="code"); s.wire(f"{q['en']}.2", f"{u}.EN")
    s.legend(4, 63.5, "gnd", "aon")
    return s


def cut(q):
    """the limiter: a switch in the line to the slot that opens by itself when there are too many volts or amperes"""
    g = q["lim"]; s = Sheet(q["k"] + "g", 120, 80, {}, low=.9); y = 15; l, r = 60, 82; a, b, c = (s.pins_of[g, n] for n in ("1", "2", "9"))
    s.port((12, y), q["v"], "l", q["mid"], big=1, sub="от датчика|тока "+q["r"]); s.chip(g, l, 10, r - l, 59, l="IN@5 EN/UVLO@15 OVLO@26 DVDT@37 ILM@49", r="OUT@5 PGTH@17 PG@30 ITIMER@43", b="GND@11.5", role="Отсечка", title=20, val="", partial=1, knife="IN OUT"); s.knife(g, l + 2, r - 2, y); s.note((l + r) / 2, y + 3.6, "пропускает ток,|пока всё в норме", a="middle", size=CODE, step=1.8, cls="say")
    s.wire((12, y), f"{g}.IN", main=1); s.arrow(54, y)
    s.part(q["rl"], 15, y + 9.5, "v", "l", "", val=""); s.part(q["lamp"], 15, y + 18, "d", "l", f"Огонёк:|{q['v']} сделаны", val=""); s.wire(f"{q['rl']}.1", (None, y)); s.wire(f"{q['rl']}.2", f"{q['lamp']}.A"); s.gnd(f"{q['lamp']}.K")
    row(s, 22, y, 1, q["ci"]); s.words2(22, y + 11.6, "Запас", f"{q['ci']}|100 нФ", a="middle")
    x = 42; s.part(q["la"], x, 20, "v", "l", ""); s.part(q["lb"], x, 30.5, "v", "l", ""); s.part(q["lc"], x, 41, "v", "l", ""); s.wire((x, y), f"{q['la']}.1"); s.wire(f"{q['la']}.2", f"{q['lb']}.1"); s.wire(f"{g}.EN/UVLO", (x, None)); s.wire(f"{q['lb']}.2", f"{q['lc']}.1"); s.wire(f"{g}.OVLO", (x, None)); s.gnd(f"{q['lc']}.2")
    s.note(x + 2, 22, f"Меньше {q['uv']}:|не включает", cls="role", size=ROLE, bold=600, step=1.95); s.note(x + 2, 33, f"Больше {q['ov']}:|отключает", cls="role", size=ROLE, bold=600, step=1.95)
    s.part(q["cv"], 54, 50, "v", "l", "Включает|плавно"); s.wire(f"{g}.DVDT", (54, None), f"{q['cv']}.1"); s.gnd(f"{q['cv']}.2")
    s.part(q["ri"], 57, 62, "v", "l", f"Предел тока:|{q['amp']}"); s.wire(f"{g}.ILM", (57, None), f"{q['ri']}.1"); s.gnd(f"{q['ri']}.2", f"{g}.GND")
    s.port((113, y), q["v"], "r", q["bus"], big=1, sub="в слот"); s.wire(f"{g}.OUT", (113, y), main=1); s.arrow(92, y); s.part(q["rt"], 87, 21, "v", "r", "", ""); s.wire(f"{q['rt']}.1", (None, y)); s.wire(f"{g}.PGTH", (87, None), f"{q['rt']}.2"); s.words2(83.2, 31, f"Есть ли {q['v']}", f"{q['rt']} · 390 кОм")
    row(s, 98.5, y, 1, q["co"]); s.note(98.5, y + 12.6, f"{q['co']}|1 мкФ", a="middle", cls="code"); s.part(q["tvs"], 107.8, y + 3, "u", "b", "Срезает|всплески", val=""); s.gnd(f"{q['tvs']}.A"); probe(s, q["tp"], 103.2, y)
    s.port((97, 40), f"{q['v']} в норме", "r", q["PG"], sub="контроллеру|и схеме STOP"); s.wire(f"{g}.PG", (97, 40))
    s.part(q["ct"], 89, 57, "v", "r", "Терпит рывок тока|до 0,002 секунды"); s.wire(f"{g}.ITIMER", (89, None), f"{q['ct']}.1"); s.gnd(f"{q['ct']}.2")
    s.legend(4, 77.5, "gnd"); return s


def make():
    return [way(V5), start(V5), own(V5), hold(V5), volts(V5), guard(V5), cut(V5), way(V3), start(V3), own(V3), hold(V3), volts(V3), guard(V3), cut(V3)]
