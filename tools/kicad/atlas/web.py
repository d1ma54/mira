"""The atlas page in a window of its own, put inside the panel of the board editor. web.py XID URL WIDTH HEIGHT DARK

A web view inside the KiCad window made KiCad wipe and redraw the whole window at every frame of the page. This one has its own process and
its own X window, KiCad only gives it the place. One JSON message a line: stdin {"js": code} | {"size": [w, h]} | {"on": bool}, stdout what the page says.
"""
import ctypes
import json
import os
import sys
import threading

os.environ["GDK_BACKEND"] = "x11"                                           # KiCad сам всегда на X11
import gi

gi.require_version("Gdk", "3.0"); gi.require_version("Gtk", "3.0"); gi.require_version("WebKit2", "4.1"); gi.require_version("GdkX11", "3.0")
from gi.repository import Gdk, GdkX11, GLib, Gtk, WebKit2                    # noqa: F401

X = ctypes.CDLL("libX11.so.6"); X.XOpenDisplay.restype = ctypes.c_void_p
PD, W = ctypes.c_void_p, ctypes.c_ulong
X.XReparentWindow.argtypes = [PD, W, W, ctypes.c_int, ctypes.c_int]; X.XSetInputFocus.argtypes = [PD, W, ctypes.c_int, W]
X.XGetInputFocus.argtypes = [PD, ctypes.POINTER(W), ctypes.POINTER(ctypes.c_int)]; X.XSync.argtypes = [PD, ctypes.c_int]
HANDLER = ctypes.CFUNCTYPE(ctypes.c_int, PD, PD); quiet = HANDLER(lambda d, e: 0)

# the keys go to the page while the mouse is over it and something in it was clicked, as in the other panels of KiCad
FOCUS = """for(const [t,k] of [['pointerdown','take'],['pointerleave','give'],['pointerenter','back']])document.documentElement.addEventListener(t,()=>
webkit.messageHandlers.focus.postMessage(k+(t==='pointerenter'&&!/INPUT|TEXTAREA/.test(document.activeElement?.tagName)?'?':'')),true)"""


class Page:
    def __init__(self, parent, url, w, h, dark):
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", dark)
        self.parent, self.other = parent, 0
        self.win = Gtk.Window(type=Gtk.WindowType.POPUP); self.win.set_default_size(w, h)
        content = WebKit2.UserContentManager()
        for n, f in (("kicad", self.said), ("focus", self.focus)):
            content.connect(f"script-message-received::{n}", f); content.register_script_message_handler(n)
        S = WebKit2.UserScript
        content.add_script(S("window.kicad=webkit.messageHandlers.kicad", WebKit2.UserContentInjectedFrames.TOP_FRAME, WebKit2.UserScriptInjectionTime.START))
        content.add_script(S(FOCUS, WebKit2.UserContentInjectedFrames.TOP_FRAME, WebKit2.UserScriptInjectionTime.END))
        self.view = WebKit2.WebView.new_with_user_content_manager(content)
        c = Gdk.RGBA(); c.parse("#16191c" if dark else "#ffffff"); self.view.set_background_color(c)
        self.win.add(self.view); self.win.realize()
        self.d = X.XOpenDisplay(None); X.XSetErrorHandler(quiet)            # окно KiCad могло уже закрыться
        self.xid = self.win.get_window().get_xid()
        Gdk.Display.get_default().sync(); X.XReparentWindow(self.d, self.xid, parent, 0, 0); X.XSync(self.d, 0)
        self.win.show_all(); self.win.move(0, 0); self.win.resize(w, h); self.view.load_uri(url)

    def said(self, _, r):
        print(r.get_js_value().to_string(), flush=True)

    def focus(self, _, r):
        k = r.get_js_value().to_string(); now, how = W(), ctypes.c_int()
        X.XGetInputFocus(self.d, ctypes.byref(now), ctypes.byref(how))
        if k in ("take", "back") and now.value != self.xid:
            self.other = now.value; X.XSetInputFocus(self.d, self.xid, 2, 0)
        elif k == "give" and now.value == self.xid and self.other > 1:
            X.XSetInputFocus(self.d, self.other, 2, 0)
        X.XSync(self.d, 0)

    def told(self, m):
        if "size" in m:
            self.win.resize(*(max(1, v) for v in m["size"]))
        if "on" in m:
            self.view.set_sensitive(m["on"])                                # пока KiCad ждёт ответа в своём окне, страница молчит
        if "js" in m:
            self.view.evaluate_javascript(m["js"], -1, None, None, None, None)
        return False


def main():
    xid, url, w, h, dark = sys.argv[1:]; page = Page(int(xid), url, int(w), int(h), dark == "1")

    def feed():
        for line in sys.stdin:
            GLib.idle_add(page.told, json.loads(line))
        GLib.idle_add(Gtk.main_quit)

    threading.Thread(target=feed, daemon=True).start(); Gtk.main()


if __name__ == "__main__":
    main()
