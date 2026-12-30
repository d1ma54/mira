#!/usr/bin/env python3
"""finger_vias_3112.py IN OUT : FAULT_N (contact 216) and SLOT_ID1 (contact 256) enter their gold fingers at the upper end, y 86.1, like the other lines,
not in the middle where the contact of the socket rubs (standard finger: 0.20-2.80 mm from the card edge). C#04 of all channels becomes 4.7 pF."""
import sys, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; U = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)); L = b.GetLayerID('In6.Cu'); Y = 86.1
def find(net, kind, a, e=None):
    for t in b.GetTracks():
        if not t.GetNetname().endswith('/' + net) or (t.Type() == pcbnew.PCB_VIA_T) != (kind == 'v'): continue
        P = {(round(mm(q.x), 3), round(mm(q.y), 3)) for q in (t.GetStart(), t.GetEnd())}
        if P == ({a, e} if e else {a}): return t
    raise SystemExit(f'not found {net} {a} {e}')
def arc(like, s, m, e):
    t = pcbnew.PCB_ARC(b); t.SetLayer(L); t.SetWidth(like.GetWidth()); t.SetNet(like.GetNet()); t.SetStart(U(*s)); t.SetMid(U(*m)); t.SetEnd(U(*e)); b.Add(t)
def line(like, s, e):
    t = pcbnew.PCB_TRACK(b); t.SetLayer(L); t.SetWidth(like.GetWidth()); t.SetNet(like.GetNet()); t.SetStart(U(*s)); t.SetEnd(U(*e)); b.Add(t)
k = .8 * (1 - math.sqrt(.5))
# contact 216: the line comes down at x 85.35 and turns to the finger 1.65 mm earlier
v = find('FAULT_N', 'v', (83.85, 87.75)); h = find('FAULT_N', 't', (84.55, 87.75), (83.85, 87.75)); d = find('FAULT_N', 't', (85.35, 80.35), (85.35, 86.95))
r = find('FAULT_N', 't', (85.35, 86.95), (84.55, 87.75)); s = find('FAULT_N', 't', (83.85, 87.75), (83.85, 85.8))
line(d, (85.35, 80.35), (85.35, Y - .8)); arc(d, (85.35, Y - .8), (85.35 - k, Y - k), (84.55, Y)); line(d, (84.55, Y), (83.85, Y)); v.SetPosition(U(83.85, Y))
for t in (h, d, r, s): b.Remove(t)
# contact 256: the line runs below the fingers as before and turns up inside its own one
v = find('SLOT_ID1', 'v', (122.95, 87.595)); h = find('SLOT_ID1', 't', (122.95, 87.595), (102.6, 87.595)); y = 87.595
line(h, (102.6, y), (122.15, y)); arc(h, (122.15, y), (122.95 - k, y - k), (122.95, y - .8)); line(h, (122.95, y - .8), (122.95, Y)); v.SetPosition(U(122.95, Y)); b.Remove(h)
n = 0
for c in range(7, 23):
    f = b.FindFootprintByReference(f'C{c}04'); assert f.GetValue() == '2.2p C0G', f.GetValue(); f.SetValue('4.7p C0G'); f.SetField('LCSC', 'C325453'); n += 1
b.Save(sys.argv[2]); print('fingers 2, capacitors', n)
