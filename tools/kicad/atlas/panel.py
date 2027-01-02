import ctypes
import json
import math
import os
import re
import subprocess
import threading
import time
from pathlib import Path

import pcbnew
import wx
import wx.aui

from . import copper

GTK = ctypes.CDLL("libgtk-3.so.0"); GTK.gtk_grab_get_current.restype = ctypes.c_void_p

HERE = Path(__file__).resolve().parent
PAGES = HERE.parents[2] / "docs" / "atlas"
PYTHON = Path(os.environ.get("MIRA_ATLAS_PYTHON") or Path.home() / ".local/share/mira-atlas/venv/bin/python")
BOARDS = {"MIRA_AFE": "afe.html", "MIRA_Power": "power.html"}               # у каждой платы своя страница
PANE, NAME = "MiraAtlas", "Атлас"
FIT = "Zoom to Selected Objects"
ZONES = {"Draw Zone Fills": "Enable", "Draw Zone Outlines": "Disable"}      # кнопки KiCad, которые меняют вид заливки, и имена их команд
WIDTH = PYTHON.parents[2] / "width"                                         # какой ширины человек оставил панель
net = lambda i: i.GetNetname().replace("{slash}", "/")                       # the name as in the atlas: KiCad hides the stroke
CHIP = 8                                                                    # больше выводов — микросхема: горят только выводы открытой цепи
MANY = 40                                                                   # на шаге деталей больше: так же у всех, иначе светится вся плата
PX = 3.586                                                                  # точек экрана в миллиметре платы при масштабе 1
panel = buttons = None                                                      # одна панель на окно редактора


def page():
    """the page of the board that is open; None: there is no atlas for it"""
    name = Path(pcbnew.GetBoard().GetFileName()).name
    return next((PAGES / p for b, p in BOARDS.items() if b in name), None)


def frame():
    return next((w for w in wx.GetTopLevelWindows() if w.GetName() == "PcbFrame"), None)


def visible():
    """a copy: KiCad gives a reference to its own set"""
    return pcbnew.LSET(pcbnew.GetBoard().GetVisibleLayers())


def tree(w):
    yield w
    for c in w.GetChildren():
        yield from tree(c)


def socket_path():
    """the API socket this very KiCad listens on: another one may be open beside it"""
    own = set()
    for fd in os.listdir("/proc/self/fd"):
        try:
            link = os.readlink(f"/proc/self/fd/{fd}")
        except OSError:
            continue
        if link.startswith("socket:["):
            own.add(link[8:-1])
    for line in open("/proc/net/unix"):
        q = line.split()
        if len(q) > 7 and q[6] in own and Path(q[7]).name.startswith("api") and q[7].endswith(".sock"):
            return q[7]
    return None


def inactive(w):
    """KiCad's own switch «Normal, Dim, Hide» for the layers that are not active: the button that is on. «Hide» can only be left over from a crash of the panel"""
    def walk(w):
        for c in w.GetChildren():
            yield c
            yield from walk(c)
    three = [c for c in walk(w) if isinstance(c, wx.RadioButton)][:3]
    return next((r for r in three[:2] if r.GetValue()), three[0] if three else None)


def zone_buttons(f):
    """{command: number of its button} of the two ways KiCad draws copper areas"""
    r = {}
    for w in f.GetChildren():
        if isinstance(w, wx.aui.AuiToolBar):
            for t in map(w.FindToolByIndex, range(w.GetToolCount())):
                k = ZONES.get((t.GetShortHelp() or t.GetLabel()).split("\n")[0].split("\t")[0])
                if k:
                    r[k] = t.GetId()
    return r


def zone_mode(f):
    """how the areas are drawn now, asked the way the button itself asks to know whether it is pressed"""
    for k, i in zone_buttons(f).items():
        e = wx.UpdateUIEvent(i)
        if f.ProcessEvent(e) and e.GetSetChecked() and e.GetChecked():
            return k
    return "Outlines" if zone_buttons(f) else "Enable"


