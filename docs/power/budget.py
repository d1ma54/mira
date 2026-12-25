# Power budget, first estimate. Currents: typical / maximum from datasheets (rounded), per part.
# rail: (part, qty, I_typ_mA, I_max_mA, note)
AFE={                                                       # AFE 1.0.0, part counts from its netlist; currents from the datasheets, typ / max
 '+15V':[('OPA197',64,1.0,1.3,'Iq'),('channel output load',16,0.3,5.0,'line current: typ VMM, max 5 mA in all channels'),
         ('TMUX6111 + TMUX6112',32,0.05,0.1,''),('LM317M divider',1,5.2,5.2,'1.25 V / 240 ohm')],
 '-15V':[('OPA197',64,1.0,1.3,'Iq'),('channel output load',16,0.3,5.0,'sink'),('TMUX6111 + TMUX6112',32,0.05,0.1,''),('LM337 divider',1,5.2,5.2,'1.25 V / 240 ohm')],
 '+3.3VA':[('MS9714 (channel DAC)',16,12.0,15.0,'45 mW at 3 V, IOUTFS 2 mA, 100 MSPS; here 2.3 mA and 10 MSPS')],
 '+2.8V':[('TPH2502 (scope drivers, VCM)',18,13.0,15.0,'2 amplifiers x 6.5 / 7.5 mA')],
 '+5VA':[('AD7606B (precise ADC) AVCC',2,43.0,47.5,'800 kSPS')],
 '+3V3':[('AD7606B VDRIVE',2,1.1,1.5,''),('74AHC594',16,0.1,0.5,''),('Flash W25Q128',1,5.0,25.0,'25 mA while configuring'),('EEPROM',1,0.1,3.0,''),('Oscillator 25 MHz',1,5.0,8.0,''),('ECP5 VCCIO (3.3 V banks)',1,20.0,40.0,'estimate'),('LEDs',2,1.0,1.5,'')],
 '+2V5':[('ECP5 VCCAUX + LVDS banks',1,60.0,110.0,'estimate')],
 '+1V1':[('ECP5-25 core',1,150.0,350.0,'estimate, depends on the design; 350 mA = busy oscilloscope')],
 '+1V8':[('AD9637-80 (scope ADC)',2,279.0,319.0,'IAVDD 221 / 234 + IDRVDD 58 / 85 at 80 MSPS')],
}
# How each card rail is made from the slot rails: (source, kind, efficiency)
SRC={'+15V':('+18V','LDO LM317M'),'-15V':('-18V','LDO LM337'),'+3.3VA':('+5V','LDO AMS1117'),'+2.8V':('+3V3','LDO ME6211'),'+5VA':('+5V','filter'),
     '+3V3':('+3V3','direct'),'+2V5':('+3V3','LDO ME6211'),'+1V1':('+5V','buck TLV62569, η≈0.85'),'+1V8':('+5V','buck TLV62569, η≈0.85')}
V={'+15V':15,'-15V':15,'+3.3VA':3.3,'+2.8V':2.8,'+5VA':5,'+3V3':3.3,'+2V5':2.5,'+1V1':1.1,'+1V8':1.8,'+18V':18,'-18V':18,'+5V':5}
def card(scope=True):
    rails={};slot={'+18V':[0,0],'-18V':[0,0],'+5V':[0,0],'+3V3':[0,0]}
    for r,parts in AFE.items():
        if not scope and r in('+2.8V','+1V8'):continue
        t=sum(q*a for _,q,a,b,_ in parts);m=sum(q*b for _,q,a,b,_ in parts)
        rails[r]=(t,m);src,kind=SRC[r]
        for i,x in enumerate((t,m)):
            if 'buck' in kind: slot[src][i]+=x*V[r]/V[src]/0.85
            else: slot[src][i]+=x       # linear: same current from the source
    return rails,slot
rails,afe=card(True)
# Other boards, consumption from the intermediate rails (mA typ / max), estimates by class of parts.
OTHER={
 'AFE ×4':{s:(4*a,4*b) for s,(a,b) in afe.items()},
 'Forming':{'+18V':(30,120),'-18V':(30,120),'+5V':(60,200),'+3V3':(20,50)},      # driver, compliance, relays
 'Mainboard':{'+3V3':(60,120)},                                                      # clock fan-out, LVDS, slot ID, I2C
 'Crossbar':{'+3V3':(5,20)},                                                         # ID EEPROM only, passive lines
 'Indicator board':{'+5V':(30,60)},
 'Power card (STM32G0, telemetry)':{'AON3V3':(25,50)},
}
V.update({'AON3V3':3.3})
tot={};
for b,d in OTHER.items():
    for s,(a,m) in d.items(): t=tot.setdefault(s,[0,0]);t[0]+=a;t[1]+=m
print('rail totals (mA):',{s:(round(a),round(m)) for s,(a,m) in tot.items()})
# Power card converters from 24 V: efficiency per rail
EFF={'+18V':0.90,'-18V':0.85,'+5V':0.90,'+3V3':0.88,'AON3V3':0.80}
pin=[0,0]
for s,(a,m) in tot.items():
    for i,x in enumerate((a,m)):
        po=x*V[s]/1000;pin[i]+=po/EFF[s]
    print(f'  {s:7} {a/1000:5.2f}/{m/1000:5.2f} A  {a*V[s]/1e6*1000:5.1f}/{m*V[s]/1e6*1000:5.1f} W out')
fans=(4*1.4,4*2.4)  # 4 × 80 mm fans on 24 V
card24=tuple(pin)                                                                    # what the power card takes from 24 V
ZYNQ=(11.0,21.0)                                                                     # Zynq module 0.1.0: own converters straight from 24 V (docs/Zynq-модуль.md), estimate typ / design limit
pin=[pin[0]+ZYNQ[0],pin[1]+ZYNQ[1]]
print('power card from 24 V: %.1f / %.1f W, at 18 V %.2f A'%(*card24,card24[1]/18))
print('electronics from 24 V: %.1f / %.1f W; fans %.1f / %.1f W'%(pin[0],pin[1],*fans))
P=[pin[0]+fans[0],pin[1]+fans[1]];print('TOTAL %.1f / %.1f W; 24 V input %.2f / %.2f A; at 18 V %.2f A'%(P[0],P[1],P[0]/24,P[1]/24,P[1]/18))
