/* The words: what a block, a part or a wire is, where it comes from and where it goes. Every page of the tabs is made here. */
const partVal=r=>{const p=D.parts[r];return p?D.values[p[1]][0].replace(/\u00a0/g,' '):''},rank=r=>({J:0,U:1,Y:2,Q:2,FB:3,L:3,D:4,RN:5,R:5,C:6}[r.match(/^[A-Z]+/)[0]]??4);
const mmT=v=>(v<10?v.toFixed(1):v.toFixed(0)).replace('.',',').replace(/,0$/,''),plural=(n,a,b,c)=>n%10===1&&n%100!==11?a:n%10>1&&n%10<5&&(n%100<10||n%100>20)?b:c;
const CHIP=['','ЦАП','разность токов','усилитель канала','ключи пределов','ключи линии','повторитель','измеритель тока'],SOLO={U101:'преобразователь 1,1 В',U102:'преобразователь 1,8 В',U103:'стабилизатор 2,5 В',U104:'стабилизатор 2,8 В',U105:'стабилизатор 3,3 В',U106:'стабилизатор +15 В',U107:'стабилизатор −15 В',U201:'ПЛИС',U202:'флеш',U219:'память калибровки',U301:'точный АЦП',U302:'точный АЦП',U401:'АЦП осциллографа',U501:'АЦП осциллографа',U402:'усилитель опоры',U502:'усилитель опоры',J101:'слот',J201:'программатор',Y201:'генератор 25 МГц',D201:'светодиод',D202:'светодиод'};
const role=r=>{if(SOLO[r])return SOLO[r];const [,a,b]=r.match(/^([A-Z]+)(\d+)/),k=+b;return a==='U'?k>=700?CHIP[k%100]:k<300?'регистр':'вход осциллографа':{D:'диод',FB:'бусина',L:'дроссель'}[a]||partVal(r).replace('4 × ','')};
function metal(N){const C=B.copper,L=C.layers.length-1,s=[0,0,0],one=[];let v=0;const a=new Set(),o=[],pl=new Set();for(const i of N){const n=B.nets[i];let q=0;for(const k in C.length[n]||{}){s[+k===0?0:+k===L?2:1]+=C.length[n][k];q+=C.length[n][k]}one.push(q);v+=(C.vias[n]||[]).length;for(const x of C.areas[n]||[])a.add(x[0]);for(const x of C.planes[n]||[])pl.add(x)}
  const all=s[0]+s[1]+s[2],lo=Math.min(...one),hi=Math.max(...one);if(pl.size)o.push(`Сплошные слои ${[...pl].map(k=>C.layers[k].replace('.Cu','')).join(' и ')} во всю плату.`);if(a.size)o.push(`Сплошная медь: ${[...a].sort((x,y)=>x-y).map(k=>LAY(k).replace('внутри, ','')).join(', ')}.`);
  if(all)o.push((N.length>1?`${N.length} ${plural(N.length,'провод','провода','проводов')} по ${mmT(lo)===mmT(hi)?mmT(hi):`${mmT(lo)}–${mmT(hi)}`} мм: `:`Дорожки ${mmT(all)} мм: `)+[['спереди',s[0]],['внутри',s[1]],['сзади',s[2]]].filter(q=>q[1]>=.5||q[1]===all).map(q=>N.length>1?q[0]:`${q[0]} ${mmT(q[1])}`).join(', ')+'.');
  o.push(v?`${v} ${plural(v,'переход','перехода','переходов')} между слоями.`:'Переходов между слоями нет.');return o.join(' ')}