CASE = pcbnew.FromMM(.1)                                                       # линии корпуса, контуры площадок тоньше


def drawings(b):
    """what parts.py has drawn on the board for the atlas: {part: its case, pads and name}"""
    return {g.GetName()[6:]: g for g in b.Groups() if g.GetName().startswith("atlas ")}


def drawing(f, own):
    """the drawing of a part. One that is not where the part is (moved after parts.py) is of no use: then the assembly layer"""
    q = [g for g in own[f.GetReference()].GetItems()] if f.GetReference() in own else []
    case = [g.GetBoundingBox() for g in q if isinstance(g, pcbnew.PCB_SHAPE) and g.GetWidth() >= CASE]
    if case and all(any(b.Contains(p.GetPosition()) for b in case) for p in f.Pads()):
        return q
    return [g for g in f.GraphicalItems() if g.GetLayer() in (pcbnew.F_Fab, pcbnew.B_Fab)]


class Atlas(wx.Panel):
    def __init__(self, parent):
        import wx.html2 as web
        super().__init__(parent)
        self.nets = set(); self.frame, self.busy, self.last, self.shown, self.ready, self.proc, self.closing = parent, 0, None, True, False, None, 0
        self.spot = self.corner = self.mid = self.width = None; self.tick = 0; self.painted = []; self.part = False
        self.view = web.WebView.New(self)
        box = wx.BoxSizer(wx.VERTICAL); box.Add(self.view, 1, wx.EXPAND); self.SetSizer(box)
        self.view.AddScriptMessageHandler("kicad")
        self.view.Bind(web.EVT_WEBVIEW_SCRIPT_MESSAGE_RECEIVED, self.on_page)
        self.view.LoadURL(page().as_uri() + "?kicad")
        self.zones = self.drawn = None                                      # вид заливки: каким был и какой сейчас
        self.layers, self.hidden = visible(), []                            # вернуть, когда панель закроют
        self.timer = wx.Timer(self); self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.Bind(wx.EVT_WINDOW_DESTROY, self.on_destroy); self.Bind(wx.EVT_SIZE, self.on_size)
        parent.Bind(wx.EVT_CLOSE, self.on_frame_close); self.mode = inactive(parent)
        self.start(); self.timer.Start(100)

    def on_size(self, e):
        self.view.SetSize(self.GetClientSize()); e.Skip()

    # ---- the process that talks to the board
    def start(self):
        path = socket_path()
        if not path:
            wx.CallLater(2500, self.say, "Плата не отвечает: включите API в настройках KiCad, раздел «Плагины»")
            return
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
        self.proc = subprocess.Popen([str(PYTHON), str(HERE / "bridge.py"), path], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env=env)
        threading.Thread(target=self.read, args=(self.proc,), daemon=True).start()

    def read(self, proc):
        for line in proc.stdout:
            try:
                wx.CallAfter(self.on_bridge, json.loads(line))
            except Exception:
                return

    def tell(self, m):
        if self.proc and self.proc.poll() is None:
            try:
                self.proc.stdin.write(json.dumps(m) + "\n"); self.proc.stdin.flush()
            except OSError:
                self.proc = None

    def on_bridge(self, m):
        if not self:
            return
        if "busy" in m:
            self.busy = m["busy"]
            if not self.busy:
                self.last = self.chosen()[0]                                # наше собственное выделение — не щелчок
        if m.get("err"):
            self.say(m["err"])
        if m.get("fit"):
            ok = False
            try:
                ok = self.move(**m["fit"])
            finally:
                self.tell({"t": "fitted", "ok": ok})
        if m.get("look"):
            self.look(m["look"])
        if m.get("redraw") and self.glass():                                # not pcbnew.Refresh(): it builds the whole canvas anew, about a second
            self.glass().GetParent().Refresh()

    # ---- the view of the board
    def glass(self):
        return next((w for w in tree(self.frame) if w.GetName() == "GLCanvas" and w.GetSize()[0] > 300), None)

    def cursor(self):
        """the mouse on the board: (x, y) in mm from its corner and how near counts, 6 points of the screen. KiCad itself writes the place in the status bar"""
        glass, bar = self.glass(), self.frame.GetStatusBar(); state = wx.GetMouseState()
        if not glass or state.LeftIsDown() or state.MiddleIsDown() or not glass.GetScreenRect().Contains(state.GetPosition()):
            return None
        at = re.match(r"X (-?[\d.,]+)\s+Y (-?[\d.,]+)", bar.GetStatusText(2)); z = re.search(r"Z ([\d.,]+)", bar.GetStatusText(1)); unit = {"mm": 1, "mils": .0254, "in": 25.4}.get(bar.GetStatusText(5))
        if not at or not z or not unit:
            return None
        if self.spot is None or not self.corner:
            e = pcbnew.GetBoard().GetBoardEdgesBoundingBox(); self.corner = e.GetX() / 1e6, e.GetY() / 1e6
        (x, y), s = (float(v.replace(",", ".")) * unit - c for v, c in zip(at.groups(), self.corner)), float(z[1].replace(",", ".")) * PX
        (W, H), p = glass.GetClientSize(), glass.ScreenToClient(state.GetPosition()); self.mid = x + (W / 2 - p.x) / s, y + (H / 2 - p.y) / s
        return round(x, 3), round(y, 3), round(6 / s, 3)

    def look(self, places):
        """the board moves only if none of the places [part, pad, x, y] is in the window, the scale stays. The nearest to the middle of the window is given
        to KiCad: it brings a thing to the middle only if it is out of sight or at the very edge, as for a click in the schematic"""
        if self.mid:
            places.sort(key=lambda p: math.dist(p[2:], self.mid))
        ref, pad, x, y = places[0]; f = pcbnew.GetBoard().FindFootprintByReference(ref)
        if f:
            pcbnew.FocusOnItem(pad and f.FindPadByNumber(pad) or f); pcbnew.FocusOnItem(None)
            z = re.search(r"Z ([\d.,]+)", self.frame.GetStatusBar().GetStatusText(1)); W, H = self.glass().GetClientSize(); s = float(z[1].replace(",", ".")) * PX if z else 1
            if not self.mid or abs(x - self.mid[0]) * s > W * .4 or abs(y - self.mid[1]) * s > H * .4:
                self.mid = x, y

    def move(self, go, least, part):
        """the selection to the middle of the window in a single frame. KiCad has one command for it, «zoom to selected», and takes the scale from the size
        of the canvas: for that moment the canvas says the size that gives the scale we want"""
        f, glass = self.frame, self.glass(); item = next((i for m, _ in f.GetMenuBar().GetMenus() for i in items(m) if i.GetItemLabelText() == FIT), None)
        now = re.search(r"Z ([\d.,]+)", f.GetStatusBar().GetStatusText(1))
        full, seen = None, None
        for i in pcbnew.GetCurrentSelection():
            for whole in (True, False):                                     # с надписями: так считает KiCad; без них: сама деталь
                q = i.GetBoundingBox(whole) if isinstance(i, pcbnew.FOOTPRINT) else i.GetBoundingBox()
                q = [q.GetLeft(), q.GetTop(), q.GetRight(), q.GetBottom()]; b = full if whole else seen
                b = q if b is None else [min(b[0], q[0]), min(b[1], q[1]), max(b[2], q[2]), max(b[3], q[3])]
                full, seen = (b, seen) if whole else (full, b)
        if not (item and glass and now and full):
            return False
        c = glass.GetParent(); size, (W, H) = c.GetSize(), c.GetClientSize(); px = PX
        (w, h), (u, v) = ([max((b[2] - b[0]) / 1e6, .05), max((b[3] - b[1]) / 1e6, .05)] for b in (full, seen))
        s = min(W / max(u, least), H / max(v, least * .6)) / 1.1
        if go == "centre":                                                  # масштаб прежний, если деталь при нём видна и помещается
            s0 = float(now[1].replace(",", ".")) * px; share = max(u * s0 / W, v * s0 / H)
            if .03 <= share <= .9:
                s = s0
        c.SetEvtHandlerEnabled(False)
        try:
            c.SetSize(max(1, round(w * 1.1 * s)), max(1, round(h * 1.1 * s)))
            e = wx.CommandEvent(wx.wxEVT_MENU, item.GetId()); e.SetEventObject(item.GetMenu()); item.GetMenu().ProcessEvent(e)
        finally:
            c.SetSize(size); c.SetEvtHandlerEnabled(True)
        if self.corner:
            self.mid = (full[0] + full[2]) / 2e6 - self.corner[0], (full[1] + full[3]) / 2e6 - self.corner[1]
        return True

    def clean(self, on, flat, bare=False, only=False):
        """values and texts off the board; copper areas too, unless the chosen net has some. True = something changed: the board shows it after the next
        command about layers"""
        b = pcbnew.GetBoard(); want = {pcbnew.LAYER_FP_VALUES, pcbnew.LAYER_FP_TEXT} | (set() if flat else {pcbnew.LAYER_ZONES}) if on else set()
        if bare:                                                            # у цепи нет своей заливки на этих слоях: чужая только мешает
            want.add(pcbnew.LAYER_ZONES)
        if only:                                                            # крестики деталей и линии связей поверх цепи
            want |= {pcbnew.LAYER_ANCHOR, pcbnew.LAYER_RATSNEST}
        back = [i for i in self.hidden if i not in want]; off = [i for i in want if i not in self.hidden and b.IsElementVisible(i)]
        for i in back:
            b.SetElementVisibility(i, True)
        for i in off:
            b.SetElementVisibility(i, False)
        self.hidden = [i for i in self.hidden if i in want] + off
        return bool(back or off)

    @staticmethod
    def names(refs, body, nets, chosen=(), whole=False):
        """parts seen as a whole when all else is dark or hidden: the case, the outline of every pad and the name from the atlas
        layers of the board (parts.py) and the pads themselves.
        A small part shows all its pads, also those of the lit nets: selected they are above the pads of the other side and no paler than their neighbours.
        A chip shows only the pads of the lit nets: KiCad has one brightness for all that is selected, and nine pads are lost among 256. The same for all
        when very many parts are open, and then only the cases are drawn: the outlines of all pads would run together into white spots.
        `chosen`: the part that was clicked has all its pads lit, and the others then only those of the lit nets.
        `whole`: one wire is chosen: its parts are seen whole however many they are"""
        many = len(body) > MANY and not whole; r = []; b = pcbnew.GetBoard(); own = drawings(b)
        for f in filter(None, map(b.FindFootprintByReference, dict.fromkeys([*chosen, *refs, *body]))):
            one = f.GetReference() in chosen; Q = [p for p in f.Pads() if p.IsOnCopperLayer()]; D = drawing(f, own)
            r += D if one or not many else [g for g in D if (g.GetWidth() >= CASE if isinstance(g, pcbnew.PCB_SHAPE) else f.GetReference() in refs)]
            few = not one and (chosen or len(Q) > CHIP or many)
            r += [p for p in Q if not few or net(p) in nets]
        if nets:                                                            # выделенные площадки KiCad рисует поверх переходных: переходные открытой цепи тоже выделяем
            r += [v for v in b.GetTracks() if v.GetClass() == "PCB_VIA" and net(v) in nets and net(v) != "GND"]
        return [g.m_Uuid.AsString() for g in r]

    def pieces(self, refs):
        """a part under the mouse, piece by piece: selected as one, it would put out its outline and pads when the mouse leaves. While a net is lit a chip
        shows its frame and name, not all its pads"""
        r = []; b = pcbnew.GetBoard(); own = drawings(b)
        for f in filter(None, map(b.FindFootprintByReference, refs)):
            Q = [p for p in f.Pads() if p.IsOnCopperLayer()]; L = [*drawing(f, own), *(p for p in Q if not self.nets or len(Q) <= CHIP or net(p) in self.nets)]
            r.append([f.m_Uuid.AsString(), [g.m_Uuid.AsString() for g in L], [p.m_Uuid.AsString() for p in Q]])
        return r

    def paint(self, refs=()):
        """the part under the mouse in a colour of its own, also when the step has lit it already. KiCad fills with the colour «conflicts_shadow» of the theme
        (colors.py) a part that comes too near to another one while it is dragged; the mark for it lives only in memory, never in the file.
        It is seen when the bridge selects the part, and gone when it lets it go"""
        b = pcbnew.GetBoard()
        for r in self.painted:
            f = b.FindFootprintByReference(r); f and f.ClearFlags(pcbnew.COURTYARD_CONFLICT)
        self.painted = list(refs) if len(refs) == 1 else []
        for r in self.painted:
            f = b.FindFootprintByReference(r); f and f.SetFlags(pcbnew.COURTYARD_CONFLICT)

    # ---- the page
    def js(self, code):
        if self and self.view:
            self.view.RunScriptAsync(code)

    def say(self, text):
        self.js(f"window.kc&&kc.say({json.dumps(text)})")

    def on_page(self, e):
        m = json.loads(e.GetString())
        if m["t"] == "ready":
            self.ready = True; return
        board = pcbnew.GetBoard()
        self.paint(m["parts"] if m["t"] == "hover" else ())
        if m["t"] == "hover":
            m["parts"] = self.pieces(m["parts"]); m["with"] = self.names(m["with"], m["with"], set(m["nets"]), whole=True) if m.get("with") else []    # a wire under the mouse: its parts whole
        chosen = m["parts"] if m["t"] == "show" else ()
        for q in (m, m.get("goal")) if m["t"] != "hover" else ():
            if q:
                feet = [board.FindFootprintByReference(r) for r in q["parts"]]
                if None in feet:
                    self.say(f"{q['parts'][feet.index(None)]}: на этой плате нет"); return
                q["parts"] = [f.m_Uuid.AsString() for f in feet]
        for w in (m, m.get("goal")):                                        # "U201.G6" -> площадки на плате
            if w and w.get("pins"):
                w["pins"] = [p.m_Uuid.AsString() for q in w["pins"] for f in [board.FindFootprintByReference(q.rsplit(".", 1)[0])] if f for p in f.Pads() if p.GetNumber() == q.rsplit(".", 1)[1]]
        if m["t"] == "show":
            self.nets = set(m["nets"]); m["sync"] = self.clean(m["clean"], m["flat"], m.get("bare", False), m.get("only") or m.get("thin")); m["names"] = self.names(m.get("names", []), m.get("body", []), set(m["nets"]), chosen, m.get("whole", False))
            if self.zones is None:
                self.zones = self.drawn = zone_mode(self.frame)
            m["zones"] = self.areas("Enable" if self.own(m["fill"] if m.get("fill") is not None and m["nets"] else None) else "Disable" if m.get("thin") else self.zones)
        self.busy = 1; self.tell(m)

    def own(self, nets):
        """the copper of these nets alone is seen, filled: the areas of all others would cover the tracks, and a bare frame goes over foreign pads like a short.
        None: all areas as they were. False if nothing is hidden: then only the borders are drawn, as before"""
        if nets is None and not self.part:
            return False
        done = copper.only(None if nets is None else set(nets), net); self.part = nets is not None and done; return self.part

    def areas(self, want):
        """the command that draws the copper areas so, '' if they are drawn so already. The page asks for the real copper (fill); without that only the borders while a way is shown over the whole board"""
        if not want or want == self.drawn:
            return ""
        self.drawn = want; return "pcbnew.Control.zoneDisplay" + want

    # ---- clicks on the board
    def chosen(self):
        """what is selected on the board: (key, {refs, net, pad}); nothing to say about a mixed lot"""
        try:
            lot = list(pcbnew.GetCurrentSelection())
        except Exception:
            return None, None
        key = tuple(sorted(i.m_Uuid.AsString() for i in lot)); refs = [i.GetReference() for i in lot if isinstance(i, pcbnew.FOOTPRINT)]
        if len(refs) == len(lot):                                           # одни детали или ничего
            return key, dict(refs=refs) if len(lot) <= 200 else None
        if len(lot) == 1 and not hasattr(lot[0], "GetNetname"):             # a name, a frame: of the atlas (a group) or of the part itself; anything else: what was lit must come back
            g = lot[0] if isinstance(lot[0], pcbnew.PCB_GROUP) else lot[0].GetParentGroup(); f = lot[0].GetParentFootprint()
            return key, dict(mark=True, refs=[g.GetName()[6:]]) if g and g.GetName().startswith("atlas ") else dict(mark=True, refs=[f.GetReference()]) if f else dict(mark=True, same=True)
        if len(lot) == 1 and isinstance(lot[0], pcbnew.PAD):
            q = lot[0]; return key, dict(refs=[q.GetParentFootprint().GetReference()], pad=q.GetNumber(), net=net(q))
        nets = {net(i) for i in lot if hasattr(i, "GetNetname") and net(i)}
        return key, dict(net=nets.pop()) if len(nets) == 1 and not refs else None

    def on_timer(self, _):
        if self.closing:                                                    # окно закрывали, но передумали
            if time.monotonic() - self.closing > 1 and not GTK.gtk_grab_get_current():    # ещё спрашивает «Сохранить?»
                self.closing = 0; self.js("window.kc&&kc.again()")
            return
        if not self.IsShownOnScreen():
            if self.shown and not self.frame.IsIconized() and not self.pane().IsShown():
                self.shown = False; self.busy = 1; self.paint(); self.own(None); self.clean(False, False); self.tell({"t": "restore", "zones": self.areas(self.zones)}); self.zones = None
            return
        self.shown = True; self.tick += 1
        if self.tick % 20 == 0 and self.GetSize().width != self.width:
            self.width = self.GetSize().width; keep(self.width)
        if not self.ready:
            return
        spot = self.cursor()
        if spot != self.spot:
            self.spot = spot; self.js(f"window.kc&&kc.over({','.join(map(str, spot or ()))})")
        if self.busy or self.tick % 2:
            return
        key, what = self.chosen()
        if key == self.last:
            return
        self.last = key
        if what:
            self.js(f"window.kc&&kc.{'touch' if what.get('mark') else 'pick'}?.({json.dumps(what)})")    # touch: only a page that knows what to do with a name or a frame

    # ---- the end
    def pane(self):
        return wx.aui.AuiManager.GetManager(self.frame).GetPane(PANE)

    def on_frame_close(self, e):
        """layers as they were, straight to the board: KiCad writes them down when the window closes"""
        e.Skip()
        self.paint()
        if self.shown and self.layers:
            self.clean(False, False); pcbnew.GetBoard().SetVisibleLayers(self.layers); self.closing = time.monotonic()
            if self.areas(self.zones):
                i = zone_buttons(self.frame).get(self.zones); i and self.frame.ProcessEvent(wx.CommandEvent(wx.wxEVT_MENU, i))
            if self.mode and not self.mode.GetValue():                      # «Только эта цепь» прячет чужие слои: следующий запуск открыл бы пустую плату
                self.mode.SetValue(True); self.mode.GetEventHandler().ProcessEvent(wx.CommandEvent(wx.EVT_RADIOBUTTON.typeId, self.mode.GetId()))

    def stop(self):
        if self.timer:
            self.timer.Stop()
        p, self.proc = self.proc, None
        if p and p.poll() is None:
            p.terminate()

    def on_destroy(self, e):
        global panel
        if e.GetEventObject() is self:
            self.stop(); panel = None
        e.Skip()


