#!/usr/bin/env python3
"""ids.py IN OUT : SLOT_ID0..2 between R232..R234 and U219 straight across (locked, so dump.py keeps them); the rest of these nets is laid by ortho.cpp (30.12.2026)."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); V = lambda x, y: pcbnew.VECTOR2I(round(x * 1e6), round(y * 1e6)); KEEP = []
PATH = {'SLOT_ID2': [(70.57, 33.75), (71.0, 33.75), (71.0, 34.05), (71.7375, 34.05)], 'SLOT_ID1': [(70.57, 34.55), (71.7375, 34.55)], 'SLOT_ID0': [(70.57, 35.35), (71.0, 35.35), (71.0, 35.05), (71.7375, 35.05)]}; R = .1
def add(n, a, c, m=None):
    o = pcbnew.PCB_ARC(b) if m else pcbnew.PCB_TRACK(b); o.SetStart(V(*a)); o.SetEnd(V(*c)); m and o.SetMid(V(*m)); o.SetWidth(100000); o.SetLayer(pcbnew.B_Cu); o.SetNet(n); o.SetLocked(True); b.Add(o)
for s, p in PATH.items():
    net = next(v for k, v in b.GetNetInfo().NetsByName().items() if str(k).split('/')[-1] == s)
    for t in list(b.GetTracks()):
        if t.GetNetname() == net.GetNetname() and t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.B_Cu and all(70.2 < q.x / 1e6 < 72.2 and 33.4 < q.y / 1e6 < 35.7 for q in (t.GetStart(), t.GetEnd())): b.Remove(t); KEEP.append(t)
    last = p[0]
    for i in range(1, len(p) - 1):
        a, c, d = p[i - 1:i + 2]; u = [(a[k] > c[k]) - (a[k] < c[k]) for k in (0, 1)]; v = [(d[k] > c[k]) - (d[k] < c[k]) for k in (0, 1)]; s1 = tuple(c[k] + u[k] * R for k in (0, 1)); e = tuple(c[k] + v[k] * R for k in (0, 1)); m = tuple(c[k] + (u[k] + v[k]) * R * (1 - .5 ** .5) for k in (0, 1)); add(net, last, s1); add(net, s1, e, m); last = e
    add(net, last, p[-1])
b.Save(sys.argv[2])
