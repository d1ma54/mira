"""Functional blocks of the channel for the diagram: which parts, where on the diagram, what it does."""
BLOCKS = [
    dict(id="dac", name="ЦАП", sub="MS9714 · U701", refs=["U701", "R701", "C701", "C702", "C703", "C722", "C723", "R702", "R703"],
         xy=(230, 230), text="14-разрядный ЦАП с токовым выходом. Код приходит по общей шине (DAC_A), обновление по такту. "
                             "Выходные токи IA и IB превращаются в напряжение на резисторах R702/R703 по 499 Ом."),
    dict(id="scale", name="Масштабирование", sub="OPA197 · U702", refs=["U702", "R704", "R705", "R706", "R707", "C704"],
         xy=(530, 230), text="Разностный каскад: VSET = 2,49 × (IA − IB) × 499 Ом. Даёт напряжение задания ±2,5 В для линии."),
    dict(id="amp", name="Усилитель канала", sub="OPA197 · U703", refs=["U703"],
         xy=(830, 230), text="Держит на линии напряжение VSET. Обратная связь берётся прямо с линии (SENSE через ключ линии), "
                             "поэтому падение на резисторе предела и ключах не влияет на напряжение ячейки."),
    dict(id="range", name="Пределы тока", sub="TMUX6111 · U704 + R708/R709/R710", refs=["U704", "R708", "R709", "R710", "C705", "C706", "C724", "R711", "R719", "C707"],
         xy=(1130, 230), text="Ток ячейки проходит через резистор предела: 1 кОм (5 мА), 20 кОм (50 мкА), 2 МОм (500 нА) "
                               "или 2 × 100 МОм (5 нА, все ключи разомкнуты). Ключ замкнут при логическом 0 на RNG."),
    dict(id="line", name="Ключ линии", sub="TMUX6112 · U705", refs=["U705", "R713", "R712"],
         xy=(1430, 230), text="CONN подключает канал к линии: узел F → LINE и обратную связь SENSE. BLEED разряжает линию на землю через 1 кОм."),
    dict(id="buf", name="Буфер узла F", sub="OPA197 · U706", refs=["U706"],
         xy=(1130, 540), text="Повторяет напряжение узла F (FB) для разностного усилителя и для охранных цепей, не нагружая узел малых токов."),
    dict(id="diff", name="Разностный усилитель", sub="OPA197 · U707", refs=["U707", "R714", "R715", "R716", "R717"],
         xy=(830, 540), text="I_FAST = OUT − FB: падение напряжения на резисторе предела, то есть ток ячейки × R предела."),
    dict(id="filt", name="Фильтр", sub="R718 · C708", refs=["R718", "C708"],
         xy=(530, 540), text="RC-фильтр 1 кОм / 1 нФ: I_SLOW для точного АЦП, I_FAST идёт на осциллограф без фильтра."),
]
TERMINALS = [
    dict(id="cell", name="Линия и ячейка", sub="через слот и Crossbar", net="LINE0", xy=(1700, 230)),
    dict(id="bus", name="Шина ЦАП", sub="DAC_A0–13, такт", net=None, xy=(-20, 230)),
    dict(id="scope", name="Осциллограф", sub="I_FAST, без фильтра", net="I_FAST0", xy=(230, 450)),
    dict(id="adc", name="Точный АЦП", sub="I_SLOW", net="I_SLOW0", xy=(230, 630)),
    dict(id="ctl", name="Регистры и ПЛИС", sub="RNG1–3, CONN, BLEED", net=None, xy=(1430, 450)),
]
# signal routes: current drawn = current INTO the "to" end (its pins on that net, or what leaves the card)
ROUTES = [
    dict(net="IA", frm="dac", to="scale", dy=-14), dict(net="IB", frm="dac", to="scale", dy=14),
    dict(net="VSET", frm="scale", to="amp"),
    dict(net="OUT", frm="amp", to="range"), dict(net="OUT", frm="amp", to="diff"),
    dict(net="F", frm="range", to="line"), dict(net="F", frm="range", to="buf"),
    dict(net="SENSE", frm="line", to="amp", via=[(1410, 112), (850, 112)]),
    dict(net="FB", frm="buf", to="diff"),
    dict(net="I_FAST0", frm="diff", to="filt"), dict(net="I_FAST0", frm="filt", to="scope"),
    dict(net="I_SLOW0", frm="filt", to="adc"),
    dict(net="LINE0", frm="line", to="cell"),
]
CONTROL = [("bus", "dac", "код и такт ЦАП"), ("ctl", "range", "RNG1–3, CONN, BLEED"), ("ctl", "line", None)]
POWER = ["P3_3VA", "P15V", "N15V"]
SIGNALS = sorted({r["net"] for r in ROUTES})
