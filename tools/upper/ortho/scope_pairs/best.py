# best.py OUT A B ... : the result with the fewest open pieces, then cost + 1.5 * apart
import re,sys,shutil
R=[]
for x in sys.argv[2:]:
    t=open(x+'.log').read(); a=re.findall(r'apart (\d+) mm',t)[-1]; R.append((len(re.findall('still bad',t))*150+int(re.search(r'cost \d+ -> (\d+)',t)[1])+3*int(a),len(re.findall('still bad',t)),a,x))
m=min(R); shutil.copy(m[3],sys.argv[1]); shutil.copy(m[3]+'.log',sys.argv[1]+'.log'); print('open',m[1],'apart',m[2],m[3])