const btn=(r)=>`<button type="button" class="pt" data-p="${r}">${r}</button>`,netBtn=i=>`<button type="button" data-n="${i}">${esc(nick(i))}</button>`,more=(L,s)=>L.length>s+1?L.slice(0,s).join(' ')+` <button type="button" class="more" data-more="${esc(L.slice(s).join(' '))}">ещё ${L.length-s}</button>`:L.join(' ');
const pinsT=(r,q)=>r==='J101'?plural(q.length,'контакт','контакты','контакты')+' '+(q.length>8?q.slice(0,7).join(', ')+` и ещё ${q.length-7}`:q.join(', ')):(q.length>1?'выводы ':'вывод ')+(q.length>6?q.slice(0,5).join(', ')+` и ещё ${q.length-5}`:q.join(', '));
/* the net behind a part that stands in the way of the wire */
const beyond=(r,p)=>{const Q=B.pins[B.ref.get(r)];return /^RN/.test(r)?Q.find(q=>+q[0]===9-+p)?.[1]:Q.length===2?Q.find(q=>q[0]!==p)?.[1]:undefined};
const next=(r,p)=>{const o=beyond(r,p);return o===undefined?'':B.nets[o]==='GND'?' <span>→ земля</span>':` <span>→ ${netBtn(o)}</span>`};
function split(P){const M=new Map();for(const q of P){const r=refOf(q);(M.get(r)||M.set(r,[]).get(r)).push(q.slice(r.length+1))}return M}
function who(P,on){const G=new Map();for(const [r,p] of split(P)){const k=role(r);(G.get(k)||G.set(k,[]).get(k)).push([r,p])}
  return '<ul>'+[...G].map(([k,L])=>L.length===1?`<li>${btn(L[0][0])} ${esc(k)}, ${pinsT(...L[0])}${on&&L[0][1].length===1?next(L[0][0],L[0][1][0]):''}</li>`:`<li data-ps="${L.map(q=>q[0]).join(' ')}">${more(L.map(q=>btn(q[0])),L.length>4?1:4)} ${esc(k)}, ${L.length}\u00a0шт.</li>`).join('')+'</ul>'}
const pinsOf=n=>(B.copper.pads[B.nets[n]]||[]).map(p=>B.copper.parts[p[0]][0]+'.'+p[1]);
function sides(N){const S=uniq(N.flatMap(n=>B.ends[n][0])),R=uniq(N.flatMap(n=>B.ends[n][1])).filter(q=>!S.includes(q)),H=uniq(N.flatMap(pinsOf)).filter(q=>!S.includes(q)&&!R.includes(q));return [S,R,H]}
/* a step in words: source, what goes there, receivers, small parts at the wire, copper */
function card(N,x){const [S,R,H]=sides(N),gnd=N.length===1&&B.nets[N[0]]==='GND';
  return `<dl class="wd">${S.length?`<dt>Откуда</dt><dd>${who(S)}</dd>`:''}<dt>Что идёт</dt><dd>${x[0]}</dd><dt>Куда</dt><dd><p>${x[1]}</p>${R.length?who(R,1):''}</dd>${H.length&&!gnd?`<dt>Рядом</dt><dd>${who(H,1)}</dd>`:''}${N.length>1?`<dt>Провода</dt><dd class="ws2">${more(N.map(netBtn),6)}</dd>`:''}<dt>На плате</dt><dd>${metal(N)}</dd></dl>`}
const words=n=>{const [w,i,c]=B.steps[n][0],[,,X,px]=B.walks[w][i];return X[parseInt(px[c],16)]};
/* rows with an explanation of every part, for one net */
function rowsOf(i,P){const M=split(P),refs=[...M.keys()].sort((a,b)=>rank(a)-rank(b)||a.length-b.length||(a<b?-1:1)),G=new Map(),pack=refs.length>14;
  for(const r of refs){const p=D.parts[r],k=pack?`${p?.[0]}|${rank(r)}|${partVal(r)}`:r;(G.get(k)||G.set(k,[]).get(k)).push(r)}
  return '<ul>'+[...G.values()].map(R=>{const r=R[0],p=D.parts[r],what=p?D.groups[p[0]][2]:'',q=M.get(r);return `<li${R.length>1?` data-ps="${R.join(' ')}"`:''}>${more(R.map(r=>btn(r)),3)} <em>${esc(role(r))}, ${R.length===1?pinsT(r,q):`${R.length}\u00a0шт.`}</em>${R.length===1&&q.length===1?next(r,q[0]):''}${what?`<small>${esc(what)}</small>`:''}</li>`}).join('')+'</ul>'}
