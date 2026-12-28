"""Commands of the atlas page to the board through the KiCad API. bridge.py SOCKET, one JSON message a line on stdin.

show    highlight the nets or select the part, open the layers of its face, go there if `zoom`
layers  only the visible layers;  fit  go to the choice;  restore  the layers and the highlight as they were
"""
import json
import math
import queue
import sys
import threading

from kipy import KiCad
from kipy.board_types import Zone
from kipy.proto.board.board_types_pb2 import BoardLayer
from kipy.proto.common.commands import editor_commands_pb2 as ed

HIGHLIGHT, CLEAR = "pcbnew.EditorControl.highlightNetSelection", "pcbnew.EditorControl.clearHighlight"
ZOOM, OUT = "common.Control.zoomFitSelection", "common.Control.zoomOutCenter"
FACE = [["F_Cu", "F_SilkS", "F_Fab"], ["B_Cu", "B_SilkS", "B_Fab"]]
layer = lambda n: BoardLayer.Value("BL_" + n.replace(".", "_"))


def out(**m):
    print(json.dumps(m, ensure_ascii=False), flush=True)


class Board:
    def __init__(self, path):
        self.k = KiCad(socket_path="ipc://" + path, client_name="mira-atlas", timeout_ms=8000); self.saved = None

    def select(self, ids):
        """the selection is these items and nothing else"""
        b = self.b; b.clear_selection()
        if ids:
            c = ed.AddToSelection(); c.header.document.CopyFrom(b.document)
            for i in ids:
                c.items.add().value = i
            self.k._client.send(c, ed.SelectionResponse)

    def items(self, names, one):
        """ids of the copper of the nets; `one`: a single item of each, enough to highlight the whole net"""
        r = []
        for n in [n for n in self.b.get_nets() if n.name in names]:
            g = list(self.b.get_items_by_net(n)); r += g[:1] if one else g
        return [i.id.value for i in (r if one or len(r) <= 40 else self.outer(r))]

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
            self.saved = (list(self.b.get_visible_layers()), self.b.get_active_layer())
        if m["side"] is None:
            want = self.saved[0]
        else:
            want = [layer(n) for n in FACE[m["side"]] + ["Edge_Cuts"] + m["inner"]]
        if set(want) != set(self.b.get_visible_layers()):                   # всякая команда — новый кадр, лишних не надо
            self.b.set_visible_layers(want)
        top = self.saved[1] if m["side"] is None else layer(FACE[m["side"]][0])
        if top != self.b.get_active_layer():
            self.b.set_active_layer(top)

    def zoom(self, m):
        """fit the selection, but not closer than `mm[2]` millimetres of the board"""
        self.k.run_action(ZOOM); w, h, least = m["mm"]; f = min(least / max(w, .1), least * .6 / max(h, .1))
        for _ in range(min(6, round(math.log(f, 1.4))) if f > 1 else 0):
            self.k.run_action(OUT)

    def do(self, m):
        self.b = self.k.get_board(); t = m["t"]
        if t == "restore":
            self.k.run_action(CLEAR)
            if self.saved:
                self.b.set_visible_layers(self.saved[0]); self.b.set_active_layer(self.saved[1])
            self.saved = None; return
        self.layers(m)
        if t == "layers":
            return
        near = t == "fit" or m["zoom"]
        if m["part"]:
            if t == "show":
                self.k.run_action(CLEAR)
            if near:
                self.select([m["part"]]); self.zoom(m)
            return
        kept = [i.id.value for i in self.b.get_selection()] if t == "show" and not near else []
        big = set(m["nets"]) >= {"GND"}
        ids = self.items(m["nets"], not near or big)
        if not ids:
            return
        self.select(ids); self.k.run_action(HIGHLIGHT)
        if near and not big:
            self.zoom(m)
        self.select(kept)


def main():
    q = queue.Queue(); board = Board(sys.argv[1])

    def feed():
        for line in sys.stdin:
            q.put(json.loads(line))
        q.put(None)

    threading.Thread(target=feed, daemon=True).start()
    while True:
        m = q.get()
        while m and m["t"] == "show" and not q.empty() and (q.queue[0] or {}).get("t") == "show":
            m = q.get()                                                     # only the last of several quick steps
        if m is None:
            return
        out(busy=1)
        try:
            board.do(m)
        except Exception as e:
            out(err="Плата занята: закончите действие на ней и нажмите «Показать»" if "busy" in str(e).lower() else f"Плата не отвечает: {str(e)[:160]}")
        if q.empty():
            out(busy=0)


if __name__ == "__main__":
    main()