def kept():
    try:
        return int(WIDTH.read_text())
    except (OSError, ValueError):
        return None


def keep(w):
    try:
        WIDTH.write_text(str(w))
    except OSError:
        pass


def dock(manager):
    """wx gives a new side panel at most 0.3 of the window, whatever it asks for: too narrow for a sheet with words beside it"""
    usual = manager.GetDockSizeConstraint(); manager.SetDockSizeConstraint(.75, .75)
    try:
        manager.Update()
    finally:
        manager.SetDockSizeConstraint(*usual)


def toggle(*_):
    """opens the panel, hides it or shows it again"""
    global panel
    f = frame()
    manager = wx.aui.AuiManager.GetManager(f) if f else None
    if not manager:
        return
    if panel:
        pane = manager.GetPane(PANE)
        pane.Show(not pane.IsShown())
        if pane.IsShown():
            pane.BestSize(panel.GetSize())                                  # такой же ширины, как была
            if not panel.shown and not panel.busy:                          # иначе на плате ещё слои панели
                panel.layers = visible()
            panel.js("window.kc&&kc.again()")
        dock(manager); return
    if not page():
        wx.MessageBox("Для этой платы атласа нет. Он есть для " + " и ".join(BOARDS) + ".", "Атлас"); return
    if not page().exists():
        wx.MessageBox(f"Нет страницы атласа:\n{page()}", "Атлас"); return
    try:
        panel = Atlas(f)
    except ImportError:
        wx.MessageBox("Нужен пакет python3-wxgtk-webview4.0:\nsudo apt install python3-wxgtk-webview4.0", "Атлас"); return
    W = f.GetClientSize().width; w = max(420, min(kept() or max(520, min(760, W * 2 // 5)), W * 7 // 10))
    manager.AddPane(panel, wx.aui.AuiPaneInfo().Name(PANE).Caption("Атлас").Left().Layer(6).BestSize(w, 800).MinSize(420, 300).CloseButton(True).MaximizeButton(False))
    dock(manager); wx.CallAfter(panel.SendSizeEvent)


class Plugin(pcbnew.ActionPlugin):
    def defaults(self):
        self.name = NAME
        self.category = "MIRA"
        self.description = "Схема, объяснения и проходы по сигналам рядом с платой"
        self.show_toolbar_button = True
        self.icon_file_name = str(HERE / "icon.png")
        self.dark_icon_file_name = str(HERE / "icon-dark.png")

    def Run(self):
        toggle()


def items(menu):
    for i in menu.GetMenuItems():
        if i.GetSubMenu():
            yield from items(i.GetSubMenu())
        else:
            yield i


def entries(menu):
    for i in menu.GetMenuItems():
        if i.GetSubMenu():
            yield from entries(i.GetSubMenu())
        elif i.GetItemLabelText() == NAME:
            yield i.GetId()


class Buttons(wx.Timer):
    """KiCad takes any run of a plugin for a change of the board: an empty step in Undo and «save changes?» on the way out. The panel changes nothing,
    so its button and its line in the menu are answered here, before KiCad. They get new numbers when toolbars are rebuilt, hence the timer.
    Never ask a KiCad window for GetHandle(): GTK then gives it an X window of its own, draws it without a buffer, and all of KiCad flickers."""
    known = {}

    def Notify(self):
        f = frame()
        if not f:
            self.known.clear(); return
        ids = set()
        for w in f.GetChildren():
            if isinstance(w, wx.aui.AuiToolBar):
                ids |= {t.GetId() for t in map(w.FindToolByIndex, range(w.GetToolCount())) if NAME in (t.GetShortHelp(), t.GetLabel())}
        if f.GetMenuBar():
            for m, _ in f.GetMenuBar().GetMenus():
                ids |= set(entries(m))
        new = ids - self.known.setdefault(f.GetId(), set())
        for i in new:
            f.Bind(wx.EVT_MENU, toggle, id=i)
        self.known[f.GetId()] |= new


def register():
    global buttons
    Plugin().register()
    buttons = Buttons(); buttons.Start(1000)