const trips=n=>B.steps[n].map(([w,i,c])=>`<a href="#w-${w}" data-walk="${w}" data-i="${i}" data-c="${c}">${TOUR[w][0]}, шаг ${i+1}</a>`).join(', ');
const rowOf=(at,a,b='',c='')=>`<button type="button" class="row${c}" ${at}><b>${a}</b>${b?`<small>${b}</small>`:''}</button>`,plain=t=>t.replace(/<[^>]+>/g,''),first=t=>{const m=plain(t).match(/^.*?[а-яё)\d%][.:](?=\s|$)/);return (m?m[0]:plain(t)).replace(/[.:]$/,'')};
const wires=n=>`${n} ${plural(n,'провод','провода','проводов')}`,details=n=>`${n} ${plural(n,'деталь','детали','деталей')}`,isGnd=n=>B.nets[n]==='GND';
/* from whom to whom, in a few words */
const few=L=>{const u=uniq(L.map(refOf)).sort((a,b)=>rank(a)-rank(b)||a.length-b.length||(a<b?-1:1));return u.length?u[0]+(u.length>1?` и ещё ${u.length-1}`:''):''};
const flow=n=>{if(isGnd(n))return 'ноль, от него отсчитываются все напряжения';const [S,R,H]=sides([n]);return S.length?`${few(S)} → ${few(R.length?R:H)||'никуда'}`:few(H)};
/* one line about a choice: [name, what it is] */
function brief(s){const P=s.parts||[],N=s.nets||[];
  if(s.block>=0||s.zone>=0&&!P.length){const b=B.map.blocks[s.block??s.zone];return [b[1],b[2]]}
  if(P.length===1){const r=refAt(P[0]),v=partVal(r),k=B.blockOf[P[0]],c=chanOf(r);const Q=B.pins[P[0]],two=Q.length===2?Q.map(q=>nick(q[1]).replace(`, канал ${c}`,'')).join(' — '):s.pin&&/вывод/.test(s.pin)?`${s.pin.replace(/^.*?, /,'')}: земля`:'';return [r,`${role(r)}${v&&v!==role(r)?`, ${v}`:''}${two?` · ${two}`:k>=0?` · ${B.map.blocks[k][1]}`:''}${c>=0?`, канал ${c}`:''}`]}
  if(P.length)return [s.title||details(P.length),s.title?details(P.length):P.slice(0,5).map(refAt).join(', ')+(P.length>5?'…':'')];
  if(N.length===1)return [nick(N[0]),(s.pin?s.pin+' · ':'')+flow(N[0])];
  return N.length?[s.title||wires(N.length),N.slice(0,4).map(nick).join(', ')+(N.length>4?'…':'')]:['','']}

/* ---- where to measure: the largest part between the wire and the ground, otherwise the largest pad of the wire and the nearest ground ---- */
function probe(n){const C=B.copper,area=p=>p[4]*p[5],g=B.at.get('GND'),Q=(C.pads[B.nets[n]]||[]).filter(p=>refAt(p[0])!=='J101').sort((a,b)=>area(b)-area(a)||C.parts[a[0]][1]-C.parts[b[0]][1]),other=p=>{const q=B.pins[p[0]];return q.length===2?q.find(x=>x[0]!==p[1]):null};
  const c=Q.find(p=>area(p)>1500&&other(p)?.[1]===g);if(c)return {part:c[0],pin:c[1],gnd:c[0],gpin:other(c)[0],back:C.parts[c[0]][1]};if(!Q.length)return null;
  const p=Q[0],G=(C.pads.GND||[]).filter(q=>q[8]===p[8]&&area(q)>2500&&B.pins[q[0]].length<9).sort((a,b)=>Math.hypot(a[2]-p[2],a[3]-p[3])-Math.hypot(b[2]-p[2],b[3]-p[3]))[0];return {part:p[0],pin:p[1],gnd:G?.[0],gpin:G?.[1],back:C.parts[p[0]][1]}}
