"""Commands of the atlas page to the board through the KiCad API. bridge.py SOCKET, one JSON message a line on stdin.

show     what the board shows: visible layers, highlighted nets, marked (selected) parts and pads (pins). go: '' = the board stays; 'look' = the panel moves it
         if none of the places `at` can be seen (stdout {"look": ...}); 'fit', 'centre' = the goal is selected here, the panel moves the view to it
         (stdout {"fit": ...}, stdin {"t": "fitted"}) and the selection goes back to the marks
hover    parts, pads or wires selected on top of what is selected, until the next message: nothing else changes. A single part is selected as a whole:
         KiCad then paints it anew, with the colour the panel has just given it (panel.paint)
restore  the layers and the highlight as they were
"""
import json
import queue
import sys
import threading

from kipy import KiCad
from kipy.board_types import Zone
from kipy.proto.board.board_types_pb2 import BoardLayer, FootprintInstance
from kipy.proto.board import board_commands_pb2 as bc
from kipy.proto.common.commands import editor_commands_pb2 as ed
from kipy.util import unpack_any

HIGHLIGHT, CLEAR = "pcbnew.EditorControl.highlightNetSelection", "pcbnew.EditorControl.clearHighlight"
ZOOM = "common.Control.zoomFitSelection"
fitted, moved = threading.Event(), []
OWN = [BoardLayer.BL_User_5, BoardLayer.BL_User_6]                             # рисунки деталей для атласа (parts.py), видны только с открытой панелью
layer = lambda n: BoardLayer.Value("BL_" + n.replace(".", "_"))


def out(**m):
    print(json.dumps(m, ensure_ascii=False), flush=True)


