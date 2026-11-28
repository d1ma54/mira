"""Placement suggestions learned from the parts that are already placed.

Select the parts that still have to be placed and run the action.  For each of
them the plugin looks for places in two ways:

- "как в ячейке": the same part of another channel (same last two digits of the
  reference, e.g. C817 for C917) that already sits in its own cell is carried
  over to this channel's cell: shifted by the cell pitch, or mirrored about the
  cell axis when the other channel is on the other side of the board;
- "развязка": a two-pad capacitor between a supply net and GND is put next to a
  supply pin of an IC of the same sheet, the way decoupling capacitors are
  already placed on this board (offsets learned from all placed capacitors).

Suggestions that land on another part are dropped.  Suggestions at the same
spot are merged into one numbered frame on User.Drawings.  Click a frame (its
number) on the board, pick a variant in the window and press "Поставить".
"""

from __future__ import annotations

import collections
import json
import os
import re
import traceback

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from kipy import KiCad  # noqa: E402
from kipy.board_types import BoardRectangle, BoardText, FootprintInstance  # noqa: E402
from kipy.geometry import Angle, Vector2  # noqa: E402
from kipy.proto.board.board_types_pb2 import BoardLayer  # noqa: E402

from mirror_common import LOG, log, norm_deg, other_side, pads_by_number, ref_of  # noqa: E402

TITLE = "Подсказать расстановку"
MARK_LAYER = BoardLayer.BL_Dwgs_User
FIRST_PAGE = 7               # AFE channel N has references on page N + 7
PREFS = os.path.join(os.path.expanduser("~"), ".cache", "kicad-mirror-tools", "prefs.json")
MARGIN = 250_000             # around pad centres when estimating a part's area
SAME_SPOT = 400_000          # suggestions closer than this share one frame
DECAP_REACH = 4_000_000      # a capacitor counts as decoupling a pin within 4 mm
PIN_HAS_CAP = 2_500_000      # pin already decoupled if a cap pad on its net is this close


# ---------------------------------------------------------------- board model

def page_of(ref: str):
    m = re.fullmatch(r"[A-Z]+(\d+)", ref)
    return int(m.group(1)) // 100 if m else None


def suffix_of(ref: str):
    m = re.fullmatch(r"([A-Z]+)(\d+)", ref)
    return (m.group(1), int(m.group(2)) % 100) if m else None


def is_gnd(net: str) -> bool:
    return net.upper().lstrip("/").startswith("GND") or net.upper() in ("AGND", "DGND", "PGND")


def is_supply(net: str) -> bool:
    n = net.lstrip("/")
    return bool(re.match(r"^[+-]\d", n)) or n.upper().startswith(("VCC", "VDD", "VEE", "VSS"))


class Cells:
    """Channel cells from the Cmts.User rectangles, left to right."""

    def __init__(self, board):
        rects = []
        for s in board.get_shapes():
            if isinstance(s, BoardRectangle) and s.layer == BoardLayer.BL_Cmts_User:
                x0, x1 = sorted((s.top_left.x, s.bottom_right.x))
                y0, y1 = sorted((s.top_left.y, s.bottom_right.y))
                if x1 - x0 > 10_000_000 and y1 - y0 > 30_000_000:
                    rects.append((x0, x1, y0, y1))
        self.rects = sorted(rects)

    def ok(self) -> bool:
        return len(self.rects) >= 8

    def channel(self, ref: str):
        p = page_of(ref)
        if p is None or not FIRST_PAGE <= p < FIRST_PAGE + 2 * len(self.rects):
            return None
        return p - FIRST_PAGE

    def cell(self, ch: int):
        return self.rects[ch % len(self.rects)]

    def axis(self, ch: int) -> int:
        x0, x1, _, _ = self.cell(ch)
        return (x0 + x1) // 2

    def side_back(self, ch: int) -> bool:
        return ch < len(self.rects)

    def learn_done(self, fps_all, share=0.8):
        """Channels whose parts mostly sit in their own cell: usable as patterns."""
        tot, ins = collections.Counter(), collections.Counter()
        for f in fps_all:
            ch = self.channel(ref_of(f))
            if ch is not None:
                tot[ch] += 1
                ins[ch] += self.inside(f)
        self.done = {ch for ch in tot if ins[ch] >= share * tot[ch]}
        return self.done

    def placed(self, fp) -> bool:
        """In place: inside its cell, or not a channel part at all."""
        return self.channel(ref_of(fp)) is None or self.inside(fp)

    def inside(self, fp: FootprintInstance) -> bool:
        ch = self.channel(ref_of(fp))
        if ch is None:
            return False
        x0, x1, y0, y1 = self.cell(ch)
        p = fp.position
        on_back = fp.layer == BoardLayer.BL_B_Cu
        return x0 <= p.x <= x1 and y0 <= p.y <= y1 and on_back == self.side_back(ch)


