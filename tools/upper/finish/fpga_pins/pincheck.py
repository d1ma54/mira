#!/usr/bin/env python3
"""pincheck.py NETLIST.xml OUTDIR : test design for nextpnr-ecp5 made from the schematic pinout of U201 (LFE5U-25F-7BG256I).
Every used IO ball gets the primitive its function needs: scope ADC pairs = LVDS input + DDRX2 on an edge clock from DCO, FCO the
same, slot pairs = DDRX2 in/out at 5.6 x LINK_MHZ, ADC clocks and DAC lines = ODDR. A pair whose P half stands on the complement ball is
entered on the true ball and inverted in logic (reported). DCO_MHZ = ADC bit clock (240 = 40 MSPS x 12 bit, DDR)."""
import sys, os, re, xml.etree.ElementTree as ET
xml, out = sys.argv[1:3]; BIT = float(os.environ.get('DCO_MHZ', '240')); os.makedirs(out, exist_ok=True)
net = {}; fn = {}
for n in ET.parse(xml).getroot().iter('net'):
    for x in n.findall('node'):
        if x.get('ref') == 'U201' and not n.get('name').startswith('unconnected'):
            net[x.get('pin')] = n.get('name').split('/')[-1]; fn[x.get('pin')] = x.get('pinfunction')
ball = {v: k for k, v in net.items()}
site = lambda b: re.match(r'(P[LRTB]\d+)([ABCD])', fn[b])
lpf = []; ports = []; body = []; swapped = []; taps = []
def pin(name, b, typ, extra='', freq=None):
    lpf.append('LOCATE COMP "%s" SITE "%s";\nIOBUF PORT "%s" IO_TYPE=%s %s;' % (name, b, name, typ, extra))
    if freq: lpf.append('FREQUENCY PORT "%s" %g MHZ;' % (name, freq))
def pair(p, n):
    """true ball and whether P/N are swapped; checks that the two balls form one differential pair"""
    a, c = site(ball[p]), site(ball[n]); s = {a.group(2), c.group(2)}
    assert a.group(1) == c.group(1) and s in ({'A', 'B'}, {'C', 'D'}), ('not a pair', p, n)
    sw = a.group(2) in 'BD'
    if sw: swapped.append(p)
    return ball[n] if sw else ball[p], sw, s == {'A', 'B'}
def din(name, p, n, freq=None):
    b, sw, _ = pair(p, n); ports.append('input ' + name); pin(name, b, 'LVDS', 'DIFFRESISTOR=100', freq); return sw
def dout(name, p, n):
    b, sw, ab = pair(p, n); assert ab, ('true LVDS output only on A/B', p); ports.append('output ' + name); pin(name, b, 'LVDS', 'DRIVE=NA' if 0 else ''); return sw
osc = [b for b in net if b == 'K1'][0]; ports.append('input clk25'); pin('clk25', osc, 'LVCMOS33', '', 25)
PLAN = os.environ.get('PLAN', '')                                  # PLAN=full: the whole clock plan (350 MHz for the slot through an ECLK bridge, 80 MHz for the DAC bus, 40 MHz for the scope)
body.append('wire clk; reg [23:0] cnt = 0; always @(posedge clk) cnt <= cnt + 1; assign clk = clk25;')      # both PLLs serve the slot, slow logic runs from the oscillator
def rx(tag, clkname, sw_clk, lanes):
    body.append('wire %s_e, %s_s;\nECLKSYNCB %s_es (.ECLKI(%s), .STOP(1\'b0), .ECLKO(%s_e));\nCLKDIVF #(.DIV("2.0")) %s_div (.CLKI(%s_e), .RST(1\'b0), .ALIGNWD(1\'b0), .CDIVX(%s_s));' % ((tag,) * 3 + (clkname,) + (tag,) * 4))
    for l, sw in lanes:
        body.append('wire [3:0] %s_q; reg [3:0] %s_r; wire %s_d;\nDELAYG #(.DEL_MODE("SCLK_CENTERED")) %s_dl (.A(%s), .Z(%s_d));\nIDDRX2F %s_g (.D(%s_d), .RST(1\'b0), .ECLK(%s_e), .SCLK(%s_s), .Q0(%s_q[0]), .Q1(%s_q[1]), .Q2(%s_q[2]), .Q3(%s_q[3]));\nalways @(posedge %s_s) %s_r <= %s%s_q;' % (l, l, l, l, l, l, l, l, tag, tag, l, l, l, l, tag, l, '~' if sw else '', l))
        taps.append('^%s_r' % l)