class Board:
    def __init__(self, path):
        self.k = KiCad(socket_path="ipc://" + path, client_name="mira-atlas", timeout_ms=8000); self.saved = self.lit = None; self.over = []; self.feet = set(); self.whole = self.idle = None

    def change(self, c, ids):
        if ids:
            c.header.document.CopyFrom(self.b.document)
            for i in ids:
                c.items.add().value = i
            self.k._client.send(c, ed.SelectionResponse)

    def chosen(self):
        """ids of what is selected. Not get_selection(): kipy fails on the name of a part, whose own id is a number"""
        c = ed.GetSelection(); c.header.document.CopyFrom(self.b.document); r = set(); self.feet = set()
        for a in self.k._client.send(c, ed.SelectionResponse).items:
            m = unpack_any(a); m = m if hasattr(m.id, "value") else m.text
            i = (m if hasattr(m, "id") else m.text).id.value; r.add(i)
            if isinstance(m, FootprintInstance):
                self.feet.add(i)
        return r

    def select(self, ids, now, pads=False):
        """the selection `now` becomes these items. Only the difference is sent: every command is a new picture, and what stays selected must not blink.
        `pads`: KiCad drops the pads and the names together with their part, so the part goes first"""
        ids = set(ids)
        if (now - ids) & self.feet:                                         # with a part KiCad puts out all that belongs to it but still counts it as selected: all goes and comes back
            self.change(ed.RemoveFromSelection(), sorted(now - (ids & self.feet))); now = ids & now & self.feet; self.change(ed.AddToSelection(), sorted(ids - now)); return ids
        if pads:
            self.change(ed.RemoveFromSelection(), sorted(now - ids)); self.change(ed.AddToSelection(), sorted(ids - now)); return ids
        self.change(ed.AddToSelection(), sorted(ids - now)); self.change(ed.RemoveFromSelection(), sorted(now - ids)); return ids

    def hover(self, ids, pieces=()):
        """these items on top of the selection instead of the last ones. `pieces`: [part, what it consists of]; a part that is selected as one stays as it is"""
        self.leave()
        if len(pieces) == 1 and pieces[0][0] not in (now := self.chosen()):
            part, own = pieces[0][0], pieces[0][2]; self.whole = part, sorted(now & set(own)); self.change(ed.AddToSelection(), [part])
            pieces = []
        old, now = self.over, self.chosen(); ids = [*ids, *(i for part, L in pieces if part not in now for i in L)]; self.over = [i for i in ids if i not in now or i in old]
        self.select((now - set(old)) | set(self.over), now)

    def leave(self):
        """the part under the mouse goes out of the selection. Its pads go out with it, though KiCad still counts them: those of the step come back"""
        if self.whole:
            (part, own), self.whole = self.whole, None; self.change(ed.RemoveFromSelection(), [part, *own]); self.change(ed.AddToSelection(), own)

    def items(self, names, one):
        """ids of the copper of the nets; `one`: a single item of each, enough to highlight the whole net"""
        r = []
        for n in [n for n in self.b.get_nets() if n.name.replace("{slash}", "/") in names]:            # KiCad hides the stroke in a name
            g = list(self.b.get_items_by_net(n)); r += g[:1] if one else g
        return [i.id.value for i in (r if one or len(r) <= 40 else self.outer(r))]

    def spare(self, nets):
        """a pad of a net that is not lit and joins nothing; the board is asked once"""
        if self.idle is None:
            self.idle = {}
            for p in self.b.get_pads():
                n = p.net.name.replace("{slash}", "/")
                if n.startswith("unconnected-"):
                    self.idle[n] = p.id.value
                    if len(self.idle) > 2:
                        break
        return next(([i] for n, i in self.idle.items() if n not in nets and n not in (self.lit or ())), [])

    @staticmethod
    def outer(items):
        """of a long wire only what gives its size on the board, and one item of every net: selecting hundreds is slow"""
        far, nets = {}, {}
        for i in items:
            nets.setdefault(i.net.name, i)
            for a in ("start", "end", "position"):
                q = getattr(i, a, None)
                if q is not None:
                    for k, v in (("w", -q.x), ("e", q.x), ("n", -q.y), ("s", q.y)):
                        if k not in far or v > far[k][0]:
                            far[k] = (v, i)
        return list({i.id.value: i for i in [*nets.values(), *(i for _, i in far.values()), *(i for i in items if isinstance(i, Zone))]}.values())

    def layers(self, m):
        if self.saved is None:
            mode = self.b.get_editor_appearance_settings().inactive_layer_display
            if mode == bc.InactiveLayerDisplayMode.ILDM_HIDDEN:             # осталось от прошлого раза, когда редактор закрыли вместе с панелью
                mode = bc.InactiveLayerDisplayMode.ILDM_NORMAL
            self.saved = ([l for l in self.b.get_visible_layers() if l not in OWN], self.b.get_active_layer(), mode)
        want, top = self.saved[:2] if m["layers"] is None else ([layer(n) for n in m["layers"]], layer(m["top"])); want = [*want, *(OWN if m.get("names") else [])]
        if m.get("sync") or set(want) != set(self.b.get_visible_layers()):      # всякая команда — новый кадр, лишних не надо
            self.b.set_visible_layers(want)
        if top != self.b.get_active_layer():
            self.b.set_active_layer(top)
        self.dim(bc.InactiveLayerDisplayMode.ILDM_HIDDEN if m.get("only") else self.saved[2])

    def dim(self, mode):
        """`only`: the layer of the outline is the active one and all others are hidden by KiCad, except the highlighted net and what is selected"""
        a = self.b.get_editor_appearance_settings()
        if a.inactive_layer_display != mode:
            a.inactive_layer_display = mode; self.b.set_editor_appearance_settings(a)

    def do(self, m):
        self.b = self.k.get_board()
        if m["t"] == "hover":
            self.hover([*(m.get("pins") or (self.items(m["nets"], False) if m["nets"] and not m["parts"] else [])), *m.get("with", ())], m["parts"]); return
        self.leave(); self.over = []; now = self.chosen()
        if m["t"] == "restore":
            self.select([], now); self.k.run_action(CLEAR); self.lit = None
            if m.get("zones"):
                self.k.run_action(m["zones"])
            if self.saved:
                self.dim(self.saved[2]); self.b.set_visible_layers(self.saved[0]); self.b.set_active_layer(self.saved[1])
            self.saved = None; out(redraw=1); return
        nets, parts, go = m["nets"], m["parts"], m["go"]; anew = set(nets) != (self.lit or set()) or go == "fit"
        self.feet |= {*parts, *(m["goal"] or m)["parts"]}                   # сами детали выделяются только на время наведения вида: вместо них горят рисунок и площадки (names)
        kept = set(m.get("pins", ())); names = set(m.get("names", ())); one = self.items(nets, True) if anew and nets else []
        # everything is read: from here on only commands, one right after another, so that the board changes as if at once
        # the light goes on before the other layers go away and goes out after they are back: no bright picture in between
        if one and self.lit and self.lit & set(nets) and (rest := self.spare(nets)):         # KiCad passes over the command when a chosen net is lit already, and the others stay lit:
            now = self.select(rest, now); self.k.run_action(HIGHLIGHT)                    # first a pin that goes nowhere, so that the board only gets darker, never bright
        if one:
            now = self.select(kept | set(one), now, bool(m.get("pins")))     # без контуров: у них «цепь 0», и загорелось бы всё неподключённое
            self.k.run_action(HIGHLIGHT)
        self.layers(m)
        if m.get("zones"):
            self.k.run_action(m["zones"])
        if anew and not one and self.lit:
            self.k.run_action(CLEAR)
        self.lit = set(nets); goal = m["goal"] or m
        if go in ("fit", "centre"):
            target = goal.get("pins") or goal["parts"] or (self.items(goal["nets"], False) if "GND" not in goal["nets"] else [])
            if target:
                now = self.select(target, now); fitted.clear(); moved.clear(); out(fit=dict(go=go, least=m["least"], part=bool(goal["parts"])))
                if not fitted.wait(3) or not moved[0]:
                    self.k.run_action(ZOOM)
        self.select(kept | names, now, bool(m.get("pins") or names))         # names go out together with their part, like the pads
        if go == "look" and m.get("at"):
            out(look=m["at"])
        elif not one:
            out(redraw=1)                                                   # the board itself does not notice that the highlight is off


def main():
    q = queue.Queue(); board = Board(sys.argv[1])

    def feed():
        for line in sys.stdin:
            m = json.loads(line)
            if m["t"] == "fitted":
                moved.append(m["ok"]); fitted.set()
            else:
                q.put(m)
        q.put(None)

    threading.Thread(target=feed, daemon=True).start()
    while True:
        m = q.get()
        while m and m["t"] == "hover" and not q.empty():
            m = q.get()                                                     # the mouse is already elsewhere
        while m and m["t"] == "show" and not q.empty() and (q.queue[0] or {}).get("t") == "show":
            go, zones = m["go"], m.get("zones"); m = q.get()                # only the last of several quick steps
            m["go"] = m["go"] or go; m["zones"] = m.get("zones") or zones
        if m is None:
            return
        out(busy=1)
        try:
            board.do(m)
        except Exception as e:
            if m["t"] != "hover":
                out(err="Плата занята: закончите действие на ней и нажмите «Показать»" if "busy" in str(e).lower() else f"Плата не отвечает: {str(e)[:160]}")
        if q.empty():
            out(busy=0)


if __name__ == "__main__":
    main()
