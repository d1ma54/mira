"""The scripts of the page are those of the AFE atlas (../afe/*.js). What they say about the AFE itself is replaced here, word by word; every old piece
must be there exactly as often as written, so a change of the AFE scripts that touches one of them stops the build. The AFE files stay as they are."""
import json
from pathlib import Path

import data

AFE = Path(__file__).resolve().parents[1] / "afe"
FILES = ("viewer.js", "pages.js", "path.js", "way.js", "supply.js", "leaf.js", "app.js", "kicad.js")

TERMS = r"""[[/U305|U40[4-6]|Q301/,'U404A, U404B','буква на листе KiCad — часть одной и той же микросхемы. На плате это один корпус U404.'],[/линейн/i,'Линейный стабилизатор','снижает напряжение, превращая лишнее в тепло.'],[/звон/i,'Звон','напряжение несколько раз качнулось после толчка, прежде чем успокоиться.'],[/исток/i,'Исток','второй вывод транзистора. Ключ открывается, когда затвор отличается от него на несколько вольт.'],[/дежурн/i,'Дежурные 3,3 В','маленькое питание, которое есть всегда, пока есть 24 В. От него живут контроллер и логика. На схеме +3V3_AON.'],[/ARM_OK/,'ARM_OK','общий провод разрешения. Единица — на кроссбар можно подавать напряжение, ноль — нельзя.'],[/\bPG_/,'PG_…','провод «питание в норме»: PG_5V — для +5 В, PG_IN — для входа. Единица — в норме.'],[/единиц/i,'Единица и ноль','два состояния провода: 3,3 В и 0 В.'],[/Шоттки/,'Диод Шоттки','диод, на котором теряется меньше напряжения, чем на обычном.'],[/выброс/i,'Выброс','короткий скачок напряжения в момент переключения ключа.'],[/гасител/i,'Гаситель','резистор и конденсатор, которые съедают выбросы на ключе.'],[/триггер/i,'Триггер','микросхема, которая помнит один ответ: да или нет.'],[/дребезг/i,'Дребезг','контакты кнопки при нажатии несколько раз отскакивают.'],[/контур/i,'Контур STOP','отдельная пара проводов через свой контакт кнопки. Их два.'],[/запас по фазе/i,'Запас по фазе','насколько преобразователь далёк от раскачки. Больше 45° — спокойно.'],[/усилител\S* ошибки/i,'Усилитель ошибки','часть микросхемы, которая сравнивает выход с нужным и говорит, насколько подправить.'],[/АЦП/,'АЦП','часть контроллера, которая превращает напряжение в число.'],[/(?:^|[^а-яё])баз[ауы](?![а-яё])/i,'База','управляющий вывод транзистора другого типа: его открывает маленький ток.'],[/насыща/i,'Насыщение','выше этого тока дроссель перестаёт сдерживать ток.'],[/мкГн/,'мкГн','насколько сильно дроссель сглаживает ток.'],[/адрес/i,'Адрес','номер микросхемы на общих проводах: отвечает только та, чей номер назвали.'],[/\b0\.[123]\.\d/,'0.2.0, 0.3.0','версии этой карты: так отмечено, что исправили и когда.'],[/запас заряда|конденсатор/i,'Конденсатор','держит запас заряда рядом с микросхемой и отдаёт его мгновенно, пока издалека не подошёл новый ток. Так же он гасит быстрые скачки напряжения.'],[/(?:^|[^а-яё])диод/i,'Диод','пропускает ток только в одну сторону.'],[/светодиод/i,'Светодиод','маленький огонёк. Горит, когда через него идёт ток.'],[/(?:^|[^а-яё])вывод/i,'Вывод','металлическая ножка микросхемы, к ней подходит дорожка. Выводы пронумерованы.'],[/(?:^|[^а-яё])земл/i,'Земля','общий провод, ноль: от него считают все напряжения, по нему ток возвращается.'],[/[мнп]к?Ф(?![а-я])/,'мкФ, нФ, пФ','сколько заряда держит конденсатор. 1 мкФ = 1000 нФ = 1 000 000 пФ.'],[/преобразовател/i,'Преобразователь','делает из одного напряжения другое, быстро включая и выключая его. Почти не теряет энергию, зато создаёт толчки.'],[/толчк/i,'Толчки','ток идёт не ровно, а частыми короткими порциями, 400 тысяч раз в секунду. Дроссель и конденсаторы делают из них ровный.'],[/дроссел/i,'Дроссель','катушка. Ток в ней не может прыгнуть, поэтому толчки за ней становятся ровным током.'],[/предохранител/i,'Электронный предохранитель','микросхема, которая сама отключает питание при беде. После перегрузки включает его снова только по команде контроллера.'],[/затвор/i,'Затвор','управляющий вывод транзистора: напряжение на нём открывает и закрывает ключ.'],[/(?:^|[^а-яё])ключ/i,'Ключ','выключатель без движущихся частей: транзистор, который открывают и закрывают сигналом.'],[/транзистор/i,'Транзистор','деталь, которая пропускает или не пропускает ток по команде.'],[/контроллер/i,'Контроллер','маленький компьютер U401 на этой карте. Включает шины, меряет токи, докладывает.'],[/прошивк|программ/i,'Прошивка','программа внутри контроллера. Её ещё предстоит написать.'],[/сторож/i,'Сторож','микросхема, которой нужно регулярно подавать признак жизни. Не подали вовремя — считает, что программа зависла.'],[/защ[её]лк/i,'Защёлка','помнит «можно» с момента просьбы, пока её не сбросят.'],[/подтяж/i,'Подтяжка','резистор, который держит провод в спокойном состоянии, пока по нему никто ничего не передаёт.'],[/делител/i,'Делитель','два резистора подряд. В точке между ними часть напряжения.'],[/датчик\S* тока/i,'Датчик тока','резистор в тысячные доли ома. Чем больше ток, тем больше напряжение на нём; микросхема рядом его меряет.'],[/I2C/,'I2C','два провода, по которым микросхемы обмениваются числами. У каждой свой адрес.'],[/UART/,'UART','простая связь по одному проводу в каждую сторону.'],[/формовк/i,'Формовка','первое включение новой ячейки памяти повышенным напряжением. До неё ячейка не работает.'],[/кроссбар/i,'Кроссбар','решётка из проводов, на каждом пересечении ячейка памяти. Ради неё прибор и сделан.'],[/AFE/,'AFE','измерительная карта. В приборе их четыре, все питаются отсюда.'],[/Zynq/,'Zynq','главный процессор прибора. Стоит на соседней плате и раздаёт задания всем картам.'],[/материнск/i,'Материнская плата','большая плата, в которую вставлены все карты прибора.'],[/\bслот/i,'Слот','разъём материнской платы, в который вставлена эта карта.'],[/(?:^|[^а-я])шин[аыу]/i,'Шина','провод, общий для многих деталей.'],[/\bIn\d/,'In1, In2','два медных слоя внутри платы: In1 — земля, In2 — питания.']]"""