for s in ('SA', 'SB'):
    c = din(s + '_DCO', s + '_DCO_P', s + '_DCO_N', BIT)
    lanes = [('%s_D%d' % (s, i), din('%s_D%d' % (s, i), '%s_DP%d' % (s, i), '%s_DN%d' % (s, i))) for i in range(8)] + [(s + '_FCO', din(s + '_FCO', s + '_FCO_P', s + '_FCO_N'))]
    rx(s, s + '_DCO', c, lanes)
    dout(s + '_CLK', s + '_CLK_P', s + '_CLK_N'); body.append('ODDRX1F %s_co (.D0(1\'b1), .D1(1\'b0), .SCLK(%s), .RST(1\'b0), .Q(%s_CLK));' % (s, 'c40' if PLAN else 'clk', s))
LINK = float(os.environ.get('LINK_MHZ', '125'))                 # link clock; slot pairs run at 5.6 x LINK_MHZ (700 Mbit/s): PLL to ECLK 350 MHz, DDRX2
din('LINK_CLK', 'LINK_CLK_P', 'LINK_CLK_N', LINK)
PORTS0 = ".RST(1'b0),.STDBY(1'b0),.PHASESEL0(1'b0),.PHASESEL1(1'b0),.PHASEDIR(1'b0),.PHASESTEP(1'b0),.PHASELOADREG(1'b0),.PLLWAKESYNC(1'b0),.ENCLKOP(1'b0)"
if PLAN:                                                           # one PLL for both sides of the chip (bridge), the second PLL for the DAC and the scope
    body.append("wire hp, hL, lk1, lk2, c100, c80, c40; wire hR = hL; EHXPLLL #(.CLKI_DIV(5),.CLKFB_DIV(14),.CLKOP_DIV(2),.CLKOP_ENABLE(\"ENABLED\"),.FEEDBK_PATH(\"CLKOP\")) pll1 (.CLKI(LINK_CLK),.CLKFB(hp),.CLKOP(hp),.LOCK(lk1)," + PORTS0 + ");")
    body.append("ECLKBRIDGECS br (.CLK0(hp), .SEL(1'b0), .ECSOUT(hL));")
    body.append("EHXPLLL #(.CLKI_DIV(5),.CLKFB_DIV(4),.CLKOP_DIV(8),.CLKOS_DIV(10),.CLKOS2_DIV(20),.CLKOP_ENABLE(\"ENABLED\"),.CLKOS_ENABLE(\"ENABLED\"),.CLKOS2_ENABLE(\"ENABLED\"),.FEEDBK_PATH(\"CLKOP\")) pll2 (.CLKI(LINK_CLK),.CLKFB(c100),.CLKOP(c100),.CLKOS(c80),.CLKOS2(c40),.LOCK(lk2)," + PORTS0 + ");")
    lpf.append('FREQUENCY NET "c80" 80 MHZ;\nFREQUENCY NET "c40" 40 MHZ;')
else:
    for sd in 'LR':
        body.append(("wire h%s, lk%s; EHXPLLL #(.CLKI_DIV(5),.CLKFB_DIV(14),.CLKOP_DIV(2),.CLKOP_ENABLE(\"ENABLED\"),.FEEDBK_PATH(\"CLKOP\")) pll%s (.CLKI(LINK_CLK),.CLKFB(h%s),.CLKOP(h%s),.LOCK(lk%s)," + PORTS0 + ");") % ((sd,) * 6))
bank = lambda b: {('L', 0): 7, ('L', 1): 6, ('R', 0): 2, ('R', 1): 3}[(fn[b][1], int(re.match(r'P[LR](\d+)', fn[b]).group(1)) > 23)]
TX = sorted({n[:-2] for n in ball if re.match(r'TX\d_P$', n)}); RX = sorted({n[:-2] for n in ball if re.match(r'(RX\d|TRIG)_P$', n)})
sides = {}
for x in TX + RX: sides.setdefault(bank(ball[x + '_P']), []).append(x)
div = {}
for bk in sorted(sides):                                          # one edge clock per bank, one divider per side (TN-02035, 5.12)
    sd = 'L' if bk in (6, 7) else 'R'
    if PLAN:
        if not div: body.append("wire ebr; ECLKSYNCB esb (.ECLKI(hL), .STOP(1'b0), .ECLKO(ebr));")
        body.append('wire e%d = ebr;' % bk)
    else: body.append("wire e%d; ECLKSYNCB es%d (.ECLKI(h%s), .STOP(1'b0), .ECLKO(e%d));" % (bk, bk, sd, bk))
    if PLAN and div: div[sd] = list(div.values())[0]
    if sd not in div:
        div[sd] = 's' + sd; body.append('wire s%s; CLKDIVF #(.DIV("2.0")) dv%s (.CLKI(e%d), .RST(1\'b0), .ALIGNWD(1\'b0), .CDIVX(s%s));' % (sd, sd, bk, sd))
