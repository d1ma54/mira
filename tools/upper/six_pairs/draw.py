#!/usr/bin/env python3
"""draw.py IN OUT : board side of the six new slot pairs of the AFE card, step 1 of run.sh (25.12, AFE 1.0.0).
Removes the old slot pairs, assigns the new balls and contacts, draws the twelve pairs of pairs12.py (In4) with their stubs, the contact
fan-out with its ground vias, the moved ends of two ADC pairs, and the slow lines that were solved by hand (left half of the
FPGA, slot address, I2C clock); moves D201, D202, R222, R223 to the top edge and C201, C203, C218, C219 by 0.05...0.2 mm.
The slow lines of the right half come from nego.py and are put in by apply.py."""
import sys, math
import board as K_; from board import *
import pairs12 as P
CHANGED = {n + s for n in P.PAIR for s in ('_P', '_N')} | set('SA_DP4 SA_DN4 SB_DP3 SB_DN3 PA_SDI I2C_SCL I2C_SDA SLOT_ID0 SLOT_ID1 SLOT_ID2 SRR_SCK SRR_RCK SRR_CLR_N SRR_SER PB_CONVST PB_CS_N PB_SCLK PB_BUSY PB_SDOA PB_SDOB PB_SDI '
    'SB_SCLK SB_SDIO DAC_A11_F DAC_A12_F DAC_A13_F Net-(U202-CLK) Net-(D201-A) Net-(D202-A)'.split())
