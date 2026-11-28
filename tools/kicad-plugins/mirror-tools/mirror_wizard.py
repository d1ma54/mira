"""Step-by-step mirror placement with a small window next to the PCB editor.

1. Pattern: select the placed parts on the board (plus their tracks and vias,
   if they should be mirrored too) or type their references, press "Взять".
2. Centre: select an IC, a via, a pad's footprint or a graphic line, or type a
   reference; choose a vertical or horizontal axis and the side.
3. Numbered frames appear on User.Drawings at the mirrored places.
4. For the highlighted frame click the part on the board (or type its
   reference): it is placed at once and the next frame is highlighted.
5. "Готово": tracks and vias of the pattern are mirrored, frames are removed.

Every placement is its own undo step (Ctrl+Z in KiCad).
"""

from __future__ import annotations

import re
import traceback

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

from kipy import KiCad  # noqa: E402
from kipy.board_types import (  # noqa: E402
    ArcTrack,
    BoardRectangle,
    BoardSegment,
    BoardText,
    FootprintInstance,
    Track,
    Via,
)
from kipy.geometry import Angle, Vector2  # noqa: E402
from kipy.proto.board.board_types_pb2 import BoardLayer  # noqa: E402
from kipy.proto.common.types.enums_pb2 import KOT_PCB_FOOTPRINT  # noqa: E402

from mirror_common import (  # noqa: E402
    LOG,
    copper_nets,
    log,
    mirror_copper,
    mm,
    norm_deg,
    other_side,
    pads_by_number,
    ref_of,
    same_point,
)

TITLE = "Зеркально относительно центра"
MARK_LAYER = BoardLayer.BL_Dwgs_User


