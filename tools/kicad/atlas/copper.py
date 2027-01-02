"""Copper areas of other nets put out on the screen, and only there: neither the board nor its file changes.

KiCad draws either all areas or none. Its own VIEW::SetVisible hides one item, but Python has no door to it, so it is called straight from libkigal.
That is only done in the version it was tried in, and only when everything read on the way fits: memory is read through /proc/self/mem, where a wrong address
is an error and not a crash, every area must name the same view, and the view must be an object of KiCad. Otherwise nothing is hidden."""
import ctypes
import struct

import pcbnew

VERSION, LIB = "10.0.8", "libkigal.so.10.0.8"
DATA = 16                                                                      # VIEW_ITEM: where its place in the view is kept; its first field is the view


def read(m, a):
    m.seek(a); return struct.unpack("Q", m.read(8))[0]


def views(items):
    """(the view, addresses of the items) or None if anything looks odd"""
    if not pcbnew.GetBuildVersion().startswith(VERSION):
        return None
    try:
        own = [[int(x, 16) for x in l.split()[0].split("-")] for l in open("/proc/self/maps") if LIB in l or "_pcbnew.kiface" in l]; inside = lambda a: any(b <= a < e for b, e in own)
        with open("/proc/self/mem", "rb", 0) as m:
            at = [int(i.this) for i in items]; seen = set()
            if not at or not all(inside(read(m, a)) for a in at):              # the table of functions of a real object lies in KiCad itself
                return None
            for a in at:
                seen.add(read(m, read(m, a + DATA)))
            return (seen.pop(), at) if len(seen) == 1 and inside(read(m, next(iter(seen)))) else None
    except (OSError, ValueError, TypeError, AttributeError, struct.error):
        return None


def only(nets, name=lambda z: z.GetNetname()):
    """areas of these nets are seen, the others not; None: all are seen again. True if it was done. Teardrops belong to the tracks and stay"""
    Z = [z for z in pcbnew.GetBoard().Zones() if not z.IsTeardropArea()]; v = views(Z)
    if not v:
        return False
    L = ctypes.CDLL(LIB); show = L._ZN5KIGFX4VIEW10SetVisibleEPNS_9VIEW_ITEMEb; show.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool]; show.restype = None
    for z, a in zip(Z, v[1]):
        show(v[0], a, nets is None or name(z) in nets)
    return True
