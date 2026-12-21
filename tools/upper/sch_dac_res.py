#!/usr/bin/env python3
"""sch_dac_res.py fpga.kicad_sch : series resistor arrays (4 x 0201) on the DAC data buses and DAC clocks.
FPGA-side labels DAC_x -> DAC_x_F, new section 10 with RN201..RN212 between DAC_x_F and DAC_x."""
import re,sys,uuid
sys.path.insert(0,'/home/dima54/Projects/mira-sandbox/work/restart')
from schitems import *
fn=sys.argv[1]; t=open(fn).read()
assert 'RN201' not in t
NS=uuid.UUID('6ba7b811-9dad-11d1-80b4-00c04fd430c8'); cnt=[0]
def uid():
    cnt[0]+=1; return str(uuid.uuid5(NS,'mira-afe-dacres-%d'%cnt[0]))
f=lambda v:('%.4f'%v).rstrip('0').rstrip('.')
PATH=re.search(r'\(path "([^"]+)" \(reference "U201"\)',t).group(1)
t,n=re.subn(r'\(label "(DAC_(?:A|B|CLK)\d+)"',r'(label "\1_F"',t); assert n==44,n
# element order follows the board: arrays on the front side have element 1 in the east, on the back side in the west
GROUPS=[('DAC bus B (front), west lanes',[None,'DAC_B11','DAC_B12','DAC_B13']),('',['DAC_B7','DAC_B8','DAC_B9','DAC_B10']),
 ('DAC bus B (front), lanes under the FPGA',[None,'DAC_B4','DAC_B5','DAC_B6']),('',['DAC_B3','DAC_B2','DAC_B1','DAC_B0']),
 ('DAC bus A (back), lanes under the FPGA',['DAC_A3','DAC_A2','DAC_A1','DAC_A0']),('',[None,'DAC_A6','DAC_A5','DAC_A4']),
 ('DAC bus A (back), east lanes',['DAC_A13','DAC_A12','DAC_A11','DAC_A10']),('',['DAC_A9','DAC_A8','DAC_A7',None]),
 ('DAC clocks, left',['DAC_CLK8','DAC_CLK9','DAC_CLK10','DAC_CLK11']),('',['DAC_CLK0','DAC_CLK1','DAC_CLK2','DAC_CLK3']),
 ('DAC clocks, right',['DAC_CLK12','DAC_CLK13','DAC_CLK14','DAC_CLK15']),('',['DAC_CLK4','DAC_CLK5','DAC_CLK6','DAC_CLK7'])]
# FPGA balls of the south rows follow the array positions (ball -> line)
BALL={'A15':'A3','A14':'A2','A13':'A1','A12':'A0','B12':'A6','A11':'A5','B11':'A4',
 'A6':'B6','B6':'B5','A5':'B4','B4':'B0','A3':'B1','B3':'B2','A2':'B3',
 'B9':'B13','B14':'B12','B13':'B11','B10':'B10','A9':'B9','A10':'B8','B16':'B7',
 'B8':'A7','B7':'A8','B5':'A9','A8':'A10','A7':'A11','A4':'A12','B2':'A13','E8':'CLK10'}
OLD=dict(l.split(':') for l in open(sys.argv[2]).read().split())   # ball:old line, from the netlist before the change
ren={'DAC_%s_F'%OLD[b]:'DAC_%s_F'%n for b,n in BALL.items()}
assert sorted(ren)==sorted(ren.values()),set(ren)^set(ren.values())
t,n=re.subn(r'\(label "(DAC_(?:A|B|CLK)\d+_F)"',lambda m:'(label "%s"'%ren.get(m.group(1),m.group(1)),t); assert n==44
out=[]
HIDE='(effects (font (size 1.27 1.27)) (hide yes))'
def wire(x1,y1,x2,y2): out.append(f'(wire (pts (xy {f(x1)} {f(y1)}) (xy {f(x2)} {f(y2)})) (stroke (width 0) (type default)) (uuid "{uid()}"))')
def label(n,x,y,ang): out.append(f'(label "{n}" (at {f(x)} {f(y)} {ang}) (effects (font (size 1.27 1.27)) (justify {"left" if ang==90 else "right"} bottom)) (uuid "{uid()}"))')
def nc(x,y): out.append(f'(no_connect (at {f(x)} {f(y)}) (uuid "{uid()}"))')
def text(s,x,y,size=1.0,bold=False):
    out.append(f'(text "{s}" (exclude_from_sim no) (at {f(x)} {f(y)} 0) (effects (font (size {size} {size}){" (bold yes)" if bold else ""}) (justify left bottom)) (uuid "{uid()}"))')
X0,Y,PITCH=535.94,223.52,20.32
out.append(f'(rectangle (start 523.24 177.8) (end 779.78 269.24) (stroke (width 0.1524) (type dash) (color 120 120 120 1)) (fill (type none)) (uuid "{uid()}"))')
text('10 Series resistors of the DAC data buses and DAC clocks',524.51,181.61,1.524,True)
text('One 4 x 0201 array (1.4 x 0.6 mm) per four lines, next to the FPGA balls. Lower side (_F): FPGA pin, upper side: line to the channels.',524.51,185.42)
text('36 ohm: FPGA output of about 50 ohm plus the resistor is close to the 89 ohm line; the bus is fed in the middle, two arms of 56 mm.',524.51,187.96)
for i,(title,nets) in enumerate(GROUPS):
    ref='RN%d'%(201+i); x=X0+i*PITCH
    if title: text(title,x-7.62,198.12)
    pins=''.join(f'(pin "{k}" (uuid "{uid()}")) ' for k in range(1,9))
    out.append(f'(symbol (lib_id "Device:R_Pack04") (at {f(x)} {f(Y)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{uid()}") '
      f'(property "Reference" "{ref}" (at {f(x+5.08)} {f(Y-1.27)} 0) (effects (font (size 1.27 1.27)) (justify left))) '
      f'(property "Value" "36R x4" (at {f(x+5.08)} {f(Y+1.27)} 0) (effects (font (size 1.27 1.27)) (justify left))) '
      f'(property "Footprint" "MIRA:R_Array_Convex_4x0201" (at {f(x)} {f(Y)} 0) {HIDE}) (property "Datasheet" "" (at {f(x)} {f(Y)} 0) {HIDE}) '
      f'(property "LCSC" "C854665" (at {f(x)} {f(Y)} 0) {HIDE}) (property "MPN" "YC104-JR-0736RL" (at {f(x)} {f(Y)} 0) {HIDE}) {pins}'
      f'(instances (project "MIRA_AFE" (path "{PATH}" (reference "{ref}") (unit 1)))))')
    for k,net in enumerate(nets):
        px=x-5.08+2.54*k
        if net is None: nc(px,Y+5.08); nc(px,Y-5.08); continue
        wire(px,Y+5.08,px,Y+7.62); label(net+'_F',px,Y+7.62,270)
        wire(px,Y-5.08,px,Y-7.62); label(net,px,Y-7.62,90)
i=t.rindex('(embedded_fonts')
t=t[:i]+'\n\t'.join(out)+'\n\t'+t[i:]
open(fn,'w').write(t); print('added',len(out),'items')
