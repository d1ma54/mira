import ctypes
import json
import os
import subprocess
import threading
import time
from pathlib import Path

import pcbnew
import wx
import wx.aui

GTK = ctypes.CDLL("libgtk-3.so.0"); GTK.gtk_grab_get_current.restype = ctypes.c_void_p

HERE = Path(__file__).resolve().parent
PAGE = HERE.parents[2] / "docs" / "atlas" / "afe.html"
PYTHON = Path(os.environ.get("MIRA_ATLAS_PYTHON") or Path.home() / ".local/share/mira-atlas/venv/bin/python")
BOARD = "MIRA_AFE"
PANE, NAME = "MiraAtlas", "Атлас"
panel = buttons = None                                                      # одна панель на окно редактора


def frame():
    return next((w for w in wx.GetTopLevelWindows() if w.GetName() == "PcbFrame"), None)


def visible():
    """a copy: KiCad gives a reference to its own set"""
    return pcbnew.LSET(pcbnew.GetBoard().GetVisibleLayers())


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


class Atlas(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.frame, self.busy, self.last, self.shown, self.ready, self.closing = parent, 0, None, True, False, 0
        self.board = self.page = None; self.asks = False
        self.SetBackgroundColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOW))
        self.layers = visible()                                             # вернуть, когда панель закроют
        self.timer = wx.Timer(self); self.Bind(wx.EVT_TIMER, self.on_timer, self.timer)
        self.Bind(wx.EVT_WINDOW_DESTROY, self.on_destroy); self.Bind(wx.EVT_SIZE, self.on_size)
        parent.Bind(wx.EVT_CLOSE, self.on_frame_close)
        self.timer.Start(200)

    def pixels(self):
        k = self.GetContentScaleFactor()
        return [round(v * k) for v in self.GetClientSize()]

    def on_size(self, e):
        self.tell("page", {"size": self.pixels()}); e.Skip()

    # ---- two processes: the page and the hand on the board
    def start(self):
        """after the panel has its place in the window"""
        w, h = self.pixels(); dark = wx.SystemSettings.GetAppearance().IsDark()
        self.page = self.run("/usr/bin/python3", "web.py", self.GetHandle(), PAGE.as_uri() + "?kicad", w, h, int(dark), hear=self.on_page)
        path = socket_path()
        if path:
            self.board = self.run(PYTHON, "bridge.py", path, hear=self.on_bridge)
        else:
            wx.CallLater(2500, self.say, "Плата не отвечает: включите API в настройках KiCad, раздел «Плагины»")

    def run(self, python, script, *args, hear):
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONHOME", "PYTHONPATH")}
        p = subprocess.Popen([str(python), str(HERE / script), *map(str, args)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, env=env)

        def listen():
            for line in p.stdout:
                try:
                    wx.CallAfter(hear, json.loads(line))
                except Exception:
                    return

        threading.Thread(target=listen, daemon=True).start(); return p

    def tell(self, who, m):
        p = getattr(self, who)
        if p and p.poll() is None:
            try:
                p.stdin.write(json.dumps(m) + "\n"); p.stdin.flush()
            except OSError:
                pass

    def on_bridge(self, m):
        if not self:
            return
        if "busy" in m:
            self.busy = m["busy"]
            if not self.busy:
                self.last = self.chosen()[0]                                # наше собственное выделение — не щелчок
        if m.get("err"):
            self.say(m["err"])

    # ---- the page
    def js(self, code):
        self.tell("page", {"js": code})

    def say(self, text):
        self.js(f"window.kc&&kc.say({json.dumps(text)})")

    def on_page(self, m):
        if not self:
            return
        if m["t"] == "ready":
            self.ready = True; return
        board = pcbnew.GetBoard()
        if m.get("part"):
            f = board.FindFootprintByReference(m["part"])
            if not f:
                self.say(f"{m['part']}: на этой плате нет"); return
            m["part"] = f.m_Uuid.AsString()
        self.busy = 1; self.tell("board", m)

    # ---- clicks on the board
    def chosen(self):
        """what is selected on the board: (key, part, net)"""
        try:
            items = list(pcbnew.GetCurrentSelection())
        except Exception:
            return None, None, None
        key, part, nets = tuple(sorted(i.m_Uuid.AsString() for i in items)), None, set()
        if not 0 < len(items) <= 200:
            return key, None, None
        for i in items:
            if isinstance(i, pcbnew.FOOTPRINT):
                part = i.GetReference()
            elif hasattr(i, "GetNetname") and i.GetNetname():
                nets.add(i.GetNetname())
                if isinstance(i, pcbnew.PAD) and len(items) == 1:
                    part = i.GetParentFootprint().GetReference()
        if len(nets) == 1:
            return key, part, nets.pop()
        return (key, part, None) if len(items) == 1 else (key, None, None)

    def on_timer(self, _):
        asks = bool(GTK.gtk_grab_get_current())                             # KiCad ждёт ответа в окне или открыто меню
        if asks != self.asks:
            self.asks = asks; self.tell("page", {"on": not asks})
        if self.closing:                                                    # окно закрывали, но передумали
            if time.monotonic() - self.closing > 1 and not asks:
                self.closing = 0; self.js("window.kc&&kc.again()")
            return
        if not self.IsShownOnScreen():
            if self.shown and not self.frame.IsIconized() and not self.pane().IsShown():
                self.shown = False; self.busy = 1; self.tell("board", {"t": "restore"})
            return
        self.shown = True
        if self.busy or not self.ready:
            return
        key, part, net = self.chosen()
        if key == self.last:
            return
        self.last = key
        if part or net:
            self.js(f"window.kc&&kc.pick({json.dumps(dict(ref=part, net=net))})")

    # ---- the end
    def pane(self):
        return wx.aui.AuiManager.GetManager(self.frame).GetPane(PANE)

    def on_frame_close(self, e):
        """layers as they were, straight to the board: KiCad writes them down when the window closes"""
        e.Skip()
        if self.shown and self.layers:
            pcbnew.GetBoard().SetVisibleLayers(self.layers); self.closing = time.monotonic()

    def stop(self):
        self.timer.Stop()
        for p in (self.page, self.board):
            if p and p.poll() is None:
                p.terminate()
        self.page = self.board = None

    def on_destroy(self, e):
        global panel
        if e.GetEventObject() is self:
            self.stop(); panel = None
        e.Skip()


def toggle(*_):
    """opens the panel, hides it or shows it again"""
    global panel
    f = frame()
    manager = wx.aui.AuiManager.GetManager(f) if f else None
    if not manager:
        return
    if panel:
        pane = manager.GetPane(PANE); pane.Show(not pane.IsShown())
        if pane.IsShown():
            if not panel.shown and not panel.busy:                          # иначе на плате ещё слои панели
                panel.layers = visible()
            panel.js("window.kc&&kc.again()")
        manager.Update(); return
    if BOARD not in Path(pcbnew.GetBoard().GetFileName()).name:
        wx.MessageBox("Атлас описывает карту AFE. Откройте плату MIRA_AFE.", "Атлас"); return
    if not PAGE.exists():
        wx.MessageBox(f"Нет страницы атласа:\n{PAGE}", "Атлас"); return
    panel = Atlas(f)
    w = max(520, min(760, f.GetClientSize().width * 2 // 5))
    manager.AddPane(panel, wx.aui.AuiPaneInfo().Name(PANE).Caption("Атлас").Left().Layer(6).BestSize(w, 800).MinSize(420, 300).CloseButton(True).MaximizeButton(False))
    manager.Update(); wx.CallAfter(panel.start)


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


def entries(menu):
    for i in menu.GetMenuItems():
        if i.GetSubMenu():
            yield from entries(i.GetSubMenu())
        elif i.GetItemLabelText() == NAME:
            yield i.GetId()


class Buttons(wx.Timer):
    """KiCad takes any run of a plugin for a change of the board: an empty step in Undo and «save changes?» on the way out. The panel changes nothing,
    so its button and its line in the menu are answered here, before KiCad. They get new numbers when toolbars are rebuilt, hence the timer."""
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
        new = ids - self.known.setdefault(f.GetHandle(), set())
        for i in new:
            f.Bind(wx.EVT_MENU, toggle, id=i)
        self.known[f.GetHandle()] |= new


def register():
    global buttons
    Plugin().register()
    buttons = Buttons(); buttons.Start(1000)