for bk, xs in sides.items():
    s_ = div['L' if bk in (6, 7) else 'R']
    for x in xs:
        if x in TX:
            dout(x, x + '_P', x + '_N')
            body.append("reg [3:0] %s_r; always @(posedge %s) %s_r <= {cnt[3], cnt[4], cnt[5], cnt[7]}; ODDRX2F %s_o (.D0(%s_r[0]), .D1(%s_r[1]), .D2(%s_r[2]), .D3(%s_r[3]), .ECLK(e%d), .SCLK(%s), .RST(1'b0), .Q(%s));" % (x, s_, x, x, x, x, x, x, bk, s_, x))
        else:
            din(x, x + '_P', x + '_N')
            body.append("wire %s_d; wire [3:0] %s_q; reg [3:0] %s_r; DELAYG #(.DEL_MODE(\"USER_DEFINED\"), .DEL_VALUE(20)) %s_dl (.A(%s), .Z(%s_d)); IDDRX2F %s_g (.D(%s_d), .RST(1'b0), .ECLK(e%d), .SCLK(%s), .Q0(%s_q[0]), .Q1(%s_q[1]), .Q2(%s_q[2]), .Q3(%s_q[3])); always @(posedge %s) %s_r <= %s_q;" % (x, x, x, x, x, x, x, x, bk, s_, x, x, x, x, s_, x, x))
            taps.append('^%s_r' % x)
print('slot pairs out', TX, 'in', RX, 'by bank', sides, 'link', 5.6 * LINK, 'Mbit/s')
INP = r'SDO[AB]$|BUSY$|SLOT_ID|^SA_SDIO|^SB_SDIO'; done = set()
used = {b for b in net if re.match(r'P[LRTB]\d+[ABCD]', fn[b])}
lv = {b for b in used if re.search(r'(_[PN]|_D[PN]\d)$', net[b])}
sing = 0
for b in sorted(used - lv - {osc}):
    n = net[b]; name = 'io_' + b
    if re.search(r'PB11A|PB11B|PB9A|PB9B|PB15A|PB4A|PB4B', fn[b]):  # flash data and mode pins: after configuration ordinary bank 8 IO
        ports.append('inout ' + name); body.append("wire %s_i; BB %s_b (.B(%s), .I(cnt[5]), .T(cnt[23]), .O(%s_i));" % ((name,) * 4)); taps.append(name + '_i')
    elif re.search(INP, n) or n.startswith('I2C'):
        if b in ('K14', 'J3') and n.endswith('SDIO'):               # read-back balls of the 1.8 V SDIO
            ports.append('input ' + name); taps.append(name); pin(name, b, 'LVCMOS12', 'PULLMODE=NONE'); lpf.append('# ' + n); sing += 1; continue
        if n.startswith('I2C') or n.endswith('SDIO'):
            ports.append('inout ' + name); body.append("wire %s_i; BB %s_b (.B(%s), .I(1'b0), .T(cnt[20]), .O(%s_i));" % ((name,) * 4)); taps.append(name + '_i')
        else: ports.append('input ' + name); taps.append(name)
    elif n.startswith('DAC_'):
        ports.append('output ' + name); body.append('ODDRX1F %s_o (.D0(dc[1]), .D1(dc[2]), .SCLK(%s), .RST(1\'b0), .Q(%s));' % (name, 'c80' if PLAN else 'clk', name) if 'CLK' in n else 'reg %s_r; always @(posedge %s) %s_r <= dc[1]; assign %s = %s_r;' % (name, 'c80' if PLAN else 'clk', name, name, name))
    else:
        ports.append('output ' + name); body.append('assign %s = %s;' % (name, 'tap' if n == 'SRL_SER' else 'cnt[6]'))
    pin(name, b, 'LVCMOS33', 'PULLMODE=NONE'); lpf.append('# ' + n); sing += 1
body.append('reg [7:0] dc = 0; always @(posedge %s) dc <= dc + 1;' % ('c80' if PLAN else 'clk'))
body.insert(0, 'reg tap; always @(posedge clk) tap <= ' + ' ^ '.join(taps) + ';')
open(out + '/top.v', 'w').write('module top(' + ',\n '.join(ports) + ');\n' + '\n'.join(sorted(body, key=lambda s: not s.startswith('wire'))) + '\nendmodule\n')
open(out + '/top.lpf', 'w').write('\n'.join(lpf) + '\n')
print('single-ended', sing, 'pairs', len(lv) // 2, 'P/N swapped pairs (invert in firmware):', swapped)
