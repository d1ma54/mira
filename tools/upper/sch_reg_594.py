#!/usr/bin/env python3
"""sch_reg_594.py fpga.kicad_sch MIRA.kicad_sym : channel registers 74HC595BQ -> 74AHC594BQ.
Pin 13 becomes the storage register reset (~STR): the nets SRx_OE_N are renamed SRx_CLR_N and pulled DOWN with 1 k,
so every register output is driven low until the FPGA releases the reset."""
import re, sys
fn, lib = sys.argv[1], sys.argv[2]
def conv(sym):
    sym = sym.replace('74HC595', '74AHC594').replace('74HC_HCT595.pdf', '74AHC_AHCT594.pdf')
    return sym.replace('(name "~{MR}"', '(name "~{SHR}"').replace('(name "~{OE}"', '(name "~{STR}"')
def block(t, start):
    d = 0
    for i in range(start, len(t)):
        if t[i] == '(': d += 1
        elif t[i] == ')':
            d -= 1
            if d == 0: return i + 1
# library: add the new symbol after the old one
s = open(lib).read()
if '(symbol "74AHC594"' not in s:
    i = s.find('(symbol "74HC595"'); j = block(s, i)
    s = s[:j] + '\n\t' + conv(s[i:j]) + s[j:]; open(lib, 'w').write(s)
t = open(fn).read()
i = t.find('(symbol "MIRA:74HC595"'); j = block(t, i); t = t[:i] + conv(t[i:j]) + t[j:]
n = t.count('(lib_id "MIRA:74HC595")'); t = t.replace('(lib_id "MIRA:74HC595")', '(lib_id "MIRA:74AHC594")')
t = t.replace('"74HC595BQ,115"', '"74AHC594BQ,115"').replace('"Value" "74HC595BQ"', '"Value" "74AHC594BQ"')
assert '74HC595' not in t, t[t.find('74HC595') - 80:t.find('74HC595') + 80]
t = t.replace('SRL_OE_N', 'SRL_CLR_N').replace('SRR_OE_N', 'SRR_CLR_N')
for ref in ('R231', 'R237'):
    m = re.search(r'\(symbol \(lib_id "Device:R"\) \(at ([-\d.]+) ([-\d.]+) 0\)(?:(?!\(symbol \(lib_id).)*?"Reference" "%s"' % ref, t, re.S)
    x, y = m.group(1), float(m.group(2)); a = m.start(); b = block(t, a); r = t[a:b]
    r2 = re.sub(r'\(property "Value" "10k"', '(property "Value" "1k"', r); assert r2 != r; t = t[:a] + r2 + t[b:]
    p = t.find('(symbol (lib_id "power:+3V3") (at %s %g 180)' % (x, y + 3.81)); assert p >= 0, ref
    q = block(t, p); g = t[p:q]
    g = g.replace('(lib_id "power:+3V3") (at %s %g 180)' % (x, y + 3.81), '(lib_id "power:GND") (at %s %g 0)' % (x, y + 3.81))
    g = re.sub(r'\(property "Value" "\+3V3" \(at [-\d.]+ [-\d.]+ \d+\)', '(property "Value" "GND" (at %s %g 0)' % (x, y + 3.81 + 5.08), g)
    t = t[:p] + g + t[q:]
old = 'placed above the range exits of its cell. ~OE pulled high: outputs Hi-Z and the 10 kΩ pull-downs (R240…R287, 0201) hold the range lines low until the FPGA has loaded.'
assert old in t
t = t.replace(old, 'placed above the range exits of its cell. 74AHC594: no output enable; ~STR (SRx_CLR_N) is pulled low by 1 kΩ, so all outputs (ranges, BLEED, CONN) are driven low until the FPGA releases the reset.')
open(fn, 'w').write(t); print('registers', n)