HOME = """  home:()=>({t:'Карта питания',m:'версия {{version}}',h:`<p>Карта получает 24 В и делает из них все напряжения прибора: +5, +3,3, +18 и −18 В. Она же следит, чтобы они были в норме, и решает, можно ли прибору работать.</p>
<p>24 В из слота проходят через электронный предохранитель. За ним стоят четыре преобразователя, по одному на напряжение. Отдельный маленький преобразователь питает контроллер: тот работает, даже когда всё остальное выключено. Контроллер включает шины по порядку, а разрешение работать выдаёт логика без программы.</p>
<dl class="fx"><div><dt>18–30 В</dt><dd>вход, обычно 24 В и 1,5 А</dd></div><div><dt>+5 В, до 3 А</dt><dd>четыре карты AFE и формовка</dd></div><div><dt>+3,3 В, 2,5 А</dt><dd>осциллографы и цифровая часть карт</dd></div><div><dt>±18 В, 1,2 А</dt><dd>из них карты AFE делают ±15 В</dd></div><div><dt>223 детали</dt><dd>с двух сторон платы 133 × 40 мм</dd></div></dl>
"""

SLAB = [("верх", "детали и толстые дорожки"), ("In1", "земля, весь слой", 1), ("In2", "питания, по участку на каждое"), ("низ", "мелкие детали и сигналы")]


SLOT_OLD = "const top=Math.min(...Q.map(q=>q[5])),x0=Math.min(...o.s[8].map(q=>q[4])),x1=Math.max(...o.s[8].map(q=>q[4])),y1=top+9,"
SLOT_NEW = "const ys=Q.map(q=>q[5]),top=Math.min(...ys)-2.5,x0=Math.min(...o.s[8].map(q=>q[4])),x1=Math.max(...o.s[8].map(q=>q[4])),y1=Math.max(top+9,Math.max(...ys)+3.5),"