if __name__ == '__main__':
    OUT = sys.argv[2]; b = load(sys.argv[1])
    CHANGED |= {str(n).split('/')[-1] for n in b.GetNetsByName().keys() if str(n).startswith('Net-(U201G-') and any(k in str(n) for k in ('IO0', 'IO1', 'IO2', 'IO3', 'CSSPIN', 'MCLK', 'IO6', 'IO7'))}
    tears(CHANGED)
    # ================================================================ 1. nets of balls and contacts
    if b.FindNet(FP + 'TX2_P') is None:
        # reused copper between the balls and the first vias (old TX0 -> TX4 with the halves exchanged, old RX1 -> LINK_CLK)
        for t in list(b.GetTracks()):
            s = sh(t)
            if s in ('TX0_P', 'TX0_N'):
                q = xy(t.GetPosition()) if t.Type() == C.PCB_VIA_T else xy(t.GetStart())
                if t.GetLayer() != I4 and q[1] < 40: t.SetNet(net('TX4_N' if s == 'TX0_P' else 'TX4_P'))
            elif s in ('RX1_P', 'RX1_N'):
                q = xy(t.GetPosition()) if t.Type() == C.PCB_VIA_T else xy(t.GetStart())
                if t.GetLayer() != I4 and q[1] < 40: t.SetNet(net('_LINK' + s[3:]))
        for n in ('TX0', 'TX1', 'RX0', 'RX1', 'TRIG', 'LINK_CLK'):
            for h in 'PN': rip('%s_%s' % (n, h))
        for h in 'PN':
            for t in list(b.GetTracks()):
                if sh(t) == '_LINK_' + h: t.SetNet(net('LINK_CLK_' + h))
            drop(net('_LINK_' + h))
    u, j = b.FindFootprintByReference('U201'), b.FindFootprintByReference('J101')
    def pad(f, n):
        for p in f.Pads():
            if p.GetNumber() == str(n): return p
    BALLS = {}
    for n, (l, r) in P.BALL.items(): BALLS[l] = n + '_P'; BALLS[r] = n + '_N'
    BALLS.update({'N12': 'SA_DP4', 'M12': 'SA_DN4', 'N5': 'SB_DN3', 'M5': 'SB_DP3', 'D14': 'SLOT_ID2'})
    FREE_BALLS = {'P11': 'PR38A', 'P12': 'PR38B', 'F12': 'PR8D'}
    for p in u.Pads():
        if p.GetNumber() in BALLS: p.SetNet(net(BALLS[p.GetNumber()]))
        elif p.GetNumber() in FREE_BALLS: p.SetNet(b.FindNet(''))
    CONT = {}
    for n, c in P.CONTACT.items(): CONT[c] = n + '_P'; CONT[c + 1] = n + '_N'
    G = b.FindNet('GND')
    for c in list(range(78, 113)) + list(range(222, 254)):
        p = pad(j, c); s = p.GetNetname()
        if c in CONT: p.SetNet(net(CONT[c]))
        elif 'LINE' in s or 'I2C' in s: pass
        elif 82 <= c <= 96 or 226 <= c <= 241 or c in (246, 249, 252): p.SetNet(G)
    # ================================================================ 2. the pairs
    def pair_radii(l, r, h):
        """bend radii: concentric where both halves turn together"""
        def turn(a, m, c): return (m[0] - a[0]) * (c[1] - m[1]) - (m[1] - a[1]) * (c[0] - m[0])
        out = []
        for own, oth in ((l, r), (r, l)):
            rr = [0.0] * len(own)
            for i in range(1, len(own) - 1):
                t = turn(own[i - 1], own[i], own[i + 1]); best = None
                for k in range(1, len(oth) - 1):
                    d = math.dist(own[i], oth[k])
                    if d < .62 and turn(oth[k - 1], oth[k], oth[k + 1]) * t > 0 and (best is None or d < best[0]): best = (d, k)
                rr[i] = R0 = .85 if 45.3 < own[i][1] < 46.1 else .35      # the bend south of the FPGA starts inside its courtyard
                if best:
                    a, m, c = own[i - 1], own[i], own[i + 1]; q = oth[best[1]]
                    u1 = ((m[0] - a[0]), (m[1] - a[1])); n1 = math.hypot(*u1); s = (u1[0] * (q[1] - m[1]) - u1[1] * (q[0] - m[0])) / n1      # > 0: partner on the right-hand side (y down)
                    gap = abs(s)
                    inner = s * t > 0           # partner on the inside of the bend -> this one is the outer line
                    rr[i] = R0 + (gap if inner else 0)
            out.append(rr)
        return out
    for n, (l, r) in P.PAIR.items():
        rl, rr = pair_radii(l, r, .15)
        for pts, rad, h in ((l, rl, 'P'), (r, rr, 'N')):
            line(n + '_' + h, I4, [(p[0], p[1], q) for p, q in zip(pts, rad)], .09)
            if n not in ('TX4', 'LINK_CLK'): via(n + '_' + h, *pts[0])
            via(n + '_' + h, *pts[-1])
    for (n, h), pts in P.FST.items(): line(n + ('_P' if h == 'L' else '_N'), F, pts, .09, .2)
    # ---------------------------------------------------------------- contact fan-out
    YB = 85.95
    def fan(name, layer, pts, w=.09): line(name, layer, pts, w, .15)
    K = P.k; YU, YD = P.YU, P.YD
    for n, i, up, x2 in (('TX0', 0, 'R', 98.03), ('TX2', 5, 'L', 100.65), ('RX0', 10, 'R', 103.145), ('TRIG', 15, 'L', 105.75), ('TX5', 20, 'R', 108.245)):      # front contacts
        yl, yr = (YU, YD) if up == 'L' else (YD, YU)
        fan(n + '_P', F, [(K(i), yl), (K(i), YB)])
        d = x2 - K(i + 1); fan(n + '_N', F, [(K(i + 1), yr), (x2, yr + d), (x2, YB)])
    for n, i, up in (('TX1', 2, 'R'), ('TX3', 7, 'L'), ('RX1', 12, 'R'), ('TX4', 17, 'L'), ('TX6', 22, 'R')):                                                    # back contacts
        yl, yr = (YU, YD) if up == 'L' else (YD, YU)
        fan(n + '_P', B, [(K(i), yl), (K(i), YB)]); fan(n + '_N', B, [(K(i + 1), yr), (K(i + 1), YB)])
    e7 = [P.PAIR['TX7'][i][-1] for i in (0, 1)]; el = [P.PAIR['LINK_CLK'][i][-1] for i in (0, 1)]
    fan('TX7_P', B, [e7[0], (e7[0][0], YB)]); fan('TX7_N', B, [e7[1], (e7[1][0], YB)])
    fan('LINK_CLK_P', B, [el[0], (el[0][0], YB)]); fan('LINK_CLK_N', B, [el[1], (118.5, el[1][1] + 118.5 - el[1][0]), (118.5, YB)])
    # ---------------------------------------------------------------- ground at the contacts
    def gone(l, a, c):
        y = max(a[1], c[1]); x0, x1 = min(a[0], c[0]), max(a[0], c[0])
        if l == I6: return y > 81.7 and 102 < x0 and x1 < 117
        if l == F:
            if any(near(q, p, .002) for q in (a, c) for p in ((116.075, 82.3), (116.575, 81.8), (106.975, 83.65), (106.275, 83.8), (106.275, 83.5433), (106.8683, 83.65), (106.7286, 83.65), (108.3982, 84.2232))): return True      # stubs left of the old forks
            if min(a[1], c[1]) < 81.7: return False
            for q in (((97.875, 84.8), (99.375, 83.3)), ((97.875, 85.35), (97.875, 84.8))):
                if near(a, q[0]) and near(c, q[1]) or near(a, q[1]) and near(c, q[0]): return True
            if y > 84.85 and 97.4 < x0 < 98.9 or y > 85.7 and 96.8 < x0 and x1 < 97.5: return True                               # fork to contacts 82-84
            if 99.9 < x0 and x1 < 109.99 and y > 82.3 and not (y < 84.23 and x0 > 106.2): return True
            if 99.9 < x0 and x1 < 109.99 and y > 81.9 and x0 < 106: return True
            if near((x0, 0), (116.075, 0)) and x1 < 116.1 or near((x0, 0), (118.075, 0)) and x1 < 118.1: return True
            if near((x0, 0), (121.075, 0)) and x1 < 121.1: return True
            return False
        if l == B:
            if x1 < 98.0 and x0 > 97.4 and y > 84.8: return True
            if y > 85.7 and (96.8 < x0 and x1 < 97.5 or 109.5 < x0 and x1 < 110): return True
            if near((x0, 0), (97.875, 0)) or near(a, (97.875, 84.8)) or near(c, (97.875, 84.8)): return True
            if near((x0, 0), (100.275, 0), .05): return True
        return False
    for t in list(b.GetTracks()):
        if t.GetNetname() != 'GND': continue
        if t.Type() == C.PCB_VIA_T:
            x, y = xy(t.GetPosition())
            if 102 < x < 117.5 and y > 85.5: drop(t)
        elif gone(t.GetLayer(), xy(t.GetStart()), xy(t.GetEnd())): drop(t)
    for l in (F, B): line('GND', l, [(99.375, 83.25), (99.375, 83.3), (98.5, 84.175), (97.4, 84.175), (96.6, 84.975), (96.6, 85.9)], .1)
    line('GND', B, [(97.2, 85.8), (96.875, 85.8)], .1)
    def gpad(i, y, f1, f2):
        x = K(i); via('GND', x, y)
        if y > 85.1:
            line('GND', F, [(x, y), (x - .215, y + .215), (x - .215, YB)], .15, .1); line('GND', B, [(x, y), (x + .335, y + .335), (x + .335, YB)], .15, .1)
        else:
            line('GND', F, [(x, y), (x, 85.5), (x - .115, 85.615), (x - .115, YB)], .1, .1)
            line('GND', I6, [(x, y), (x, 85.7), (x + .4, 86.1)], .15, .1); micro('GND', x + .4, 86.1, 'B')
    for i, y in ((4, YD), (9, YU), (14, YD), (19, YU), (24, YD)): gpad(i, y, 0, 0)
    line('GND', F, [(109.715, 85.35), (110.0, 85.635), (110.0, YB)], .15, .1); line('GND', F, [(110.4, 85.85), (110.8, 85.85)], .15)
    via('GND', 116.78, 85.1); line('GND', B, [(116.78, 85.1), (116.78, YB)], .15); line('GND', F, [(116.575, 81.81), (116.575, 84.6), (116.78, 84.805), (116.78, 85.1)], .15, .15)
    line('GND', F, [(116.78, 85.1), (116.35, 85.53), (116.35, YB)], .1, .1)
    line('GND', F, [(118.065, 81.81), (118.565, 82.31), (118.565, 85.035), (118.05, 85.55), (118.05, YB)], .1, .15)
    line('GND', F, [(120.6, 85.75), (121.05, 85.75)], .1)
    # ================================================================ 3. moved ends of two ADC pairs (In1)
    CUT = {'SA_DP4': lambda x: x > 79.305, 'SA_DN4': lambda x: x > 79.305, 'SB_DP3': lambda x: x < 94.35, 'SB_DN3': lambda x: x < 94.35}
    ENDS = {'SA_DP4': [(79.33, 33.4), (83.4, 33.4), (84.025, 34.025), (84.025, 34.2)], 'SA_DN4': [(79.33, 33.9), (83.25, 33.9), (83.6, 34.25), (83.6, 34.575), (84.025, 35.0)],
            'SB_DN3': [(94.33, 33.4), (90.4, 33.4), (89.625, 34.175), (89.625, 34.2)], 'SB_DP3': [(94.33, 33.9), (90.6, 33.9), (90.0, 34.5), (90.0, 34.625), (89.625, 35.0)]}
    for n, f in CUT.items():
        rip(n, lambda l, a, c: l == I1 and f(a[0]) and f(c[0]), lambda x, y: f(x) and x < 95 and x > 79)
        line(n, I1, ENDS[n], .09, .2); micro(n, *ENDS[n][-1], 'F')
    # ================================================================ 4. slow lines on the left half
    rip('PA_SDI', lambda l, a, c: l == I1, lambda x, y: False)
    line('PA_SDI', I1, [(79.025, 32.4), (79.225, 32.6), (84.45, 32.6), (84.87, 33.02), (84.87, 34.97), (84.425, 35.415), (84.425, 37.0), (84.375, 37.05)])
    rip('I2C_SCL', lambda l, a, c: l == I6 and (near(a, (85.538, 32.25), .02) and near(c, (78.8, 32.25), .02) or near(c, (85.538, 32.25), .02) and near(a, (78.8, 32.25), .02)), lambda x, y: False)
    line('I2C_SCL', I6, [(85.538, 32.25), (84.85, 32.25), (84.5, 32.6), (80.8, 32.6), (80.45, 32.25), (78.8, 32.25)])
    rip('I2C_SDA', lambda l, a, c: l == I6 and 78.85 < min(a[0], c[0]) and max(a[0], c[0]) < 86.11, lambda x, y: False)
    line('I2C_SDA', I6, [(78.9, 32.55), (80.25, 32.55), (81.1, 33.4), (84.9, 33.4), (86.1, 32.2)])
    move('C201', 0, -.15); move('C218', .05, 0)
    rip('+1V1', lambda l, a, c: l == I6 and near(a, (85.3732, 35.2232), .002) and near(c, (85.1964, 35.15), .002) or near(c, (85.3732, 35.2232), .002) and near(a, (85.1964, 35.15), .002), lambda x, y: False)
    rip('+1V1', lambda l, a, c: (l == B and max(a[0], c[0]) < 83 and min(a[0], c[0]) > 82) or (l == I6 and min(a[0], c[0]) > 82.8 and max(a[0], c[0]) < 85.31 and a[1] + c[1] < 70.31 and abs(a[0] - c[0]) > .02), lambda x, y: near((x, y), (82.9, 32.9)))
    line('+1V1', B, [(82.425, 32.3), (82.425, 33.9), (82.725, 34.2), (82.9, 34.2)]); micro('+1V1', 82.9, 34.2, 'B')
    line('+1V1', I6, [(82.9, 34.2), (84.9, 34.2), (85.3, 34.6)])
    # supply of VCCAUX ball G11: 0.1 mm over its whole way from the fork to the ball (0.16 has no room between the vias of TX2; 20 mA, 1 mV)
    rip('Net-(C210-Pad1)', lambda l, a, c: l == B and max(a[0], c[0]) < 85.585 and 33.84 < min(a[1], c[1]) and max(a[1], c[1]) < 39.01 and min(a[0], c[0]) > 83.6 and not (min(a[0], c[0]) > 84.8 and min(a[1], c[1]) > 38.9), lambda x, y: False)
    line('Net-(C210-Pad1)', B, [(85.575, 33.85), (85.225, 34.2), (83.9, 34.2), (83.225, 34.875), (83.225, 36.1), (83.675, 36.55), (83.675, 37.85), (84.825, 39.0)])
    rip('SRR_SCK', lambda l, a, c: max(a[0], c[0]) < 90.6 and max(a[1], c[1]) < 45.9 and not (l == I6 and min(a[0], c[0]) > 88.7), lambda x, y: x < 90.6 and y < 45.9 and not near((x, y), (88.775, 45.49)))
    # ================================================================ 5. slot address and I2C clock
    rip('SLOT_ID0', lambda l, a, c: l == I6 or (l == B and min(a[0], c[0]) > 81.9), lambda x, y: x > 82)
    rip('SLOT_ID1', lambda l, a, c: (l == I6 and max(a[0], c[0]) > 82.04) or (l == B and min(a[0], c[0]) > 80), lambda x, y: x > 86)
    rip('SLOT_ID2', lambda l, a, c: l in (I1, I4, F) or (l == I6 and max(a[0], c[0]) > 80.3) or (l == B and min(a[0], c[0]) > 80), lambda x, y: x > 80)
    rip('I2C_SCL', lambda l, a, c: l == I4 or (l == I6 and min(a[1], c[1]) > 42.9), lambda x, y: x > 90 or near((x, y), (86.35, 44.35)))
    rip('I2C_SDA', lambda l, a, c: (l == B and min(a[0], c[0]) > 100) or (l == I4 and max(a[1], c[1]) > 83.46), lambda x, y: x > 100)
    NOTCH = 93.775
    line('SLOT_ID0', I4, [(81.95, 40.2), (83.6, 41.85), (83.6, 42.34), (86.785, 45.525), (86.785, 46.6), (86.62, 46.765), (86.62, 82.02), (90.35, 85.75), (92.8, 85.75), (93.35, 86.3), (121.0, 86.3), (122.1, 85.2)])
    via('SLOT_ID0', 122.1, 85.2); line('SLOT_ID0', B, [(122.1, 85.2), (122.1, YB)])
    line('SLOT_ID1', B, [(82.025, 41.0), (82.75, 41.0), (85.65, 43.9), (85.65, 46.25)]); micro('SLOT_ID1', 85.65, 46.25, 'B')
    line('SLOT_ID1', I6, [(85.65, 46.25), (86.67, 47.27), (86.67, 70.0), (86.745, 70.075), (86.745, 82.145), (90.35, 85.75), (92.8, 85.75), (94.05, 87.0), (122.95, 87.0)]); micro('SLOT_ID1', 122.95, 87.0, 'B')
    line('SLOT_ID2', F, [(82.425, 41.4), (82.825, 41.8)]); via('SLOT_ID2', 82.825, 41.8)
    line('SLOT_ID2', I6, [(80.2, 39.0), (81.9, 39.0), (82.825, 39.925), (82.825, 41.8), (87.275, 46.25), (87.275, 47.5), (87.025, 47.75), (87.025, 67.2), (87.055, 67.23), (87.055, 82.025), (90.48, 85.45), (92.93, 85.45), (94.08, 86.6), (123.8, 86.6)]); micro('SLOT_ID2', 123.8, 86.6, 'B')
    via('I2C_SCL', 86.25, 44.42); line('I2C_SCL', I6, [(85.35, 43.0), (85.35, 43.52), (86.25, 44.42)])
    line('I2C_SCL', I4, [(86.25, 44.42), (87.085, 45.255), (87.085, 47.1), (87.025, 47.16), (87.025, 81.995), (90.48, 85.45), (92.93, 85.45), (93.43, 85.95), (120.5, 85.95), (121.25, 85.2)])
    via('I2C_SCL', 121.25, 85.2); line('I2C_SCL', B, [(121.25, 85.2), (121.25, YB)])
    line('I2C_SDA', I4, [(124.15, 83.45), (122.9, 84.7), (120.9, 84.7), (120.4, 85.2)]); via('I2C_SDA', 120.4, 85.2); line('I2C_SDA', B, [(120.4, 85.2), (120.4, YB)])
    G = 'GND'
    # ================================================================ 6. right half: small parts and supply links make room
    # ---- the two indicator LEDs go to the top edge of the card (back side)
    for n in ('Net-(D201-A)', 'Net-(D202-A)'): rip(n)
    rip(G, lambda l, a, c: l == B and min(a[0], c[0]) > 90.4 and max(a[0], c[0]) < 94.3 and min(a[1], c[1]) > 31.79 and max(a[1], c[1]) < 36, lambda x, y: False)
    Yl = 25.3
    place('R223', 94.0, Yl, 180); place('D202', 96.4, Yl, 180); place('R222', 99.4, Yl, 180); place('D201', 101.8, Yl, 180)
    for n, r1, d in (('Net-(D202-A)', 94.325, 95.613), ('Net-(D201-A)', 99.725, 101.013)): line(n, B, [(r1, Yl), (d, Yl)])
    for x in (97.188, 102.588): line(G, B, [(x, Yl), (x, 24.45)], .2); via(G, x, 24.45, .5)
    # ---- capacitors
    rip(G, lambda l, a, c: l == B and near(a, (91.15, 30.7)) or near(c, (91.15, 30.7)), lambda x, y: False)
    move('C203', 0, -.15); line(G, B, [(91.15, 30.55), (91.15, 30.25)], .2)
    move('C219', -.2, 0)
    rip('+3V3', lambda l, a, c: l == B and near((a[1], c[1]), (41.67, 41.67)) and max(a[0], c[0]) > 92.4, lambda x, y: False)
    line('+3V3', B, [(89.0, 41.67), (90.8, 41.67)], .2); line('+3V3', B, [(90.8, 41.35), (92.45, 41.35)], .2)
    # ---- ground ball N2
    rip(G, lambda l, a, c: l == F and 89.0 < min(a[0], c[0]) and max(a[0], c[0]) < 91.78 and 34.4 < min(a[1], c[1]) and max(a[1], c[1]) < 36.35, lambda x, y: False)
    rip(G, lambda l, a, c: l == F and near(a, (89.079, 36.346)) or near(c, (89.079, 36.346)), lambda x, y: False)
    line(G, F, [(92.025, 34.2), (91.625, 34.6), (91.625, 36.0), (91.425, 36.2), (89.225, 36.2), (88.825, 36.6)], .1, .15)
    # ---- 2.5 V hop
    rip('+2V5', lambda l, a, c: near(a, (89.475, 35.35)) or near(c, (89.475, 35.35)) or near(a, (90.475, 36.35)) or near(c, (90.475, 36.35)), lambda x, y: near((x, y), (89.475, 35.35)) or near((x, y), (90.475, 36.35)))
    micro('+2V5', 89.36, 35.35, 'B'); line('+2V5', I6, [(89.36, 35.35), (90.41, 36.4)], .16); micro('+2V5', 90.41, 36.4, 'B'); line('+2V5', B, [(90.41, 36.4), (90.075, 36.735)], .16)
    # ---- three DAC lines between the last ball row and the vias
    for n in ('DAC_A11_F', 'DAC_A12_F', 'DAC_A13_F'): rip(n, lambda l, a, c: l == I1, lambda x, y: False)
    line('DAC_A12_F', I1, [(88.025, 43.0), (88.325, 42.7), (90.0, 42.7), (90.3, 43.0), (93.43, 43.0), (93.85, 43.42), (94.12, 43.42), (94.59, 43.89)], .1, .15)
    line('DAC_A11_F', I1, [(89.625, 43.0), (89.825, 43.2), (93.325, 43.2), (94.015, 43.89)], .1, .15)
    line('DAC_A13_F', I1, [(90.425, 43.8), (90.825, 43.4), (93.02, 43.4), (93.44, 43.82), (93.44, 43.89)], .1, .15)
    # ---- register clock: the line on F.Cu is replaced, its right end stays
    rip('SRR_RCK', lambda l, a, c: l == F and near((a[1], c[1]), (45.1, 45.1)), lambda x, y: False); line('SRR_RCK', F, [(98.125, 45.1), (99.725, 45.1)])
    C.ZONE_FILLER(b).Fill(b.Zones()); b.Save(OUT); print('saved', OUT)
