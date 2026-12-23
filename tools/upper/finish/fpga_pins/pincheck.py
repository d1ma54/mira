#!/usr/bin/env python3
"""pincheck.py NETLIST.xml OUTDIR : test design for nextpnr-ecp5 made from the schematic pinout of U201 (LFE5U-25F-7BG256I).
Every used IO ball gets the primitive its function needs: scope ADC pairs = LVDS input + DDRX2 on an edge clock from DCO, FCO the
same, slot pairs = DDRX2 in/out, ADC clocks and DAC lines = ODDR. A pair whose P half stands on the complement ball is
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
body.append('''wire clk; wire pll_fb, lock; reg [23:0] cnt = 0; always @(posedge clk) cnt <= cnt + 1; wire clkh;
(* FREQUENCY_PIN_CLKOP="80" *) EHXPLLL #(.CLKI_DIV(5),.CLKFB_DIV(16),.CLKOP_DIV(7),.CLKOP_ENABLE("ENABLED"),.FEEDBK_PATH("CLKOP")) pll
 (.CLKI(clk25),.CLKFB(clk),.CLKOP(clk),.LOCK(lock),.RST(1'b0),.STDBY(1'b0),.PHASESEL0(1'b0),.PHASESEL1(1'b0),.PHASEDIR(1'b0),.PHASESTEP(1'b0),.PHASELOADREG(1'b0),.PLLWAKESYNC(1'b0),.ENCLKOP(1'b0));''')
def rx(tag, clkname, sw_clk, lanes):
    body.append('wire %s_e, %s_s;\nECLKSYNCB %s_es (.ECLKI(%s), .STOP(1\'b0), .ECLKO(%s_e));\nCLKDIVF #(.DIV("2.0")) %s_div (.CLKI(%s_e), .RST(1\'b0), .ALIGNWD(1\'b0), .CDIVX(%s_s));' % ((tag,) * 3 + (clkname,) + (tag,) * 4))
    for l, sw in lanes:
        body.append('wire [3:0] %s_q; reg [3:0] %s_r; wire %s_d;\nDELAYG #(.DEL_MODE("SCLK_CENTERED")) %s_dl (.A(%s), .Z(%s_d));\nIDDRX2F %s_g (.D(%s_d), .RST(1\'b0), .ECLK(%s_e), .SCLK(%s_s), .Q0(%s_q[0]), .Q1(%s_q[1]), .Q2(%s_q[2]), .Q3(%s_q[3]));\nalways @(posedge %s_s) %s_r <= %s%s_q;' % (l, l, l, l, l, l, l, l, tag, tag, l, l, l, l, tag, l, '~' if sw else '', l))
        taps.append('^%s_r' % l)
for s in ('SA', 'SB'):
    c = din(s + '_DCO', s + '_DCO_P', s + '_DCO_N', BIT)
    lanes = [('%s_D%d' % (s, i), din('%s_D%d' % (s, i), '%s_DP%d' % (s, i), '%s_DN%d' % (s, i))) for i in range(8)] + [(s + '_FCO', din(s + '_FCO', s + '_FCO_P', s + '_FCO_N'))]
    rx(s, s + '_DCO', c, lanes)
    dout(s + '_CLK', s + '_CLK_P', s + '_CLK_N'); body.append('ODDRX1F %s_co (.D0(1\'b1), .D1(1\'b0), .SCLK(clk), .RST(1\'b0), .Q(%s_CLK));' % (s, s))
LINK = float(os.environ.get('LINK_MHZ', '125'))
din('LINK_CLK', 'LINK_CLK_P', 'LINK_CLK_N', LINK)
body.append('''wire lclk, lk2; EHXPLLL #(.CLKI_DIV(1),.CLKFB_DIV(1),.CLKOP_DIV(5),.CLKOP_ENABLE("ENABLED"),.FEEDBK_PATH("CLKOP")) lpll
 (.CLKI(LINK_CLK),.CLKFB(lclk),.CLKOP(lclk),.LOCK(lk2),.RST(1'b0),.STDBY(1'b0),.PHASESEL0(1'b0),.PHASESEL1(1'b0),.PHASEDIR(1'b0),.PHASESTEP(1'b0),.PHASELOADREG(1'b0),.PLLWAKESYNC(1'b0),.ENCLKOP(1'b0));''')
for r in ('RX0', 'RX1', 'TRIG'):
    din(r, r + '_P', r + '_N'); body.append('wire %s_a, %s_b; IDDRX1F %s_i (.D(%s), .SCLK(lclk), .RST(1\'b0), .Q0(%s_a), .Q1(%s_b));' % ((r,) * 6)); taps += [r + '_a', r + '_b']
for t in ('TX0', 'TX1'):
    dout(t, t + '_P', t + '_N'); body.append('ODDRX1F %s_o (.D0(cnt[3]), .D1(cnt[4]), .SCLK(lclk), .RST(1\'b0), .Q(%s));' % (t, t))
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
        ports.append('output ' + name); body.append('ODDRX1F %s_o (.D0(cnt[1]), .D1(cnt[2]), .SCLK(clk), .RST(1\'b0), .Q(%s));' % (name, name) if 'CLK' in n else 'reg %s_r; always @(posedge clk) %s_r <= cnt[1]; assign %s = %s_r;' % ((name,) * 4))
    else:
        ports.append('output ' + name); body.append('assign %s = %s;' % (name, 'tap' if n == 'SRL_SER' else 'cnt[6]'))
    pin(name, b, 'LVCMOS33', 'PULLMODE=NONE'); lpf.append('# ' + n); sing += 1
body.insert(0, 'reg tap; always @(posedge clk) tap <= ' + ' ^ '.join(taps) + ';')
open(out + '/top.v', 'w').write('module top(' + ',\n '.join(ports) + ');\n' + '\n'.join(sorted(body, key=lambda s: not s.startswith('wire'))) + '\nendmodule\n')
open(out + '/top.lpf', 'w').write('\n'.join(lpf) + '\n')
print('single-ended', sing, 'pairs', len(lv) // 2, 'P/N swapped pairs (invert in firmware):', swapped)
