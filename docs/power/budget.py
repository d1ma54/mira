# Power budget, first estimate. Currents: typical / maximum from datasheets (rounded), per part.
# rail: (part, qty, I_typ_mA, I_max_mA, note)
AFE={
 '+15V':[('OPA197 (channel amp, F buffer, diff amp)',48,1.0,1.5,'Iq'),('OPA197 channel output load',16,0.3,5.0,'line current: typ VMM, max 5 mA all channels'),
         ('TP2582 (DAC scaling)',16,1.0,1.6,'Iq, check supply range'),('TMUX6112',16,0.05,0.1,''),('DG212B',16,0.03,0.1,'')],
 '-15V':[('OPA197',48,1.0,1.5,'Iq'),('OPA197 channel output load',16,0.3,5.0,'sink'),('TP2582',16,1.0,1.6,''),('TMUX6112',16,0.05,0.1,''),('DG212B',16,0.03,0.1,'')],
 '+3.3VA':[('MS9714 (fast DAC, 125 MSPS)',16,12.0,15.0,'≈ 0.7 W per card at 3.3 V')],
 '+2.8V':[('TPH2502 (scope drivers, VCM)',18,7.0,9.0,'2 amps × 3.5 mA')],
 '+5VA':[('AD7616 (precise ADC) analog',1,30.0,40.0,'')],
 '+3V3':[('AD7616 digital',1,5.0,8.0,''),('74HC595',6,0.1,0.5,''),('Flash W25Q128',1,5.0,25.0,'25 mA while configuring'),('EEPROM',1,0.1,3.0,''),('Oscillator 25 MHz',1,5.0,8.0,''),('ECP5 VCCIO (3.3 V banks)',1,20.0,40.0,'')],
 '+2V5':[('ECP5 VCCAUX + LVDS banks',1,60.0,110.0,'')],
 '+1V1':[('ECP5-25 core',1,150.0,350.0,'depends on design; 350 mA = busy oscilloscope')],
 '+1V8':[('AD9637 ×2 (scope ADC, 80 MSPS)',2,180.0,220.0,'≈ 300–380 mW each')],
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
 'Zynq module':{'+5V':(700,1100)},                                                   # Zynq-7020 + DDR3 + USB 3 bridge via bucks: ≈ 3.5 / 5.5 W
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
print('electronics from 24 V: %.1f / %.1f W; fans %.1f / %.1f W'%(pin[0],pin[1],*fans))
P=[pin[0]+fans[0],pin[1]+fans[1]];print('TOTAL %.1f / %.1f W; 24 V input %.2f / %.2f A; at 18 V %.2f A'%(P[0],P[1],P[0]/24,P[1]/24,P[1]/18))
