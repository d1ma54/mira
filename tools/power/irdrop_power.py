#!/usr/bin/env python3
"""irdrop_power.py BOARD : DC drops of the Power card at full current over the real copper (35 um on all layers since 0.5.0), and the error of the measuring lines.
Uses the solver of tools/upper/finish/irdrop.py. All rails are solved in parallel (about 20 s)."""
import sys, os, re, multiprocessing as mp
H = os.path.dirname(os.path.abspath(__file__)); S = open(os.path.join(H, '../upper/finish/irdrop.py')).read()
S = S.replace('.035 if l in (pcbnew.F_Cu, pcbnew.B_Cu) else .0175', '.035'); i, j = S.index("AV = '1 4 7"), S.index('def points(t):'); S = S[:i] + S[j:S.index('for n, R in RAILS.items():')]
def sub(a, b):
    global S
    assert S.count(a) == 1, a; S = S.replace(a, b)
# here tracks end inside pours and pours of one net touch each other: a track end is a contact of the pour, all pours of a net on a layer are one sheet
sub("        for ref, p in pads[net]:\n", "        for t in seg:\n            for q in points(t): pts[t.GetLayer()].append((('t', t.GetLayer(), net, round(q[0], 2), round(q[1], 2)), q, mm(t.GetWidth()) / 2))\n        for ref, p in pads[net]:\n")
sub("""        for z in b.Zones():
            if z.GetNetname() != net or z.IsTeardropArea(): continue
            for l in z.GetLayerSet().Seq():
                fp = z.GetFilledPolysList(l);""", """        for l in CU:
            fp = pcbnew.SHAPE_POLY_SET(); z = net
            for zz in b.Zones():
                if zz.GetNetname() == net and not zz.IsTeardropArea() and zz.IsOnLayer(l): fp.BooleanAdd(zz.GetFilledPolysList(l))
            if fp.OutlineCount():
                fp.Inflate(3000, pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000);""")
S = S.replace("z.m_Uuid.AsString()", "0")
def C(*n): return [('J101.%d' % k, .02) for k in n]
def R(src, nets, load, feed=(), v=5, note=''): return dict(v=v, src=src, nets=nets, links=[], load=load, feed=list(feed), lo=0, note=note)
A, B5, B3 = 'Net-(D101-A1)', 'Net-(D205-K)', 'Net-(D206-K)'
RAILS = {
 '24 V contacts -> Q101': R('SLOT', [A], {'Q101.3': 4.1}, C(3, 11, 13, 17, 19, 23, 31, 35)), 'Q101 -> U101': R('Q101.2', ['Net-(Q101-D)'], {'U101.1': 2.05, 'U101.2': 2.05}),
 'U101 -> R109': R('U101.17', ['Net-(D102-K)'], {'R109.1': 4.1, 'U102.10': 0}), '+24V bus': R('R109.2', ['+24V'], {**{'U201.' + p: .4 for p in ('20', '21', '22')}, **{'U203.' + p: .13 for p in ('20', '21', '22')}, 'Q301.7': .5, 'Q301.8': .5, 'R310.1': 1.0, 'U104.8': .4, 'U301.3': .01, 'U102.9': 0, 'U304.10': 0}),
 '+5V before shunt': R('L201.2', [B5], {'R205.1': 4, 'U202.10': 0}), '+5V shunt to limiter': R('R205.2', ['Net-(U202-IN-)'], {'U207.5': 4, 'U202.9': 0}), '+5V to slot': R('U207.6', ['+5V'], {'SLOT': 4, 'U202.8': 0}, C(125, 126, 127, 128, 129, 130, 131, 269, 270, 271, 272, 273, 274, 275)),
 '+3V3 before shunt': R('L202.2', [B3], {'R211.1': 2.5, 'U204.10': 0}), '+3V3 shunt to limiter': R('R211.2', ['Net-(U204-IN-)'], {'U208.5': 2.5, 'U204.9': 0}), '+3V3 to slot': R('U208.6', ['+3V3'], {'SLOT': 2.5, 'U204.8': 0}, C(133, 134, 135, 136, 277, 278, 279, 280)),
 '+18V before shunt': R('U301.26', ['Net-(U301-ISP)'], {'R308.1': 1.2, 'U302.10': 0, 'U301.12': 0}), '+18V after shunt': R('R308.2', ['Net-(U301-ISN)'], {'L302.1': 1.2, 'U302.9': 0, 'U301.13': 0}), '+18V to slot': R('L302.2', ['+18V'], {'SLOT': 1.2}, C(117, 118, 119, 261, 262, 263)),
 '-18V input': R('R310.2', ['Net-(U303-VIN)'], {'U303.2': 1.0, 'U304.9': 0}), '-18V output': R('D302.2', ['Net-(D302-A)'], {'L304.1': 1.2, 'U303.7': 0}), '-18V to slot': R('L304.2', ['-18V'], {'SLOT': 1.2, 'R319.2': 0}, C(121, 122, 123, 265, 266, 267)),
 'FAN_24V': R('U104.7', ['Net-(U104-OUT)'], {'SLOT': .4}, C(110, 254)), '+3V3_AON': R('L101.2', ['+3V3_AON'], {'U401.8': .06, 'U404.14': .005, 'U405.14': .005, 'U406.14': .005, 'U407.5': .005, 'R413.1': .003, 'SLOT': .05, 'R118.1': 0, 'U305.8': .002}, C(138, 282)),
}
def run(k):
    import io, contextlib; f = io.StringIO(); g = {'__name__': 'x'}; a = sys.argv; sys.argv = [a[0], a[1]]
    with contextlib.redirect_stdout(f):
        try: exec(S, g); g['solve'](k, RAILS[k])
        except Exception as e: print(k, 'ERROR', repr(e))
    return f.getvalue()
if __name__ == '__main__':
    with mp.get_context('fork').Pool(4) as p:
        for t in p.imap(run, RAILS): print(t, end='', flush=True)
