#!/usr/bin/env python3
"""clean.py IN OUT DRC.json : takes out what the DRC of IN calls dangling (vias that nothing uses any more, crumbs of arcs) and unlocks the helper links. The number of open links must not change (30.12.2026)."""
import sys, json, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); b.BuildConnectivity(); u0 = b.GetConnectivity().GetUnconnectedCount(False); KEEP = []; n = 0
ids = {v['items'][0]['uuid']: v['type'] for v in json.load(open(sys.argv[3]))['violations'] if 'dangling' in v['type']}
for t in list(b.GetTracks()):
    if t.m_Uuid.AsString() in ids and (t.Type() == pcbnew.PCB_VIA_T or t.GetLength() < 200000):
        k = [z for z in b.Zones() if z.IsTeardropArea() and z.GetNetCode() == t.GetNetCode() and z.IsOnLayer(t.GetLayer()) and t.Type() == pcbnew.PCB_VIA_T and z.GetBoundingBox().Contains(t.GetPosition()) and z.GetBoundingBox().GetWidth() < 600000]
        b.Remove(t); KEEP.append(t); n += 1
    elif t.IsLocked() and 'SLOT_ID' in t.GetNetname(): t.SetLocked(False)
b.BuildConnectivity(); print('removed', n, 'open before', u0, 'after', b.GetConnectivity().GetUnconnectedCount(False)); b.Save(sys.argv[2])