class Wizard:
    def __init__(self):
        self.kicad = KiCad()
        self.board = self.kicad.get_board()
        self.src_fps: list[FootprintInstance] = []
        self.src_copper: list = []
        self.centre: Vector2 | None = None
        self.vertical = True
        self.flip = False
        self.slots: list[dict] = []   # {src, mark_ids, dst}
        self.cur = 0
        self.history: list[int] = []
        self.step = "src"
        self._build_ui()
        self._show_step()

    # ------------------------------------------------------------ geometry
    def M(self, p: Vector2) -> Vector2:
        c = self.centre
        if self.vertical:
            return Vector2.from_xy(2 * c.x - p.x, p.y)
        return Vector2.from_xy(p.x, 2 * c.y - p.y)

    def mirror_angle(self, a: float) -> float:
        return norm_deg(180.0 - a if self.vertical else -a)

    # ------------------------------------------------------------ UI
    def _build_ui(self):
        w = Gtk.Window(title=TITLE)
        w.set_keep_above(True)
        w.set_default_size(440, 320)
        w.connect("destroy", self._on_close)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_border_width(12)
        self.head = Gtk.Label(xalign=0)
        self.head.set_line_wrap(True)
        self.info = Gtk.Label(xalign=0)
        self.info.set_line_wrap(True)
        self.info.set_selectable(True)
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text("номера через пробел, например C903 C922")
        self.entry.connect("activate", lambda *_: self._on_take())
        self.opts = Gtk.Box(spacing=12)
        self.rb_v = Gtk.RadioButton.new_with_label_from_widget(None, "вертикальная ось")
        self.rb_h = Gtk.RadioButton.new_with_label_from_widget(self.rb_v, "горизонтальная ось")
        self.cb_flip = Gtk.CheckButton(label="на обратную сторону")
        for x in (self.rb_v, self.rb_h, self.cb_flip):
            self.opts.pack_start(x, False, False, 0)
        self.listbox = Gtk.Label(xalign=0)
        self.listbox.set_line_wrap(True)
        sw = Gtk.ScrolledWindow()
        sw.set_vexpand(True)
        sw.add(self.listbox)
        btns = Gtk.Box(spacing=6)
        self.b_take = Gtk.Button(label="Взять")
        self.b_take.connect("clicked", lambda *_: self._on_take())
        self.b_next = Gtk.Button(label="Далее")
        self.b_next.connect("clicked", lambda *_: self._on_next())
        self.b_skip = Gtk.Button(label="Пропустить")
        self.b_skip.connect("clicked", lambda *_: self._advance())
        self.b_undo = Gtk.Button(label="Отменить последнюю")
        self.b_undo.connect("clicked", lambda *_: self._on_undo())
        self.b_done = Gtk.Button(label="Готово")
        self.b_done.connect("clicked", lambda *_: self._on_done())
        self.b_close = Gtk.Button(label="Закрыть")
        self.b_close.connect("clicked", lambda *_: self.win.destroy())
        for b in (self.b_take, self.b_next, self.b_skip, self.b_undo, self.b_done, self.b_close):
            btns.pack_start(b, False, False, 0)
        for x in (self.head, self.entry, self.opts, self.info, sw, btns):
            box.pack_start(x, x is sw, x is sw, 0)
        w.add(box)
        self.win = w
        w.show_all()

    def _show_step(self):
        s = self.step
        self.opts.set_visible(s == "axis")
        self.b_take.set_visible(s in ("src", "axis", "assign"))
        self.b_take.set_label("Поставить" if s == "assign" else "Взять")
        self.b_next.set_visible(s in ("src", "axis"))
        for b in (self.b_skip, self.b_undo, self.b_done):
            b.set_visible(s == "assign")
        self.b_close.set_visible(s == "done")
        self.entry.set_visible(s != "done")
        self.entry.set_text("")
        if s == "src":
            self.head.set_markup("<b>1. Образец.</b> Выдели на плате уже расставленные детали "
                                 "(и их дорожки и переходные, если их тоже отразить) "
                                 "или впиши номера. Потом «Взять» и «Далее».")
            self.entry.set_placeholder_text("номера через пробел, например C903 C922")
        elif s == "axis":
            self.head.set_markup("<b>2. Центр.</b> Выдели микросхему, переходное или линию "
                                 "(или впиши номер микросхемы) и нажми «Взять». "
                                 "Выбери ось и сторону, потом «Далее».")
            self.entry.set_placeholder_text("номер микросхемы, например U901")
        elif s == "assign":
            self.head.set_markup("<b>3. Расстановка.</b> На плате рамки с номерами — зеркальные места. "
                                 "Для места со стрелкой ▶ кликни деталь на плате или впиши её номер "
                                 "и Enter. Деталь встанет сразу.")
            self.entry.set_placeholder_text("номер детали для места ▶, Enter")
            self._refresh_list()
        elif s == "done":
            self.head.set_markup("<b>Готово.</b>")

    def _say(self, text: str):
        self.info.set_text(text)

    # ------------------------------------------------------------ helpers
    def _fps_by_ref(self):
        return {ref_of(f): f for f in self.board.get_footprints()}

    def _refs_from_entry(self):
        return [t.upper() for t in re.split(r"[\s,;]+", self.entry.get_text().strip()) if t]

    def _selection(self):
        return list(self.board.get_selection())

    # ------------------------------------------------------------ steps
    def _on_take(self):
        try:
            if self.step == "src":
                self._take_src()
            elif self.step == "axis":
                self._take_axis()
            elif self.step == "assign":
                refs = self._refs_from_entry()
                if refs:
                    fp = self._fps_by_ref().get(refs[0])
                    if fp is None:
                        self._say(f"{refs[0]} на плате нет")
                    else:
                        self._assign(fp)
                    self.entry.set_text("")
        except Exception:  # noqa: BLE001
            self._error()

    def _take_src(self):
        refs = self._refs_from_entry()
        if refs:
            by = self._fps_by_ref()
            miss = [r for r in refs if r not in by]
            self.src_fps = [by[r] for r in refs if r in by]
            self.src_copper = []
            note = f" Нет на плате: {' '.join(miss)}." if miss else ""
        else:
            sel = self._selection()
            self.src_fps = [i for i in sel if isinstance(i, FootprintInstance)]
            self.src_copper = [i for i in sel if isinstance(i, (Track, ArcTrack, Via))]
            note = ""
        self._say(f"Образец: {' '.join(ref_of(f) for f in self.src_fps) or '—'}; "
                  f"дорожек и переходных: {len(self.src_copper)}.{note}")

    def _take_axis(self):
        refs = self._refs_from_entry()
        c = None
        what = ""
        if refs:
            fp = self._fps_by_ref().get(refs[0])
            if fp:
                c, what = fp.position, refs[0]
        else:
            for it in self._selection():
                if isinstance(it, FootprintInstance):
                    c, what = it.position, ref_of(it)
                elif isinstance(it, Via):
                    c, what = it.position, "переходное"
                elif isinstance(it, BoardSegment):
                    c = Vector2.from_xy((it.start.x + it.end.x) // 2, (it.start.y + it.end.y) // 2)
                    what = "линия"
                    if abs(it.start.y - it.end.y) < abs(it.start.x - it.end.x):
                        self.rb_h.set_active(True)
                    else:
                        self.rb_v.set_active(True)
                if c is not None:
                    break
        if c is None:
            self._say("Не нашёл центр: выдели микросхему, переходное или линию, или впиши номер.")
            return
        self.centre = c
        self._say(f"Центр: {what}, x = {mm(c.x)}, y = {mm(c.y)} мм.")

    def _on_next(self):
        try:
            if self.step == "src":
                if not self.src_fps:
                    self._take_src()
                if not self.src_fps:
                    self._say("Нет деталей образца.")
                    return
                self.step = "axis"
            elif self.step == "axis":
                if self.centre is None:
                    self._take_axis()
                if self.centre is None:
                    return
                self.vertical = self.rb_v.get_active()
                self.flip = self.cb_flip.get_active()
                self._make_slots()
                self.step = "assign"
                self.board.clear_selection()
                GLib.timeout_add(300, self._poll)
            self._show_step()
        except Exception:  # noqa: BLE001
            self._error()

    # ------------------------------------------------------------ marks
    def _mark_items(self, slot, n, current):
        pts = [self.M(p.position) for p in slot["src"].definition.pads]
        xs = [p.x for p in pts]
        ys = [p.y for p in pts]
        pad = 350_000
        r = BoardRectangle()
        r.layer = MARK_LAYER
        r.top_left = Vector2.from_xy(min(xs) - pad, min(ys) - pad)
        r.bottom_right = Vector2.from_xy(max(xs) + pad, max(ys) + pad)
        r.attributes.stroke.width = 120_000 if current else 50_000
        t = BoardText()
        t.layer = MARK_LAYER
        t.value = ("▶" if current else "") + str(n)
        t.position = Vector2.from_xy((min(xs) + max(xs)) // 2, min(ys) - pad - 350_000)
        t.attributes.size = Vector2.from_xy(500_000, 500_000)
        t.attributes.stroke_width = 80_000
        return [r, t]

    def _draw_slot(self, i):
        s = self.slots[i]
        if s["mark_ids"]:
            self.board.remove_items_by_id(s["mark_ids"])
            s["mark_ids"] = []
        if s["dst"] is None:
            made = self.board.create_items(self._mark_items(s, i + 1, i == self.cur))
            s["mark_ids"] = [m.id for m in made]

    def _make_slots(self):
        self.slots = [{"src": f, "mark_ids": [], "dst": None} for f in self.src_fps]
        self.cur = 0
        for i in range(len(self.slots)):
            self._draw_slot(i)

    def _clear_marks(self):
        ids = [i for s in self.slots for i in s["mark_ids"]]
        if ids:
            try:
                self.board.remove_items_by_id(ids)
            except Exception:  # noqa: BLE001
                pass
        for s in self.slots:
            s["mark_ids"] = []

    def _refresh_list(self):
        lines = []
        for i, s in enumerate(self.slots):
            arrow = "▶ " if i == self.cur and s["dst"] is None else "   "
            d = ref_of(s["dst"]) if s["dst"] is not None else "?"
            lines.append(f"{arrow}{i + 1}. {ref_of(s['src'])} → {d}")
        self.listbox.set_text("\n".join(lines))

    # ------------------------------------------------------------ assign
    def _poll(self):
        if self.step != "assign":
            return False
        try:
            sel = self.board.get_selection(types=[KOT_PCB_FOOTPRINT])
            if len(sel) == 1:
                fp = sel[0]
                self.board.clear_selection()
                self._assign(fp)
        except Exception:  # noqa: BLE001
            log(traceback.format_exc())
        return True

    def _assign(self, fp: FootprintInstance):
        if self.cur >= len(self.slots):
            self._say("Все места заняты. Нажми «Готово».")
            return
        r = ref_of(fp)
        if any(ref_of(s["src"]) == r for s in self.slots):
            self._say(f"{r} — деталь образца, выбери другую.")
            return
        if any(s["dst"] is not None and ref_of(s["dst"]) == r for s in self.slots):
            self._say(f"{r} уже поставлена.")
            return
        slot = self.slots[self.cur]
        err = self._place(slot["src"], fp)
        if err:
            self._say(err)
            return
        slot["dst"] = fp
        self._draw_slot(self.cur)
        self.history.append(self.cur)
        self._say(f"{r} поставлена на место {self.cur + 1}.")
        self._advance()

    def _advance(self):
        old = self.cur
        n = len(self.slots)
        for k in range(1, n + 1):
            j = (old + k) % n
            if self.slots[j]["dst"] is None:
                self.cur = j
                break
        else:
            self.cur = n
        for i in {old, self.cur}:
            if i < n:
                self._draw_slot(i)
        self._refresh_list()
        if self.cur >= n:
            self._say("Все места заняты. Нажми «Готово».")

    def _pads_ok(self, src, dst) -> bool:
        got = pads_by_number(dst)
        for num, pads in pads_by_number(src).items():
            have = [p.position for p in got.get(num, [])]
            want = [self.M(p.position) for p in pads]
            if len(have) != len(want) or not all(any(same_point(w, h, 20_000) for h in have) for w in want):
                return False
        return True

    def _place(self, src, dst) -> str | None:
        src = self.board.get_items_by_id([src.id])[0]
        dst = self.board.get_items_by_id([dst.id])[0]
        want_layer = other_side(src.layer) if self.flip else src.layer
        if dst.layer != want_layer:
            try:
                self.board.flip_items([dst])
            except Exception:  # noqa: BLE001
                return (f"{ref_of(dst)}: этот KiCad не умеет переворачивать детали через API "
                        "(нужен 10.0.6+). Переверни её (F) и выбери снова.")
            dst = self.board.get_items_by_id([dst.id])[0]
        a = src.orientation.degrees
        first = self.mirror_angle(a)
        for cand in (first, norm_deg(first + 180), norm_deg(a), norm_deg(-a)):
            dst.position = self.M(src.position)
            dst.orientation = Angle.from_degrees(cand)
            self.board.update_items([dst])
            dst = self.board.get_items_by_id([dst.id])[0]
            if self._pads_ok(src, dst):
                return None
        return f"{ref_of(dst)} поставлена, но пады не совпали с зеркалом {ref_of(src)} — проверь поворот."

    def _on_undo(self):
        if not self.history:
            return
        i = self.history.pop()
        self.slots[i]["dst"] = None
        self.cur = i
        for j in range(len(self.slots)):
            self._draw_slot(j)
        self._refresh_list()
        self._say(f"Место {i + 1} снова свободно. Саму деталь верни Ctrl+Z в KiCad или поставь другую.")

    # ------------------------------------------------------------ finish
    def _on_done(self):
        try:
            self.step = "done"
            self._clear_marks()
            pairs = [(s["src"], s["dst"]) for s in self.slots if s["dst"] is not None]
            item_net, skipped = copper_nets(self.board, self.src_copper, pairs)
            copper = [c for c in self.src_copper if c.id.value in item_net]
            tracks = [c for c in copper if isinstance(c, Track)]
            arcs = [c for c in copper if isinstance(c, ArcTrack)]
            vias = [c for c in copper if isinstance(c, Via)]
            created, notes = [], []
            if skipped:
                notes.append("Не отражена медь цепей: " + ", ".join(skipped))
            if copper:
                created, cnotes = mirror_copper(self.board, tracks, arcs, vias, self.M,
                                                None, self.flip, item_net=item_net)
                notes += cnotes
            msg = (f"Поставлено деталей: {len(pairs)} из {len(self.slots)}. "
                   f"Дорожек и переходных создано: {len(created)}.")
            if notes:
                msg += "\n" + "\n".join(notes)
            log(msg)
            self._show_step()
            self._refresh_list()
            self._say(msg + "\nОтменить в KiCad: Ctrl+Z по одной детали.")
        except Exception:  # noqa: BLE001
            self._error()

    def _on_close(self, *_):
        if self.step != "done":
            self._clear_marks()
        Gtk.main_quit()

    def _error(self):
        tb = traceback.format_exc()
        log(tb)
        self._say("Ошибка, подробности в " + LOG + "\n" + tb.strip().splitlines()[-1])


def main():
    try:
        Wizard()
    except Exception:  # noqa: BLE001
        log(traceback.format_exc())
        d = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.OK,
                              text="Не удалось подключиться к KiCad. Подробности в " + LOG)
        d.run()
        return
    Gtk.main()


if __name__ == "__main__":
    main()