const probeT=n=>{const p=probe(n);return p?`<p class="prb">Мерить: ${btn(refAt(p.part))}, вывод ${p.pin}${p.gnd===undefined?'':p.gnd===p.part?`, земля — вывод ${p.gpin} той же детали`:`, земля — ${btn(refAt(p.gnd))}, вывод ${p.gpin}`}. ${p.back?'Обратная':'Лицевая'} сторона.</p>`:''};
/* parts that stand between the wire and the ground: a short is one of them */
const toGround=n=>uniq((B.copper.pads[B.nets[n]]||[]).map(p=>p[0])).filter(i=>B.pins[i].length===2&&B.pins[i].some(q=>isGnd(q[1]))&&/^[CD]/.test(refAt(i))).sort((a,b)=>size(b)-size(a)).map(refAt);

/* ---- the way of a wire through the parts that stand in it ---- */
const serial=r=>/^(R|RN|FB|L|C)\d/.test(r),stop=n=>n===undefined||isGnd(n)||B.rail.has(n);
function chain(n){const up=[],down=[],seen=new Set([n]);let m=n;
  for(let i=0;i<6;i++){const S=B.ends[m][0],r=S.length&&refOf(S[0]);if(!r||!serial(r)||S.some(q=>refOf(q)!==r))break;const o=beyond(r,S[0].slice(r.length+1));if(stop(o)||seen.has(o))break;seen.add(o);up.unshift([o,r]);m=o}
  m=n;for(let i=0;i<6;i++){const L=[];for(const q of uniq(pinsOf(m))){const r=refOf(q);if(!serial(r))continue;const o=beyond(r,q.slice(r.length+1));if(!stop(o)&&!seen.has(o)&&B.ends[o][0].length&&B.ends[o][0].every(x=>refOf(x)===r))L.push([o,r])}if(L.length!==1)break;seen.add(L[0][0]);down.push(L[0]);m=L[0][0]}
  return [up,down]}
const HERE='<b class="now">здесь</b>',ARR='<i>→</i>';
function pathT(n){const k=B.rail.get(n);if(isGnd(n))return '';
  if(k!==undefined){const R=B.rails,L=[];for(let i=k;i>=0;i=R[i][6])L.unshift(i);const kids=R.map((r,i)=>i).filter(i=>R[i][6]===k);
    return `<p class="path">${L.map(i=>`${btn(R[i][4])}${ARR}${i===k?HERE:netBtn(R[i][0])}`).join(ARR)}${kids.length===1?`${ARR}${btn(R[kids[0]][4])}${ARR}${netBtn(R[kids[0]][0])}`:''}</p>${kids.length>1?`<p class="path">Дальше отсюда: ${kids.map(i=>`${btn(R[i][4])}${ARR}${netBtn(R[i][0])}`).join('<i>·</i>')}</p>`:''}`}
  const [up,down]=chain(n);if(!up.length&&!down.length)return '';const a=up.length?up[0][0]:n,z=down.length?down.at(-1)[0]:n,S=uniq(B.ends[a][0].map(refOf)),T=uniq(B.ends[z][1].map(refOf)).filter(r=>!serial(r)),all=[...up.map(q=>q[0]),n,...down.map(q=>q[0])];
  return `<p class="path">${S.length?btn(S[0])+ARR:''}${up.map(([o,r])=>netBtn(o)+ARR+btn(r)+ARR).join('')}${HERE}${down.map(([o,r])=>ARR+btn(r)+ARR+netBtn(o)).join('')}${T.length?ARR+more(T.map(r=>btn(r)),2):''} <button type="button" data-all="${all}">Подсветить весь путь</button></p>`}