def pad_box(points, margin=MARGIN):
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    return (min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin)


def boxes_hit(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


# ---------------------------------------------------------------- suggestions

class Suggestion:
    def __init__(self, fp, kind, why, layer, pads, pos=None, angle=None):
        self.fp = fp              # the part to place
        self.kind = kind          # "cell" | "decap"
        self.why = why            # text for the list
        self.layer = layer        # copper side to place on
        self.pads = pads          # {pad number: wanted position}
        self.pos = pos            # exact footprint position, if known
        self.angle = angle        # exact orientation, if known
        pts = [p for v in pads.values() for p in v]
        self.box = pad_box(pts)
        self.centre = Vector2.from_xy((self.box[0] + self.box[2]) // 2, (self.box[1] + self.box[3]) // 2)


def load_prefs():
    try:
        with open(PREFS, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def save_pref(key):
    p = load_prefs()
    p[key] = p.get(key, 0) + 1
    os.makedirs(os.path.dirname(PREFS), exist_ok=True)
    with open(PREFS, "w", encoding="utf-8") as f:
        json.dump(p, f, ensure_ascii=False, indent=1)


def cell_suggestions(cells, fps_all, target):
    """Same part of other channels, carried over through the cell geometry."""
    out = []
    tref = ref_of(target)
    tch = cells.channel(tref)
    suf = suffix_of(tref)
    if tch is None or suf is None:
        return out
    for src in fps_all:
        r = ref_of(src)
        if r == tref or suffix_of(r) != suf:
            continue
        sch = cells.channel(r)
        if sch is None or sch not in cells.done or not cells.inside(src):
            continue
        flip = cells.side_back(sch) != cells.side_back(tch)
        ax_s, ax_t = cells.axis(sch), cells.axis(tch)

        def T(p, flip=flip, ax_s=ax_s, ax_t=ax_t):
            dx = p.x - ax_s
            return Vector2.from_xy(ax_t + (-dx if flip else dx), p.y)

        pads = {}
        for num, ps in pads_by_number(src).items():
            pads[num] = [T(p.position) for p in ps]
        layer = other_side(src.layer) if flip else src.layer
        a = src.orientation.degrees
        angle = norm_deg(180.0 - a) if flip else norm_deg(a)
        why = f"как {r} в CH{sch}" + (" (зеркально, другая сторона)" if flip else "")
        sg = Suggestion(target, "cell", why, layer, pads, T(src.position), angle)
        sg.rank = (flip, abs((sch % 8) - (tch % 8)))
        out.append(sg)
    out.sort(key=lambda s: s.rank)      # same side first, then the nearest cell
    return out


def ic_frame(ic_pads, pin):
    """Outward normal n and tangent t of the IC side the pin is on."""
    xs = [p.position.x for p in ic_pads]
    ys = [p.position.y for p in ic_pads]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    hx, hy = max((max(xs) - min(xs)) / 2, 1), max((max(ys) - min(ys)) / 2, 1)
    dx, dy = pin.x - cx, pin.y - cy
    if abs(dx) / hx >= abs(dy) / hy:
        n = (1 if dx >= 0 else -1, 0)
    else:
        n = (0, 1 if dy >= 0 else -1)
    t = (-n[1], n[0])
    return n, t


def learn_decaps(fps_all, cells):
    """Pattern counter: (u_pow, v_pow, u_gnd, v_gnd) in the pin frame, 10 µm grid."""
    ics = [f for f in fps_all if len(f.definition.pads) >= 5]
    pins_by_net = collections.defaultdict(list)
    for ic in ics:
        for p in ic.definition.pads:
            if p.net.name and is_supply(p.net.name):
                pins_by_net[p.net.name].append((ic, p))
    pats = collections.Counter()
    for c in fps_all:
        r = ref_of(c)
        pads = c.definition.pads
        if not r.startswith("C") or len(pads) != 2:
            continue
        if cells.channel(r) is not None and not cells.inside(c):
            continue
        nets = [p.net.name for p in pads]
        pw = [p for p in pads if is_supply(p.net.name)]
        gn = [p for p in pads if is_gnd(p.net.name)]
        if len(pw) != 1 or len(gn) != 1:
            continue
        pw, gn = pw[0], gn[0]
        best = None
        for ic, pin in pins_by_net.get(pw.net.name, []):
            if ic.layer != c.layer:
                continue
            d = ((pin.position.x - pw.position.x) ** 2 + (pin.position.y - pw.position.y) ** 2) ** 0.5
            if d <= DECAP_REACH and (best is None or d < best[0]):
                best = (d, ic, pin)
        if best is None:
            continue
        _, ic, pin = best
        n, t = ic_frame(ic.definition.pads, pin.position)
        sgn = -1 if c.layer == BoardLayer.BL_B_Cu else 1

        def uv(q):
            dx, dy = q.x - pin.position.x, q.y - pin.position.y
            return (round((dx * n[0] + dy * n[1]) / 10_000), round(sgn * (dx * t[0] + dy * t[1]) / 10_000))

        fpid = c.definition.id.name if hasattr(c.definition.id, "name") else ""
        pats[(fpid,) + uv(pw.position) + uv(gn.position)] += 1
        _ = nets
    return pats


def decap_suggestions(fps_all, target, pats, cells, top=3):
    out = []
    pads = target.definition.pads
    if not ref_of(target).startswith("C") or len(pads) != 2:
        return out
    pw = [p for p in pads if is_supply(p.net.name)]
    gn = [p for p in pads if is_gnd(p.net.name)]
    if len(pw) != 1 or len(gn) != 1 or not pats:
        return out
    pw, gn = pw[0], gn[0]
    page = page_of(ref_of(target))
    caps_on_net = []
    for c in fps_all:
        if c is target or not ref_of(c).startswith("C"):
            continue
        for p in c.definition.pads:
            if p.net.name == pw.net.name:
                caps_on_net.append(p.position)
    for ic in fps_all:
        if len(ic.definition.pads) < 5 or page_of(ref_of(ic)) != page or not cells.placed(ic):
            continue
        for pin in ic.definition.pads:
            if pin.net.name != pw.net.name:
                continue
            if any(((q.x - pin.position.x) ** 2 + (q.y - pin.position.y) ** 2) ** 0.5 < PIN_HAS_CAP
                   for q in caps_on_net):
                continue
            n, t = ic_frame(ic.definition.pads, pin.position)
            sgn = -1 if ic.layer == BoardLayer.BL_B_Cu else 1

            def P(u, v, pin=pin, n=n, t=t, sgn=sgn):
                u, v = u * 10_000, sgn * v * 10_000
                return Vector2.from_xy(int(pin.position.x + u * n[0] + v * t[0]),
                                       int(pin.position.y + u * n[1] + v * t[1]))

            mine = target.definition.id.name if hasattr(target.definition.id, "name") else ""
            same = [(k[1:], c) for k, c in pats.most_common() if k[0] == mine]
            other = collections.Counter()
            for k, c in pats.items():
                other[k[1:]] += c
            ranked = same[:top] or other.most_common(top)
            for k, ((up, vp, ug, vg), cnt) in enumerate(ranked):
                want = {pw.number: [P(up, vp)], gn.number: [P(ug, vg)]}
                why = (f"развязка {pw.net.name} у {ref_of(ic)}.{pin.number}, вариант {k + 1}"
                       f" (так стоят {cnt} конд. на плате)")
                out.append(Suggestion(target, "decap", why, ic.layer, want))
    return out


# ---------------------------------------------------------------- placing

def place(board, s: Suggestion) -> str | None:
    """Puts s.fp onto s.layer so that its pads land on s.pads (best fit)."""
    dst = board.get_items_by_id([s.fp.id])[0]
    if dst.layer != s.layer:
        try:
            board.flip_items([dst])
        except Exception:  # noqa: BLE001
            return (f"{ref_of(dst)}: этот KiCad не умеет переворачивать детали через API "
                    "(нужен 10.0.6+). Переверни её (F) и выбери снова.")
        dst = board.get_items_by_id([dst.id])[0]
    pts = [p for v in s.pads.values() for p in v]
    centre = s.pos or Vector2.from_xy(sum(p.x for p in pts) // len(pts), sum(p.y for p in pts) // len(pts))
    angles = [s.angle] if s.angle is not None else []
    angles += [a for a in (0.0, 90.0, 180.0, -90.0) if a not in angles]
    best = None
    for a in angles:
        dst.position = centre
        dst.orientation = Angle.from_degrees(a)
        board.update_items([dst])
        dst = board.get_items_by_id([dst.id])[0]
        got = pads_by_number(dst)
        err = 0
        for num, want in s.pads.items():
            have = [p.position for p in got.get(num, [])]
            for w in want:
                err += min((((h.x - w.x) ** 2 + (h.y - w.y) ** 2) ** 0.5 for h in have), default=1e9)
        if best is None or err < best[0]:
            best = (err, a)
        if err < 20_000 * len(pts):
            return None
    dst.position = centre
    dst.orientation = Angle.from_degrees(best[1])
    board.update_items([dst])
    return None


# ---------------------------------------------------------------- UI

class App:
    def __init__(self):
        self.kicad = KiCad()
        self.board = self.kicad.get_board()
        self.slots = []        # {"sugs": [Suggestion], "ids": [kiid], "centre": Vector2, "box": tuple}
        self.cur = None
        self.placed = 0
        self._build_ui()
        self._compute()
        GLib.timeout_add(300, self._poll)

    def _build_ui(self):
        w = Gtk.Window(title=TITLE)
        w.set_keep_above(True)
        w.set_default_size(520, 360)
        w.connect("destroy", self._on_close)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(12)
        self.head = Gtk.Label(xalign=0)
        self.head.set_line_wrap(True)
        self.info = Gtk.Label(xalign=0)
        self.info.set_line_wrap(True)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("номер рамки, Enter")
        self.entry.connect("activate", lambda *_: self._on_entry())
        self.store = Gtk.ListStore(str)
        self.view = Gtk.TreeView(model=self.store)
        self.view.append_column(Gtk.TreeViewColumn("Что поставить", Gtk.CellRendererText(), text=0))
        self.view.connect("row-activated", lambda *_: self._on_place())
        sw = Gtk.ScrolledWindow()
        sw.set_vexpand(True)
        sw.add(self.view)
        btns = Gtk.Box(spacing=6)
        self.b_place = Gtk.Button(label="Поставить")
        self.b_place.connect("clicked", lambda *_: self._on_place())
        b_again = Gtk.Button(label="Обновить подсказки")
        b_again.connect("clicked", lambda *_: self._compute())
        b_close = Gtk.Button(label="Закрыть")
        b_close.connect("clicked", lambda *_: self.win.destroy())
        for b in (self.b_place, b_again, b_close):
            btns.pack_start(b, False, False, 0)
        for x in (self.head, self.entry, sw, self.info, btns):
            box.pack_start(x, x is sw, x is sw, 0)
        w.add(box)
        self.win = w
        w.show_all()

    def _say(self, t):
        self.info.set_text(t)

    # ---------------------------------------------- suggestions
    def _compute(self):
        try:
            self._clear_marks()
            sel = [i for i in self.board.get_selection() if isinstance(i, FootprintInstance)]
            if sel:
                self.targets = sel
            elif not getattr(self, "targets", None):
                self.head.set_markup("<b>Выдели на плате детали, которые нужно расставить,</b> "
                                     "и нажми «Обновить подсказки».")
                return
            self.board.clear_selection()
            fps_all = list(self.board.get_footprints())
            by_id = {f.id.value: f for f in fps_all}
            targets = [by_id[t.id.value] for t in self.targets if t.id.value in by_id]
            cells = Cells(self.board)
            if cells.ok():
                cells.learn_done(fps_all)
            pats = learn_decaps(fps_all, cells) if cells.ok() else collections.Counter()
            occupied = []   # (box, layer, id) of parts already in place
            tid = {t.id.value for t in targets}
            for f in fps_all:
                if f.id.value in tid:
                    continue
                pts = [p.position for p in f.definition.pads]
                if pts:
                    occupied.append((pad_box(pts, 150_000), f.layer))
            prefs = load_prefs()
            sugs = []
            for t in targets:
                cand = (cell_suggestions(cells, fps_all, t) if cells.ok() else []) + \
                    (decap_suggestions(fps_all, t, pats, cells) if cells.ok() else [])
                free = [s for s in cand
                        if not any(lay == s.layer and boxes_hit(s.box, b) for b, lay in occupied)]
                free.sort(key=lambda s: -prefs.get(s.kind, 0))
                sugs += free
            # merge suggestions at the same spot
            self.slots = []
            for s in sugs:
                for sl in self.slots:
                    c = sl["centre"]
                    if sl["layer"] == s.layer and abs(c.x - s.centre.x) < SAME_SPOT and abs(c.y - s.centre.y) < SAME_SPOT:
                        if not any(x.fp.id.value == s.fp.id.value and x.why == s.why for x in sl["sugs"]):
                            sl["sugs"].append(s)
                        break
                else:
                    self.slots.append({"sugs": [s], "ids": [], "centre": s.centre, "box": s.box,
                                       "layer": s.layer})
            for i, sl in enumerate(self.slots):
                self._draw(i)
            n_parts = len({s.fp.id.value for sl in self.slots for s in sl["sugs"]})
            none = [ref_of(t) for t in targets
                    if not any(s.fp.id.value == t.id.value for sl in self.slots for s in sl["sugs"])]
            self.head.set_markup(f"<b>{len(self.slots)} мест для {n_parts} деталей.</b> "
                                 "Кликни номер рамки на плате (или впиши его), выбери вариант "
                                 "и нажми «Поставить».")
            self._say(("Без подсказки: " + " ".join(none)) if none else "")
            self.cur = None
            self.store.clear()
        except Exception:  # noqa: BLE001
            self._error()

    def _draw(self, i):
        sl = self.slots[i]
        if sl["ids"]:
            self.board.remove_items_by_id(sl["ids"])
            sl["ids"] = []
        if not sl["sugs"]:
            return
        x0, y0, x1, y1 = sl["box"]
        r = BoardRectangle()
        r.layer = MARK_LAYER
        r.top_left = Vector2.from_xy(x0, y0)
        r.bottom_right = Vector2.from_xy(x1, y1)
        r.attributes.stroke.width = 120_000 if i == self.cur else 50_000
        t = BoardText()
        t.layer = MARK_LAYER
        t.value = str(i + 1)
        t.position = Vector2.from_xy((x0 + x1) // 2, (y0 + y1) // 2)
        t.attributes.size = Vector2.from_xy(500_000, 500_000)
        t.attributes.stroke_width = 80_000
        sl["ids"] = [m.id for m in self.board.create_items([r, t])]

    def _clear_marks(self):
        ids = [i for sl in self.slots for i in sl["ids"]]
        if ids:
            try:
                self.board.remove_items_by_id(ids)
            except Exception:  # noqa: BLE001
                pass
        for sl in self.slots:
            sl["ids"] = []

    # ---------------------------------------------- choose
    def _select_slot(self, i):
        old, self.cur = self.cur, i
        for j in {old, i} - {None}:
            if j < len(self.slots):
                self._draw(j)
        self.store.clear()
        for s in self.slots[i]["sugs"]:
            self.store.append([f"{ref_of(s.fp)} — {s.why}"])
        if self.slots[i]["sugs"]:
            self.view.set_cursor(Gtk.TreePath(0))
        self._say(f"Рамка {i + 1}: вариантов {len(self.slots[i]['sugs'])}.")

    def _poll(self):
        try:
            if not self.slots:
                return True
            sel = self.board.get_selection()
            if not sel:
                return True
            ids = {getattr(x.id, "value", None) for x in sel}
            for i, sl in enumerate(self.slots):
                if any(k.value in ids for k in sl["ids"]):
                    self.board.clear_selection()
                    self._select_slot(i)
                    break
        except Exception:  # noqa: BLE001
            log(traceback.format_exc())
        return True

    def _on_entry(self):
        t = self.entry.get_text().strip()
        self.entry.set_text("")
        if t.isdigit() and 1 <= int(t) <= len(self.slots):
            self._select_slot(int(t) - 1)
        else:
            self._say(f"Нет рамки {t}.")

    def _on_place(self):
        try:
            if self.cur is None:
                self._say("Сначала выбери рамку.")
                return
            model, it = self.view.get_selection().get_selected()
            if it is None:
                return
            k = model.get_path(it).get_indices()[0]
            s = self.slots[self.cur]["sugs"][k]
            err = place(self.board, s)
            if err:
                self._say(err)
                return
            save_pref(s.kind)
            self.placed += 1
            done = s.fp.id.value
            placed_box = pad_box([p.position for p in self.board.get_items_by_id([s.fp.id])[0].definition.pads], 150_000)
            for i, sl in enumerate(self.slots):
                before = len(sl["sugs"])
                sl["sugs"] = [x for x in sl["sugs"] if x.fp.id.value != done
                              and not (x.layer == s.layer and boxes_hit(x.box, placed_box))]
                if len(sl["sugs"]) != before:
                    self._draw(i)
            self.cur = None
            self.store.clear()
            self._say(f"{ref_of(s.fp)} поставлена ({s.why}). Отменить: Ctrl+Z в KiCad.")
        except Exception:  # noqa: BLE001
            self._error()

    def _on_close(self, *_):
        self._clear_marks()
        Gtk.main_quit()

    def _error(self):
        tb = traceback.format_exc()
        log(tb)
        self._say("Ошибка, подробности в " + LOG + "\n" + tb.strip().splitlines()[-1])


def main():
    try:
        App()
    except Exception:  # noqa: BLE001
        log(traceback.format_exc())
        d = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
                              text="Не удалось подключиться к KiCad. Подробности в " + LOG)
        d.run()
        return
    Gtk.main()


if __name__ == "__main__":
    main()
