#!/usr/bin/env python3
"""relay.py BOARD OUT SECONDS NET [NET ...] : lifts one net at a time above the channels (y < 44.72) and lays it again with
netjoin.py (45 degree pieces, rounded bends). Kept only if length + 2.5 mm per via drops by 8 % or more; otherwise put back."""
import sys, time, math; sys.path.insert(0, __file__.rsplit('/', 2)[0])
import pcbnew, netjoin as nj, gridroute as gr
from pairlib import round_path, emit
fn, out, budget = sys.argv[1], sys.argv[2], float(sys.argv[3]); b = pcbnew.LoadBoard(fn); it = gr.Items(b); mm = pcbnew.ToMM; Y = pcbnew.FromMM(44.72); T0 = time.time()
gr.RV = nj.RV = 0.2; gr.M = 0.002          # via 0.4 mm, clearances exactly as the board rules
NAMES = {str(n).split('/')[-1]: str(n) for n in b.GetNetsByName().keys()}; NAMES.update({str(n): str(n) for n in b.GetNetsByName().keys()}); KEEP = []
cost = lambda T: sum(mm(t.GetLength()) if t.Type() != pcbnew.PCB_VIA_T else 2.5 for t in T); tot = [0, 0, 0, 0]
for s in sys.argv[4:]:
    if time.time() - T0 > budget: print('time is up before', s); break
    net = NAMES[s.replace('/', '{slash}') if s.replace('/', '{slash}') in NAMES else s]; mine = [t for t in b.GetTracks() if t.GetNetname() == net]
    lift = [t for t in mine if max(t.GetStart().y, t.GetEnd().y) < Y]; old = cost(lift); best = None
    if not lift: continue
    drops = [z for z in b.Zones() if z.IsTeardropArea() and z.GetNetname() == net and z.GetBoundingBox().GetBottom() < Y]
    str0, svi = list(it.tr), list(it.vi)
    for t in lift + drops: b.Remove(t)
    KEEP += lift + drops
    keepn = [t for t in mine if t not in lift]
    base = gr.Items.__new__(gr.Items); base.pd = it.pd; base.tr = [a for a in it.tr if a[6] != net]; base.vi = [v for v in it.vi if v[5] != net]
    for t in keepn:                                            # what stays of this net
        if t.Type() == pcbnew.PCB_VIA_T: base.vi.append((mm(t.GetX()), mm(t.GetY()), mm(t.GetWidth(t.TopLayer())) / 2, t.TopLayer(), t.BottomLayer(), net, t.GetViaType() == pcbnew.VIATYPE_THROUGH))
        else: base.tr.append((mm(t.GetStart().x), mm(t.GetStart().y), mm(t.GetEnd().x), mm(t.GetEnd().y), mm(t.GetWidth()) / 2, t.GetLayer(), net, t.GetNetClassName()))
    for vc, mg in ((3.0, 4.0), (6.0, 7.0)):
        w = gr.Items.__new__(gr.Items); w.pd = base.pd; w.tr = list(base.tr); w.vi = list(base.vi)
        j = nj.Joiner(b, w, log=lambda *a: None); ok, L, nt, nm = j.join(net, margin=mg, viacost=vc, limit=6000000)
        if ok and (best is None or L + 2.5 * (nt + nm) < best[0]): best = (L + 2.5 * (nt + nm), j, w, L, nt + nm)
    ol, ov = sum(mm(t.GetLength()) for t in lift if t.Type() != pcbnew.PCB_VIA_T), sum(t.Type() == pcbnew.PCB_VIA_T for t in lift)
    if best and best[0] < .92 * old:
        _, j, w, L, nv = best; it.tr, it.vi = w.tr, w.vi
        for pts, layer, n in j.new_tracks: emit(b, round_path([(p[0], p[1], 0.3) for p in pts]), layer, b.FindNet(n), 0.1)
        for x, y, n, thr, top, bot in j.new_vias:
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))); v.SetNet(b.FindNet(n))
            if thr: v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(.4)); v.SetDrill(pcbnew.FromMM(.3))
            else: v.SetViaType(pcbnew.VIATYPE_MICROVIA); v.SetLayerPair(top, bot); v.SetWidth(top, pcbnew.FromMM(.25)); v.SetDrill(pcbnew.FromMM(.1))
            b.Add(v)
        print('%-22s %5.1f -> %5.1f mm, vias %2d -> %2d' % (s[:22], ol, L, ov, nv), flush=True); tot = [a + c for a, c in zip(tot, (ol, L, ov, nv))]
    else:
        for t in lift + drops: b.Add(t)
        it.tr, it.vi = str0, svi; print('%-22s stays (%s)' % (s[:22], 'no way' if not best else 'new %.0f against %.0f' % (best[0], old)), flush=True)
print('kept nets: %.0f -> %.0f mm, vias %d -> %d, %.0f s' % (*tot, time.time() - T0))
pcbnew.ZONE_FILLER(b).Fill(b.Zones()); b.Save(out)