/* a supply that is missing: what to look at, in order */
function lostT(n){const k=B.rail.get(n);if(k===undefined)return '';const [,,volt,,part,kind,up,front,feed,points]=B.rails[k],P=up>=0&&B.rails[up],short=toGround(n),L=[],pin=front.length>1?`выводы ${front.slice(0,3).join(', ')}`:`вывод ${front[0]}`;
  if(kind==='slot')L.push(`Питание приходит с карты питания через слот ${btn('J101')}, контакты ${feed.map(q=>q.split('.')[1]).join(', ')}. Пусто уже здесь — дело в карте питания или в контакте слота.`);
  else L.push(`Вход ${btn(part)}, ${pin}: там ${netBtn(P[0])}, должно быть ${P[2]}. Нет — ищите там.`);
  for(const [m,v,t] of points)L.push(`${netBtn(m)}: ${t}, должно быть ${v}.`);
  if(kind==='bead')L.push(`До бусины есть, после неё пусто — ${btn(part)} не пропаяна или в обрыве.`);
  if(kind==='ldo'||kind==='buck')L.push(`Вход${points.length?' и эти точки':''} в порядке, а выхода нет — замыкание дальше по цепи, ${kind==='buck'?`дроссель ${btn(refOf(feed[0]))} `:''}или сама ${btn(part)}.`);
  if(short.length)L.push(`Замыкание: снимите питание и измерьте сопротивление на землю. Почти ноль — смотрите то, что стоит между этой цепью и землёй: ${more(short.map(r=>btn(r)),5)}.`);
  return `<h5>Если здесь пусто</h5><ol>${L.map(t=>`<li>${t}</li>`).join('')}</ol>`}