def table(roles, parts):
    js = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return {
     "viewer.js": [
        ("if(t&&t[5]*k<8)", "if(t&&t[5]*k<10)", 1),
        # wires have names in words, and both halves of a chip have a name
        ("nick=i=>{const n=B.nets[i];", "SIGNAL=" + js(data.SIGNAL) + ",RAILN=a=>B.rail.has(B.nets.indexOf(a)),nick=i=>{const n=B.nets[i];if(SIGNAL[n])return SIGNAL[n];", 1),
        ("if(!r||seen.has(r)||small(r)&&!f.lone", "if(!r||seen.has(r)&&!/^[UQ]/.test(r)||small(r)&&!f.lone", 1), ("if(t&&t[5]*k<10)L.push([[r,...(big", "if(t&&t[5]*k<10)L.push([[/^[UQ]\\d+[A-Z]$/.test(t[6])?t[6]:r,...(big", 1),
        ("const T=s[7].filter(i=>f.texts[i][5]>1.5&&!f.texts[i][4]", "const T=s[7].filter(i=>(f.texts[i][5]>1.5||f.texts[i].ref)&&!f.texts[i][4]", 1),
        # the way to a step is drawn calmly: red are only the parts of the step and what hangs on its wires
        ("via=this.sup?F&&!F.whole?this.route.syms:f.main:null", "via=this.sup?F&&!F.whole?this.route.syms:this.group?f.main:null:null", 1),
        ("const lit=part||q0[4]||!F||soft;", "const lit=(part||q0[4]||!F||soft)&&!(this.sup&&!part&&this.own?.size&&!this.holds(j,F?new Set([refAt(F.p)]):this.own)&&!q0[8].some(q=>this.on(q[1])));", 1),
        ("this.grp=o.group||null;", "this.grp=o.group||null;this.own=new Set((o.own||[]).map(refAt));", 1),
        ("supplyPage(nets,[],...this.room())", "supplyPage(nets,o.home?(o.group||o.own||[]).map(refAt):[],...this.room())", 1),
        # short names of the blocks beside the small boards
        ("if(Math.max(...S.map(s=>g.measureText(B.map.blocks[s.i][1]).width))+38>", "if(Math.max(...S.map(s=>g.measureText(NM(s.i)).width))+30>", 1),
        ("  callouts(g,k,v,d,V){", "  callouts(g,k,v,d,V){const NM=i=>({'Предохранитель 24 В':'Вход 24 В','Дежурные 3,3 В':'Дежурные','Контроллер U401':'Контроллер','Разрешение и STOP':'Разрешение'})[B.map.blocks[i][1]]||B.map.blocks[i][1];", 1), ("const t=B.map.blocks[s.i][1],w=", "const t=NM(s.i),w=", 1),
        # the way is calm also where a part of a step is open: red only on the wires of the step
        ("for(const q of w.segs)poly(a,q);for(const j of w.syms)for(const q of f.syms[j][8])poly(a,q.slice(2,6));f.syms.forEach((s,j)=>{if(this.holds(j,R))", "for(const q of w.segs)if(this.on(q.c))poly(a,q);for(const j of w.syms)for(const q of f.syms[j][8])if(this.on(q[1]))poly(a,q.slice(2,6));f.syms.forEach((s,j)=>{if(this.holds(j,R))", 1),
        ("g.strokeStyle=lit?ink.red:ink.ink;", "g.strokeStyle=lit?ink.red:this.sup&&!part&&this.own?.size?ink.mut:ink.ink;", 1),
        ("L=this.route.segs.map(p=>{", "L=this.route.segs.filter(q=>q.c===undefined||this.on(q.c)).map(p=>{", 1), ("src=red.has(i)&&!t[4];", "src=!this.sup&&red.has(i)&&!t[4];", 1),
        # names of the open pins and of the wires at them, in letters one can read
        ("&&/^(Показан|дальше) /.test(t[6])?Math.max(8.5,t[5]*k)", "&&(cap8.has(i)||/^(Показан|дальше) /.test(t[6]))?Math.max(8.5,t[5]*k):t.ref&&this.sup&&/^J/.test(t[6])?Math.max(12,t[5]*k)", 1),
        ("this.sup&&k<4.4?", "this.sup&&k<5.9?", 1), ("if(this.sup){if(k<4.4)", "if(this.sup){if(k<5.9)", 1),
        # the sheet is laid out for what is open: always all of it in the window
        ("  framed(){", "  framed(){return null;", 1), ("this.turn(page,sup&&was!==nets.join()?", "this.turn(page,sup?", 1), ("supplyPage(this.sel.nets,[refAt(F.p)],", "supplyPage(this.sel.nets,uniq([...this.own||[],refAt(F.p)]),", 1),
        ("this.S.skip=[];if(this.sup){", "this.S.skip=[];if(this.sup){/* arrows keep off the letters */this.S.skip=T.filter((t,i)=>!off.has(i)&&t[5]*k>=6.2).map(textBox).map(b=>[(b[0]-v[0])*k,(b[1]-v[1])*k,(b[2]-v[0])*k,(b[3]-v[1])*k]);", 1), ("if(t[7]&&!src)", "if((t[7]||this.sup)&&!src)", 1), ("this.lots>4?", "this.lots>14?", 1), ("off=new Set(titled.flatMap(q=>q[1]));", "off=new Set(titled.flatMap(q=>q[1])),cap8=new Set();if(this.sup)/* captions of loose wire ends: one that would lie on another stays away */{const L=[];if(!f.crowd)T.forEach((t,i)=>{if(t[0]!==8||!own.has(i)||t[5]*k>=8.5)return;const b=textBox([...t.slice(0,5),8.5/k,...t.slice(6)]);if(L.some(u=>b[0]<u[2]&&b[2]>u[0]&&b[1]<u[3]&&b[3]>u[1]))return;L.push(b);cap8.add(i)})}if(this.sup&&k<5.9){const own=this.group?new Set(this.grp.map(refAt)):this.own;if(own?.size)f.syms.forEach((s,j)=>{const r=f.refs[j];if(r&&this.holds(j,own))for(const i of s[7])if(T[i][6].startsWith(r)&&T[i][5]*k<7.5)off.add(i)})}", 1),
        # the small parts of the step have their numbers too, in smaller letters, wherever there is room
        ("[b[2],b[1],b[2],b[3]]])]);return}", "[b[2],b[1],b[2],b[3]]])]);if(k<5.9)this.minor(g,k,v,d,titled);this.pinNames(g,k,v,d);return}", 1),
        ("  symAt(x,y){", """  pinNames(g,k,v,d){const f=this.file,N=[];if(f.crowd)return;g.save();g.setTransform(d,0,0,d,0,0);g.font='500 9.5px Inter,Arial,sans-serif';g.textBaseline='middle';g.lineJoin='round';g.strokeStyle=ink.bg;g.lineWidth=2.5;f.syms.forEach((s,j)=>{const r=f.refs[j];if(!r||!/^U/.test(r)||this.own?.size&&!this.holds(j,this.own))return;const S=s[8],nw=widthOf(r)*6.6+4,cx=((s[0]+s[2])/2-v[0])*k,cy=((s[1]+s[3])/2-v[1])*k,W=(Math.max(...S.map(q=>q[4]))-Math.min(...S.map(q=>q[4])))*k;for(const q of S){if(!this.on(q[1]))continue;const t=s[7].map(i=>f.texts[i]).filter(t=>/[A-Za-z]/.test(t[6])&&t[6]!==r&&t[5]<1.6&&Math.hypot(t[1]-q[4],t[2]-q[5])<2.4).sort((a,b)=>Math.hypot(a[1]-q[4],a[2]-q[5])-Math.hypot(b[1]-q[4],b[2]-q[5]))[0];if(!t||t[5]*k>=7)continue;const nm=t[6].replace(/~\\{([^}]*)\\}/g,'$1'),w=g.measureText(nm).width,x=(q[4]-v[0])*k,y=(q[5]-v[1])*k,flat=Math.abs(q[3]-q[5])<.05,left=q[2]<q[4],up=q[3]<q[5];if(flat&&w>W*.46)continue;const b=flat?[left?x+3:x-3-w,y-5,left?x+3+w:x-3,y+5]:[x-5,up?y+3:y-3-w,x+5,up?y+3+w:y-3];if(b[0]<cx+nw&&b[2]>cx-nw&&b[1]<cy+9&&b[3]>cy-9)continue;if(N.some(u=>b[0]<u[2]&&b[2]>u[0]&&b[1]<u[3]&&b[3]>u[1]))continue;N.push(b);g.save();g.translate(flat?b[0]:x,flat?y:b[3]);if(!flat)g.rotate(-Math.PI/2);g.textAlign='left';g.strokeText(nm,0,.5);g.fillStyle=ink.ink;g.fillText(nm,0,.5);g.restore()}});g.restore()}
  minor(g,k,v,d,titled){const f=this.file,own=this.group?new Set(this.grp.map(refAt)):this.own,seen=new Set(titled.map(q=>q[0][0].replace(/[A-Z]$/,''))),L=[];if(!own?.size)return;f.syms.forEach((s,j)=>{const r=f.refs[j];if(!r||seen.has(r)||!this.holds(j,own))return;const t=s[7].map(i=>f.texts[i]).find(t=>t[6].startsWith(r));if(t&&t[5]*k>=7.5)return;seen.add(r);L.push([r,...s.slice(0,4)])});if(!L.length)return;
    const rects=[...f.syms.filter((s,j)=>f.refs[j]).map(s=>s.slice(0,4)),...f.wires.map(w=>{const e=1.6/k;return [Math.min(w[3],w[5])-e,Math.min(w[4],w[6])-e,Math.max(w[3],w[5])+e,Math.max(w[4],w[6])+e]}),...f.texts.filter(t=>t[5]*k>=6.2||t[7]||t[0]===8&&!f.crowd).map(t=>textBox(t[0]===8&&t[5]*k<8.5?[...t.slice(0,5),8.5/k,...t.slice(6)]:t)),...(f.frames||[]).flatMap(b=>[[b[0],b[1],b[2],b[1]],[b[0],b[3],b[2],b[3]],[b[0],b[1],b[0],b[3]],[b[2],b[1],b[2],b[3]]]),...titled.map(([q])=>{const w=widthOf(q[0])*12.5/k,h=13/k,b=q.slice(1,5),x=(b[0]+b[2])/2,m=(b[1]+b[3])/2;return q[7]===2?[b[0],m-h*.7,b[0]+w,m+h*.7]:q[7]>0?[x-w/2,b[3],x+w/2,b[3]+h*1.4]:q[7]<0?[x-w/2,b[1]-h*1.4,x+w/2,b[1]]:[b[2],m-h*.7,b[2]+w+5/k,m+h*.7]})];tiny(g,k,v,d,L,rects)}
  symAt(x,y){""", 1),
        ("/* the sheet and the two faces of the board with one choice.", """/* the numbers of small parts: beside, over or under their own part, upright beside a tall one if that is the only room; none on top of anything else. What finds no room at the part gets a line to it */
function tiny(g,k,v,d,L,full){const at=q=>[(q[0]-v[0])*k,(q[1]-v[1])*k,(q[2]-v[0])*k,(q[3]-v[1])*k],busy=full.map(at),W=(v[2]-v[0])*k,H=(v[3]-v[1])*k,fs=10.5;g.save();g.setTransform(d,0,0,d,0,0);g.font=`600 ${fs}px Inter,Arial,sans-serif`;g.textAlign='left';g.textBaseline='alphabetic';g.lineJoin='round';
  const free=r=>r[0]>=2&&r[1]>=2&&r[2]<=W-2&&r[3]<=H-2&&!busy.some(u=>r[0]<u[2]&&r[2]>u[0]&&r[1]<u[3]&&r[3]>u[1]),late=[],say=(t,x,y,up,b,line)=>{if(line){const X=(b[0]+b[2])/2,Y=(b[1]+b[3])/2,r=line;g.strokeStyle=ink.mut;g.lineWidth=1;g.beginPath();g.moveTo(Math.max(r[0],Math.min(r[2],X)),Math.max(r[1],Math.min(r[3],Y)));g.lineTo(Math.max(b[0],Math.min(b[2],(r[0]+r[2])/2)),Math.max(b[1],Math.min(b[3],(r[1]+r[3])/2)));g.stroke()}g.save();g.translate(x,y);if(up)g.rotate(-Math.PI/2);g.strokeStyle=ink.bg;g.lineWidth=3;g.strokeText(t,0,0);g.fillStyle=ink.ink;g.fillText(t,0,0);g.restore()};
  const place=(t,q,far)=>{const b=at(q),w=g.measureText(t).width,h=fs*.8,cx=(b[0]+b[2])/2,cy=(b[1]+b[3])/2,S=[];const put=(x,y,up)=>S.push([x,y,up,up?[x-h-1,y-w-1,x+1,y+1]:[x-1,y-h-1,x+w+1,y+1]]);
    if(!far){for(const e of [3,6]){put(b[2]+e,cy+h/2);put(b[0]-e-w,cy+h/2);put(cx-w/2,b[1]-e);put(cx-w/2,b[3]+e+h);put(b[2]+e,b[1]+h/2);put(b[2]+e,b[3]);put(b[0]-e-w,b[1]+h/2);put(b[0]-e-w,b[3])}for(const e of [3,5]){put(b[2]+e+h,cy+w/2,1);put(b[0]-e,cy+w/2,1)}}
    else for(let R=16;R<=70;R+=6)for(let a=0;a<16;a++){const x=cx+Math.cos(a*Math.PI/8)*R*1.2,y=cy+Math.sin(a*Math.PI/8)*R;put(x-w/2,y+h/2)}
    const s=S.find(z=>free(z[3]));if(!s)return 0;busy.push(s[3]);say(t,s[0],s[1],s[2],b,far?s[3]:0);return 1};
  for(const [t,...q] of L)if(!place(t,q,0))late.push([t,...q]);for(const [t,...q] of late)place(t,q,1);g.restore()}

/* the sheet and the two faces of the board with one choice.""", 1),
        ("[['Слот и линии','slot line'],['Управление','fpga reg eep flash osc jtag led'],['Задаёт напряжение','dac sub'],['Держит линию','amp rng sw'],['Измеряет ток','cur prec'],['Осциллограф','sin sadc'],['Питание','filt pm15 buck ldo']]", js(data.ZONES), 1),
        ("o.home==='power.kicad_sch'&&", "!!o.home&&", 1), ("f.texts[i].ref)&&!f.texts[i][4])", "f.texts[i].ref)&&!f.texts[i][4]&&f.texts[i][7]!==5)", 1)],
     "pages.js": [
        ("if(SOLO[r])return SOLO[r];", "if(D.short[r])return D.short[r];", 1),
        ("a==='U'?k>=700?CHIP[k%100]:k<300?'регистр':'вход осциллографа':{D:'диод'", "{D:'диод'", 1),
        ("it.w!=='power'&&!!B.walks[it.w]?.[it.i]?.[6]?.f", "!!B.walks[it.w]?.[it.i]?.[6]?.s", 1),
        ("<dt>За бусинами</dt>", "<dt>Дальше по пути</dt>", 1), ("<h5>Кого питает за бусинами</h5>", "<h5>Кого питает дальше</h5>", 1),
        ("Питание приходит с карты питания через слот ", "Питание приходит с материнской платы через слот ", 1), ("дело в карте питания или в контакте слота", "дело в блоке питания, предохранителе материнской платы или в контакте слота", 1),
        ("if(kind==='bead')L.push(/^R/.test(part)?", "if(kind==='link')L.push(!/^R/.test(part)?`До ${btn(part)} есть, после пусто — деталь не пропаяна, сгорела или закрыта.`:/^R/.test(part)?", 1),
        ("`дроссель ${btn(refOf(feed[0]))} `", "`${btn(refOf(feed[0]))} `", 1),
        ("for(const {k,n,R} of G.values()){box.insertAdjacentHTML('beforeend',partRow(R,'','',' by'));", "if(G.size){const L=[...G.values()].flatMap(g=>g.R),R=L.filter(r=>/^[JUQL]/.test(r)||f.main.has(f.refs.indexOf(r)));if(R.length)box.insertAdjacentHTML('beforeend',`<div class=\"pr by\" data-refs=\"${R.join(' ')}\"><p>На листе KiCad виден и весь путь сюда: ${R.map(r=>`${btn(r)} <i>${esc(shortOf(r)||role(r))}</i>`).join(', ')}.${L.length>R.length?' Остальные детали на листе тоже описаны на своих шагах.':''}</p></div>`)}else for(const {k,n,R} of []){", 1),
        ("const key=e=>Math.min(", "const key=e=>!e.dataset.refs?2e9:Math.min(", 1),
        ("Дальше по пути, на картинках следующих шагов", "Остальное на листе KiCad", 1), ("n=e=>Math.min(99,...e", "n=e=>e.classList.contains('by')||!e.dataset.refs?100:Math.min(99,...e", 1),
        ("одна из шестнадцати работ", f"одна из {roles} работ", 1)],
     "way.js": [
        ("y=TOP+H1+36+LL", "y=TOP+H1+36+LL+(N.has('J101')?25:0)", 1),
        ("const isMain=r=>/^[UFLYJQT]/.test(r)", "const isMain=r=>/^[UFLYJQT]/.test(r)||" + js(data.SHUNTS) + ".includes(r)", 1),
        # on the small picture the contacts of the card have their number under the board, at the contacts themselves
        ("text(W0/2,Y(C.h)+(sml?13:14),", "text(W0/2,Y(C.h)+(sml?13:14)+(sml&&N.has('J101')?25:0),", 1), ("(sml?60:40)+(o.part?18:0)", "(sml?60:40)+(sml&&N.has('J101')?25:0)+(o.part?18:0)", 1),
        ("for(const r of src){if(one||inZ(r)", "for(const r of src){if(sml&&r==='J101'||one||inZ(r)", 1),
        ("for(const r of vis){const e=cross(r);", "for(const w of R)if(w.src==='J101'&&!sl&&w.roots[0]&&In(...w.roots[0])&&!put.some(q=>q==='J')){put.push('J');const [a,b]=w.roots[0];s+=mark(['J101, контакты',`отсюда ${w.volt}`],num('J101'),[x(a)-7,y(b)-7,x(a)+7,y(b)+7],12,B)}for(const r of vis){const e=cross(r);", 1),
        # a wire that is not a supply has pins, not supply pins
        ("T.push(n.length>1?`${n.length} ${n.length<5?'вывода':'выводов'} питания`", "T.push(/^измеритель/.test(role(r))&&!nets.includes('+3V3_AON')?n.length>1?`${n.length} ${n.length<5?'входа':'входов'} измерения`:`вход № ${n[0]}`:n.length>1?nets.every(RAILN)?`${n.length} ${n.length<5?'вывода':'выводов'} питания`:n.length<4?`выводы № ${n.join(', ')}`:`${n.length} ${n.length<5?'вывода':'выводов'}`", 1),
        # the way to the slot is what these steps are about: never pale
        ("vis.filter(r=>!r.al.some(a=>P.includes(a))&&", "vis.filter(r=>!r.al.includes('J101')&&!r.al.some(a=>P.includes(a))&&", 1),
        # a way that ends at the contacts of the card: their number stands on the small picture of the board
        ("  const crowd=!!o.sub&&sml;", "  if(N.has('J101')&&(sml||!src.has('J101'))){const L=pads('J101'),q=to([Math.min(...L.map(q=>q[2])),Math.min(...L.map(q=>q[3]))-120,Math.max(...L.map(q=>q[2])),Math.max(...L.map(q=>q[3]))+120],X,Y);if(sml){const w=wOf('J101, контакты',12.5,700)+pw(num('J101'))+6,c=(q[0]+q[2])/2,l=Math.max(4,Math.min(W0-w-4,c-w/2)),e=Y(C.h);s+=`<path d=\"M${f1(Math.max(4,q[0]-3))} ${f1(e+2)}H${f1(Math.min(W0-4,q[2]+3))}\" stroke=\"${INK.ink}\" stroke-width=\"2\"/>`+pill(l+pw(num('J101'))/2,e+15,num('J101'))+text(l+pw(num('J101'))+6,e+19.5,'J101, контакты','start',12.5,INK.ink,700)}else s+=label(['J101, контакты'],num('J101'),q,sml?12.5:13.5,lim0,0,sml?0:1)}\n  const crowd=!!o.sub&&sml;", 1),
        ("'U201'", "'U000'", 7), ("LOCAL.includes(it.i)", "!!B.walks[it.w][it.i][6].lo", 2), ("APART.includes(it.i)", "!!y[6].ap", 1), ("volts:!g&&it.i===12", "volts:false", 1), ("(!!y[6].k||it.i===0)", "!!y[6].k", 1),
        ("[['+3V3','3,3 В от FB104'],['+5V','5 В от FB103']]", "[]", 1)],
     "supply.js": [
        ("const Q=s[8].filter(q=>open.has(net(q)));", "const Q=s[8].filter(q=>open.has(net(q))&&!(f.refs[j]==='U303'&&B.nets[net(q)]===" + js(data.NEG) + "));", 1), ("  f.syms.forEach((s,j)=>{if(pass.has(f.refs[j])){", "  if(pass.has('U303'))pass.add('D302');f.syms.forEach((s,j)=>{if(pass.has(f.refs[j])){", 1),
        ("map(w=>w.slice(3)),syms}", "map(w=>Object.assign(w.slice(3),{c:w[0]})),syms}", 1),
        # arrows show where a signal goes: a resistor that only holds the wire up or down is no destination
        ("if(r&&r!=='J101'&&(seed||!small(r)||pass.has(r)))", "if(r&&r!=='J101'&&(seed?!holds.has(r):!small(r)||pass.has(r)))", 1), ("  const run=new Set();", "  const holds=new Set();if(seed){const src=new Set([...seed].map(refOf)),all=uniq(f.refs.filter(r=>r&&!src.has(r))),idle=all.filter(r=>/^[RC]\\d/.test(r)&&small(r)&&B.pins[B.ref.get(r)].some(q=>isGnd(q[1])||B.rail.has(q[1]))||/^C/.test(r)&&B.pins[B.ref.get(r)].every(q=>N.includes(q[1])));if(idle.length<all.length||f.refs.includes('J101')&&src.has('J101'))for(const r of idle)holds.add(r)}\n  const run=new Set();", 1),
        ("if(seed&&!seed.has(f.refs[j]+'.'+q[0]))continue;", "if(seed?!seed.has(f.refs[j]+'.'+q[0]):B.rails[B.rail.get(net(q))]?.[5]!=='slot')continue;", 1),
        ("[['верх','детали и короткие дорожки'],['In1','сигналы'],['In2','земля, весь слой',1],['In3','питание'],['In4','питание и длинные сигналы'],['In5','земля, весь слой',1],['In6','сигналы'],['низ','детали и короткие дорожки']]", js(SLAB), 1),
        ("восемь слоёв меди", "четыре слоя меди", 1), ("up?y(0)-7:y(7)+1.2", "up?y(0)-7:y(3)+1.2", 1), ("up?y(0)-2.9:y(7)+5.3", "up?y(0)-2.9:y(3)+5.3", 1), ("up?y(0)-1.2:y(7)+1.2,x,up?y(5):y(2)", "up?y(0)-1.2:y(3)+1.2,x,y(1)", 1), ("for(const i of [2,5])f.dots", "for(const i of [1])f.dots", 1),
        ("T(x0,y(7)+13.5", "T(x0,y(3)+13.5", 1), ("сразу вниз, в оба слоя земли", "сразу в слой земли", 1), ("f.h=y(7)+18", "f.h=y(3)+18", 1)],
     "app.js": [
        ("near:nearOf(it)}:{};", "near:nearOf(it),own:groupOf({...it,j:-1})}:{};", 1),
        ("'afe.'+k", "'power.'+k", 2), ("шестнадцать работ на 1325 деталей", f"{len(data.WORKS)} работ на {parts} детали", 1), ("return chanPick()+rail+", "return rail+", 1),
        ("{power:'power',fpga:'fpga',regs:'channel',dac:'channel',amp:'channel',line:'channel','cur-m':'channel',precise:'precise_adc',scope:'scope_adc',out:'fpga'}", js(dict(aon="slot", dig="digital", p18="analog", n18="analog", sup="supervisor", fan="slot") | {"in": "slot"}), 1),
        ("p[1]==='power.kicad_sch'", "p[1]==='slot.kicad_sch'", 1), ("P.findIndex(p=>p[0]===`Канал ${A.ch}`)", "0", 1), ("номер детали (FB101), цепь (+18, VSET, LINE8) или слово (диод, стабилизатор)", "номер детали (U201), цепь (+18, STOP, ARM_OK) или слово (диод, дроссель)", 1)],
     "kicad.js": [("parts:['J101','U201']", "parts:['J101','Q101']", 1)],
     "path.js": [],
     "leaf.js": [
        ("o.T.filter(t=>big.includes(t)||near(t[1],t[2]))", "o.T.filter(t=>big.includes(t)||near(t[1],t[2])&&(!/^\\d+$/.test(t[6])||Q.some(q=>q[0]===t[6])))", 1),
        ("if(flags.length>6){if(", "if(LOTS&&told.length)continue;if(LOTS)told.push(o);else if(flags.length>6){if(", 1),
        ("{const aspect=W0/H0,{got,chan,roots}=leafParts(N,own),f={", "{LOTS=own.length>40;const aspect=W0/H0,{got,chan,roots}=leafParts(N,own),f={crowd:LOTS,", 1),
        ("function slotEnd(", "let LOTS=false;\nfunction slotEnd(", 1),
        ("1.69*12/cap>=8", "1.69*12/cap>=10", 1),
        # the ground sign of a pin that is not drawn goes too
        ("  /* the other end of a resistor or capacitor whose wire", "  for(const o of D)if(!o.r&&o.s[8].some(q=>isGnd(S.p[3][q[1]])))o.T=[];\n  if(D.some(o=>o.r==='U401')){const at=new Set([...W.flatMap(w=>[key(w[1],w[2]),key(w[3],w[4])]),...D.filter(o=>o.r).flatMap(o=>o.s[8].map(q=>key(q[2],q[3])))]);for(let i=D.length-1;i>=0;i--)if(!D[i].r&&D[i].s[8].length&&!D[i].s[8].some(q=>at.has(key(q[2],q[3]))))D.splice(i,1)}\n  /* the other end of a resistor or capacitor whose wire", 1),
        ("if(r==='J101')slotEnd(o,want,S);", "if(r==='J101')slotEnd(o,want,S);if(r==='U401')chipCut(o,want,S);", 1),
        # a step on both sides of a part (a sensor): every wire of the step is followed
        ("for(const m of [n,...kids])for(const h of here)", "for(const m of [n,...N.filter(q=>q!==n&&!roots.includes(q)),...kids])for(const h of here)", 1),
        # +18 V has four switches: the two outside the chip belong to its way
        ("open=new Set([up,r[0],swOf(i)]);", "open=new Set([up,r[0],swOf(i),...(r[4]==='U301'?B.pins[B.ref.get('L301')].map(q=>q[1]):[])]);if(r[4]==='U301')for(const x of ['Q301','L301'])go.add(x);", 1),
        # frames of the way are half as large as the frame of the step; other consumers, told of on their own steps, stay out
        ("F=L.map(([g,z])=>leafFrame(g,z,z,want,cap)).filter(Boolean);", "F=L.map(([g,z])=>leafFrame(g,z,z,want,cap)).filter(Boolean);if(!isStep(N)&&own.length&&F.some(q=>mine(q))){F=F.filter(q=>mine(q)||q.D.some(o=>way.has(o.r))).map(q=>{if(mine(q))return q;const [g,z]=L.find(([g,z])=>g.S===q.S&&z===q.name);return shrink(leafFrame(g,z,z,want,cap/LESS),LESS)})}", 1),
        ("  const pad=2.5;let cap,gap,head;", "  const mine=q=>q.D.some(o=>o.r&&o.r!=='J101'&&own.includes(o.r))||own.length===1&&q.D.some(o=>o.r===own[0]),way=new Set(['J101',...roots.flatMap(n=>upTo(B.rail.get(n)).flatMap(i=>[B.rails[i][4],coilOf(i)]))].filter(Boolean));\n  const pad=2.5;let cap,gap,head;", 1),
        ("/* all frames on one sheet, in the order", """/* the controller has 64 pins: only the piece with the pins that matter is drawn, torn where the rest goes on */
function chipCut(o,want,S){const b=o.shapes.find(s=>s[3]===1&&s[7]>30),Q=o.s[8].filter(q=>want.has(S.p[3][q[1]])&&!isGnd(S.p[3][q[1]]));if(!b||!Q.length)return;const [X0,Y0,w,h]=b.slice(4),X1=X0+w,Y1=Y0+h,at=(v,e)=>Math.abs(v-e)<.1,l=Q.filter(q=>at(q[4],X0)),r=Q.filter(q=>at(q[4],X1)),t=Q.filter(q=>at(q[5],Y0)),d=Q.filter(q=>at(q[5],Y1)),side=[...l,...r],WD=30,lo=(L,i)=>Math.min(...L.map(q=>q[i])),hi=(L,i)=>Math.max(...L.map(q=>q[i])),v=[...t,...d];
  let y0=t.length?Y0:Math.max(Y0,lo(side,5)-4.5),y1=d.length?Y1:side.length?Math.min(Y1,hi(side,5)+4.5):Y0+15;if(y1-y0<12){const m=(y0+y1)/2;y0=Math.max(Y0,m-6);y1=y0+12;if(y1>Y1){y1=Y1;y0=y1-12}}
  let x0=l.length?X0:r.length?X1-WD:lo(v,4)-9,x1=r.length?X1:l.length?X0+WD:hi(v,4)+9;if(v.length){x0=Math.max(X0,Math.min(x0,lo(v,4)-6));x1=Math.min(X1,Math.max(x1,hi(v,4)+6))}
  const P=[],edge=(a,b,c,e,torn)=>{P.push(a,b);if(torn)for(const z of [1,2,3]){const s=z%2?1.1:-1.1;P.push(a+(c-a)*z/4+(a===c?s:0),b+(e-b)*z/4+(b===e?s:0))}};edge(x0,y0,x1,y0,!at(y0,Y0));edge(x1,y0,x1,y1,!at(x1,X1));edge(x1,y1,x0,y1,!at(y1,Y1));edge(x0,y1,x0,y0,!at(x0,X0));P.push(x0,y0);
  o.shapes=[[1,.25,1,0,...P],...o.shapes.filter(s=>s[3]===0&&s.length===8&&Q.some(q=>Math.hypot(s[4]-q[4],s[5]-q[5])<.1||Math.hypot(s[6]-q[4],s[7]-q[5])<.1))];const cx=r.length&&!l.length?x0+10:l.length&&!r.length?x1-10:(x0+x1)/2,cy=(y0+y1)/2+(t.length&&!side.length?3:0);
  o.T=o.T.filter(t=>t[6].startsWith(o.r)||t[5]>1.5||Q.some(q=>Math.hypot(t[1]-q[4],t[2]-q[5])<1.7||/^\\d+$/.test(t[6])&&Math.hypot(t[1]-(q[2]+q[4])/2,t[2]-(q[3]+q[5])/2)<1.6));let i=0;for(const t of o.T)if(t[6].startsWith(o.r)||t[5]>1.5&&t[6].startsWith('STM')){t[1]=cx;t[3]=1;t[4]=0;t[2]=t[6].startsWith(o.r)?cy:cy+2.4;if(!t[6].startsWith(o.r))t[5]=1.6,t[2]=cy+2.8}
  o.s=[Math.min(x0,lo(Q,2)),Math.min(y0,lo(Q,3)),Math.max(x1,hi(Q,2)),Math.max(y1,hi(Q,3)),...o.s.slice(4,8),Q]}
/* a frame drawn smaller */
const LESS=.5;
function shrink(q,s){const M=(a,i,j=a.length)=>{for(let z=i;z<j;z++)a[z]*=s};for(const o of q.D){M(o.s,0,4);for(const e of o.s[8])M(e,2,6);for(const t of o.T){t.ref=t[5]>1.5;M(t,1,3);t[5]*=s}for(const e of o.shapes){if(e[3]===3){M(e,4,8);M(e,e.length-2)}else M(e,4)}}for(const c of q.G){M(c.T,1,3);c.T[5]*=s}for(const e of q.port)M(e,1,3);for(const w of q.seg)M(w,1,5);q.w*=s;q.h*=s;return q}
/* all frames on one sheet, in the order""", 1),
        # the contacts of J101 stand at the sides of its symbol, not on top: the body reaches from the first shown contact to the last
        (SLOT_OLD, SLOT_NEW, 1), ("t[1]=x1+1;t[2]=top+2+i*2.4;t[3]=0;t[4]=0}o.T.push([1,x1+1,top+2+big.length*2.4,0,0,1.5,", "t[1]=(x0+x1)/2;t[2]=(top+y1)/2-.6+i*2.4;t[3]=1;t[4]=0}o.T.push([1,(x0+x1)/2,(top+y1)/2-.6+big.length*2.4,1,0,1.5,", 1),
        ("z=o&&o!==name?o:f.zones.find(z=>z!==name&&a>=z[0]-2.6&&a<=z[2]+2.6&&b>=z[1]-2.6&&b<=z[3]+2.6)", "z=f.zones.find(z=>z!==name&&a>=z[0]-2.6&&a<=z[2]+2.6&&b>=z[1]-2.6&&b<=z[3]+2.6)||(o&&o!==name?o:undefined)", 1),
        ("T[6]=`${i===undefined?nick(n):VOLT(i)}", "T[6]=`${i===undefined||B.rails[i][4]==='Q103'?nick(n):VOLT(i)}", 1),
        # names of wires that stand close together are as large as the room between them
        ("  G.sort((a,b)=>a.y-b.y);", "  G.sort((a,b)=>a.y-b.y);/* close wires: names as large as can still be read, moved apart in the order of the wires */for(const u of [0,2]){const A=G.filter(c=>c.T[3]===u&&!c.T[4]&&c.T[6]);for(const c of A){const L=A.filter(q=>Math.abs(q.x-c.x)<12&&!q.done);if(L.length<2||c.done)continue;const g=[L[0]];for(const q of L.slice(1))if(q.y-g.at(-1).y<ts*1.1&&q.y-g.at(-1).y>.1)g.push(q);else if(g.length>1)break;else g[0]=q;if(g.length<2)continue;const d=Math.min(...g.slice(1).map((q,i)=>q.y-g[i].y)),e=Math.min(ts,Math.max(d*.92,cap*.6)),m=g.reduce((a,q)=>a+q.y,0)/g.length,st=Math.max(d,e*1.06);g.forEach((q,i)=>{q.done=1;q.T[5]=e;q.T[2]=m+(i-(g.length-1)/2)*st+e*.35;q.b=textBox(q.T)})}}", 1),
        # a wire that goes on behind a sheet label keeps the label's name: the other end stands in another frame
        ("  /* cut the wires where others meet them, then", "  if(g.has)for(const [,t,i] of f.tags){const n=S.nets.get(i),q=f.texts[t];if(!g.has.has(n)||cuts.some(c=>c[0]===n)||!g.isles.has(i))continue;let b=null,m=6;for(const w of W)if(w[0]===n)for(const e of [[w[1],w[2]],[w[3],w[4]]]){const d=Math.hypot(e[0]-q[1],e[1]-q[2]);if(d<m){m=d;b=e}}if(b)cuts.push([n,...b,b[0]+(q[4]?0:q[3]===2?-.01:.01),b[1]+(q[4]?q[3]===2?.01:-.01:0)])}\n  /* cut the wires where others meet them, then", 1),
        # a pin of the step that goes straight to a sheet label has no wire to follow: its name stands at the pin
        ("if(o.r&&(small(o.r)||maker(o.r)))for", "if(o.r)for", 1), ("if(!small(o.r)&&!B.rail.has(n))continue;", "if(!small(o.r)&&!(B.rail.has(n)&&maker(o.r))&&!(g.has?.has(n)&&!B.rail.has(n)))continue;", 1),
        ("const t=small(o.r)?nick(n):VOLT(B.rail.get(n))", "const t=small(o.r)||!B.rail.has(n)||SIGNAL[B.nets[n]]?nick(n):VOLT(B.rail.get(n))", 1),
        ("u?2:0,0,e,t];o.T.push(T)}", "u?2:0,0,e,t];if(!small(o.r)&&!B.rail.has(n)){T[7]=5;T.nm=1}o.T.push(T)}", 1), ("const e=small(o.r)?Math.min(ts,1.7):ts,T=v", "const e=small(o.r)?Math.min(ts,1.7):Math.min(ts,2.4),T=v", 1),
        ("if(I.length&&![...got.values()].some(g=>g.has?.has(n)))", "if(I.length)", 1)]}


def scripts(roles, parts):
    out = []
    for f in FILES:
        s = (AFE / f).read_text()
        for old, new, n in table(roles, parts)[f]:
            assert s.count(old) == n, (f, "found", s.count(old), "times", old[:90]); s = s.replace(old, new)
        if f == "pages.js":
            i = s.index("const TERMS=["); j = s.index("].map(([r,...q])=>[new RegExp(", i); s = s[:i] + "const TERMS=" + TERMS + s[j + 1:]
            i = s.index("const TERMS2=["); j = s.index("/* the third text", i); s = s[:i] + "const TERMS2=[];\n" + s[j:]
            i = s.index("  home:()=>({t:'Карта AFE'"); j = s.index("<h5>Как пользоваться</h5>", i); s = s[:i] + HOME + s[j:].replace("от слота до ножек микросхем, и за бусинами тоже", "от слота до ножек микросхем", 1)
        out.append(s.rstrip())
    return "\n\n".join(out)