/* ---- pages. An item: {k:'home'|'block'|'link'|'roles'|'role'|'group'|'part'|'rails'|'net'|'step', ...} ---- */
const PAGE={
  home:()=>({t:'Карта AFE',m:'версия 1.0.0',h:`<p>Карта с 16 одинаковыми каналами. Каждый держит на линии кроссбара заданное напряжение и одновременно измеряет ток, который в неё течёт.</p>
<p>Команда приходит из слота в ПЛИС. ПЛИС превращает её в код, ЦАП — в напряжение, усилитель ставит это напряжение на линию. Ток линии идёт через резистор известной величины, два вида АЦП измеряют на нём напряжение, и числа уходят обратно в слот.</p>
<dl class="fx"><div><dt>16 каналов</dt><dd>каналы 0–7 на обратной стороне, 8–15 на лицевой</dd></div><div><dt>±2,5 В</dt><dd>рабочее напряжение линии</dd></div><div><dt>5 нА … 5 мА</dt><dd>четыре предела тока</dd></div><div><dt>5,6 Гбит/с</dt><dd>выход данных</dd></div><div><dt>6,6 Вт</dt><dd>обычно, до 11,2 Вт</dd></div></dl>
<h5>Как пользоваться</h5><ul class="how"><li><b>Наведите мышь</b> на блок, деталь или провод — он загорится на всех рисунках${KC?' и на самой плате':''}.</li><li><b>Нажмите</b> — останется гореть. Ctrl — добавить ещё. Рисунки при этом стоят на месте.</li><li><b>Нажмите дважды</b> или «Показать» — ${KC?'плата перейдёт':'рисунки перейдут'} к этому месту.</li><li><b>«Подробнее»</b> — что это, выводы и цепи. Стрелка «←» вернёт ровно туда, где вы были.</li></ul>`}),
  block:({b})=>{const [id,t,what,sec]=B.map.blocks[b],M=B.map.links.map((l,i)=>[l,i]),inn=M.filter(([l])=>l[1]===b),out=M.filter(([l])=>l[0]===b),P=B.map.blocks[b][5],ch=P.filter(p=>chanOf(refAt(p))>=0),name=i=>esc(B.map.blocks[i][1]);
    const row=([l,i],o)=>rowOf(`data-l="${i}"`,`${o?'→':'←'} ${name(o?l[1]:l[0])}`,`${wires(l[5].length)}. ${esc(l[2])}`),sig=L=>L.filter(([l])=>l[2]),feed=uniq(inn.filter(([l])=>!l[2]).flatMap(([l])=>l[5])),gives=out.filter(([l])=>!l[2]);
    const G=new Map();for(const p of P){const r=refAt(p),c=chanOf(r);if(c>=0&&c!==A.ch&&ch.length)continue;const g=D.parts[r]?.[0];(G.get(g)||G.set(g,[]).get(g)).push(r)}
    const step=inn.concat(out).find(([l])=>l[3]&&l[2])?.[0],line=id==='line';
    return {t,m:line?'16 контактов слота':details(P.length)+(ch.length?', одинаково во всех каналах':''),h:`<p>${esc(what)}</p><p class="acts"><button type="button" data-v2="sheet">На схеме</button>${step?`<a href="#w-${step[3]}" data-walk="${step[3]}" data-i="${step[4]}">Разобрать по шагам</a>`:''}<a href="#${sec}">Прочитать подробно</a></p>
${sig(inn).length?`<h5>Приходит</h5>${sig(inn).map(q=>row(q,0)).join('')}`:''}${sig(out).length?`<h5>Уходит</h5>${sig(out).map(q=>row(q,1)).join('')}`:''}
${feed.length?`<h5>Питается от</h5><p class="ws2">${feed.map(netBtn).join(' ')}</p>`:''}${gives.length?`<h5>Питает</h5>${gives.map(([l])=>`<p class="ws2">${name(l[1])}: ${l[5].map(netBtn).join(' ')}</p>`).join('')}`:''}
${line?'':`<h5>Из чего состоит${ch.length&&ch.length===P.length?`, канал ${A.ch}`:''}</h5><ul>${[...G].sort((x,y)=>rank(x[1][0])-rank(y[1][0])).map(([g,R])=>`<li${R.length>1?` data-ps="${R.join(' ')}"`:''}>${more(R.map(r=>btn(r)),4)} <em>${esc(role(R[0]))}</em><small>${esc(D.groups[g]?.[2]||'')}</small></li>`).join('')}</ul>`}`}},
  link:({l})=>{const [a,b,what,w,i,N]=B.map.links[l];return {t:`${B.map.blocks[a][1]} → ${B.map.blocks[b][1]}`,m:wires(N.length),h:`<p>${esc(what||'Питание.')}</p><p class="acts"><a href="#w-${w}" data-walk="${w}" data-i="${i}">Разобрать по шагам</a></p><h5>Провода</h5><p class="ws2">${more(N.map(netBtn),40)}</p><h5>Блоки</h5>${[a,b].map(k=>rowOf(`data-b="${k}"`,esc(B.map.blocks[k][1]),esc(B.map.blocks[k][2]))).join('')}`}},
  roles:()=>{const top=Math.max(...D.roles.map(r=>rolePn(r).length));return {t:'Зачем столько деталей',m:`${B.copper.parts.length} штук`,h:`<p>У всех мелких деталей одна из шестнадцати работ. Наведите мышь на строку, и все такие детали загорятся на плате.</p>${D.roles.map((r,i)=>[r,i,rolePn(r).length]).sort((a,b)=>b[2]-a[2]).map(([r,i,n])=>`<button type="button" class="row bar" data-r="${i}" style="--w:${(n/top*100).toFixed(1)}%"><b>${esc(r[0])}</b><i></i><strong>${n}</strong><small>${esc(plain(r[1]))}</small></button>`).join('')}`}},
  role:({r})=>{const [t,what,G]=D.roles[r];return {t,m:details(rolePn(D.roles[r]).length),h:`<p>${what}</p><h5>Где стоят</h5>${G.map(g=>rowOf(`data-g="${g}"`,esc(D.groups[g][4]),esc(D.groups[g][2]))).join('')}`}},
  group:({g})=>{const G=D.groups[g],R=groupRefs(g),v=D.values[D.parts[R[0]][1]];if(R.length===1)return PAGE.part({p:B.ref.get(R[0])});const k=B.blockOf[B.ref.get(R[0])];
    return {t:G[4],m:`${esc(v[0])}, ${esc(v[1])} · ${details(R.length)}`,h:`<p>${esc(G[2])}</p><p>${esc(G[3])}</p><h5>Все такие</h5><p class="ws2">${more(R.map(r=>btn(r)),64)}</p>${k>=0?`<h5>Блок</h5>${rowOf(`data-b="${k}"`,esc(B.map.blocks[k][1]),esc(B.map.blocks[k][2]))}`:''}<p class="acts"><a href="#${G[0]}">Раздел «${esc(G[1])}»</a></p>`}},
  part:({p})=>{const r=refAt(p),d=D.parts[r],G=d&&D.groups[d[0]],V=d&&D.values[d[1]],M=new Map(),c=chanOf(r),k=B.blockOf[p],R=d?groupRefs(d[0]):[];for(const q of B.pins[p])(M.get(q[1])||M.set(q[1],[]).get(q[1])).push(q[0]);
    const side=(n,P)=>B.ends[n][0].some(q=>P.includes(q))?0:B.ends[n][1].some(q=>P.includes(q))?1:2,L=[...M].map(([n,q])=>[n,q,side(n,q.map(x=>r+'.'+x))]).sort((a,b)=>pinsOf(a[0]).length-pinsOf(b[0]).length),to=(n,s)=>{if(isGnd(n))return '';const E=B.ends[n],Q=(s===0?E[1]:s===1?E[0]:pinsOf(n)).filter(q=>refOf(q)!==r);return Q.length?` <span>${s===1?'←':'→'} ${esc(few(Q))}</span>`:''};
    return {t:r,m:`${esc(V?.[0]||'')}${V?.[1]?', '+esc(V[1]):''} · ${B.copper.on[p]===3?'обе стороны':B.copper.parts[p][1]?'обратная сторона':'лицевая сторона'}${c>=0?`, канал ${c}`:''}`,h:`${G?`<p>${esc(G[2])}</p><p>${esc(G[3])}</p>`:''}
${[[1,'Приходит'],[0,'Уходит'],[2,'Ещё подключено']].map(([s,t])=>{const Q=L.filter(q=>q[2]===s);return Q.length?`<h5>${t}</h5><ul>${Q.map(([n,q])=>`<li>${netBtn(n)} <em>${pinsT(r,q)}</em>${to(n,s)}</li>`).join('')}</ul>`:''}).join('')}
${k>=0?`<h5>Блок</h5>${rowOf(`data-b="${k}"`,esc(B.map.blocks[k][1]),esc(B.map.blocks[k][2]))}`:''}${R.length>1?`<h5>Та же работа</h5><p class="ws2" data-ps="${R.join(' ')}">${more(R.filter(x=>x!==r).map(x=>btn(x)),15)}</p>`:''}${G?`<p class="acts"><a href="#${G[0]}">Раздел «${esc(G[1])}»</a></p>`:''}`}},
  rails:()=>({t:'Все питания',m:'что должно быть и где мерить',h:`<p>Идите сверху вниз и остановитесь на первой пустой строке: всё, что под ней сдвинуто вправо, питается от неё.</p><div class="rt">${B.rails.map(([n,d,volt])=>{const p=probe(n);return `<button type="button" class="row" data-n="${n}" style="--d:${d}"><b>${esc(nick(n))}</b><i>${volt}</i><span>${p?`${refAt(p.part)}, вывод ${p.pin}`:''}</span></button>`}).join('')}</div><p><small>Напряжения взяты из расчёта схемы. Плату ещё не собирали, измеренных чисел пока нет.</small></p>`}),
  net:({n,title,what})=>{if(n.length>1){const [S]=sides(n),R=sides(n)[1];return {t:title||wires(n.length),m:title?wires(n.length):'',h:`${what?`<p>${what}</p>`:''}<h5>Провода</h5><p class="ws2">${more(n.map(netBtn),40)}</p>${S.length?`<h5>Откуда</h5>${who(S)}`:''}${R.length?`<h5>Куда</h5>${who(R,1)}`:''}<h5>На плате</h5><p>${metal(n)}</p><p>По шагам: ${uniq(n.flatMap(i=>trips(i).split(', <').map((t,j)=>j?'<'+t:t))).slice(0,4).join(', ')}.</p>`}}
    const i=n[0],[S,R,H]=sides([i]),x=words(i),k=B.rail.get(i),r=k===undefined?null:B.rails[k],raw=B.nets[i].split('/').pop(),t=nick(i),lv=r&&`<div class="lv"><b>${r[2]}</b><span>должно быть здесь${r[3]?`<br>ток ${r[3]}`:''}</span></div>`;
    return {t,m:raw!==t?`в KiCad: ${esc(raw)}`:'',h:`${lv||''}<p>${x[0]}</p>${isGnd(i)?'':probeT(i)}${pathT(i)}${lostT(i)}<div class="cols">${[[S,'Откуда'],[R,'Куда'],[H,S.length?'На самой цепи':'Кто подключён']].map(([L,h])=>L.length?`<div><h5>${h}</h5>${rowsOf(i,L)}</div>`:'').join('')}</div><h5>Дальше</h5><p>${x[1]}</p><h5>На плате</h5><p>${metal([i])}</p><p>По шагам: ${trips(i)}.</p>`}},
  step:({w,i,c})=>{const S=B.walks[w],[U,pu,X,px,t]=S[i],N=U[parseInt(pu[c],16)];return {t,m:`шаг ${i+1} из ${S.length}`,h:card(N,X[parseInt(px[c],16)])}}
};
const groupRefs=g=>{D.gr||=D.groups.map(()=>[]);if(!D.gr.full){D.gr.full=1;for(const r in D.parts)D.gr[D.parts[r][0]].push(r)}return D.gr[g]},rolePn=r=>r[3]||=r[2].flatMap(groupRefs).map(r=>B.ref.get(r)).filter(p=>p!==undefined),stepNets=({w,i,c})=>{const [U,pu]=B.walks[w][i];return U[parseInt(pu[c],16)]};
/* what an item lights: parts or wires */
function selOf(it){switch(it.k){case 'block':{const b=B.map.blocks[it.b];return b[0]==='line'?{nets:B.map.links.find(l=>l[1]===it.b&&l[2])[5],parts:[],title:b[1],zone:it.b}:{nets:[],parts:b[5],block:it.b,zone:it.b,title:b[1]}}case 'link':return {nets:B.map.links[it.l][5],parts:[],title:B.map.blocks[B.map.links[it.l][0]][1]+' → '+B.map.blocks[B.map.links[it.l][1]][1]};case 'role':return {nets:[],parts:rolePn(D.roles[it.r]),title:D.roles[it.r][0]};case 'group':return {nets:[],parts:groupRefs(it.g).map(r=>B.ref.get(r)),title:D.groups[it.g][4]};case 'part':return {nets:[],parts:[it.p]};case 'net':return {nets:it.n,parts:[],title:it.title,at:it.at};case 'step':return {nets:stepNets(it),parts:[],title:B.walks[it.w][it.i][4]}}return {nets:[],parts:[]}}
const tabOf=it=>({home:'board',block:'board',link:'board',roles:'parts',role:'parts',group:'parts',part:'parts',rails:'nets',net:'nets',step:'walk',page:'page'}[it.k]);
/* the page of what is lit */
const itemOf=s=>s.parts?.length===1?{k:'part',p:s.parts[0]}:s.nets?.length?{k:'net',n:s.nets,title:s.title}:null;
