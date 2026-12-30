/* The app: one window with tabs. What the mouse is over lights up on every picture, a click keeps it lit, a row of a list opens its page,
   a double click or «Показать» goes there, «Назад» returns to the exact place. Nothing else moves the pictures. */
const APP=$('app'),TABS=['board','parts','nets','walk'],A={tab:'',ch:0,hist:[],marks:[],hov:null,T:{}},html=document.documentElement,body=document.body;
let W=null;
const store={get:(k,d)=>{try{return JSON.parse(localStorage.getItem('afe.'+k))??d}catch{return d}},set:(k,v)=>{try{localStorage.setItem('afe.'+k,JSON.stringify(v))}catch{}}};
for(const t of TABS)A.T[t]={list:APP.querySelector(`.tl[data-t=${t}]`),open:APP.querySelector(`.to[data-t=${t}]`),view:t==='board'?'board':'sheet',item:{k:{board:'home',parts:'roles',nets:'rails',walk:'step'}[t],w:Object.keys(TOUR)[0],i:0,c:0},marks:[]};
const T=()=>A.T[A.tab],as=v=>[v.x,v.y,v.k,v.want],pics=()=>({sheet:W.sheet,S:as(W.S),P:as(W.F[0])});

/* ---- the lists ---- */
const chanPick=()=>`<label class="chs">Канал <select data-ch aria-label="Канал">${Array.from({length:16},(_,i)=>`<option${i===A.ch?' selected':''}>${i}</option>`).join('')}</select></label>`,short=n=>nick(n).replace(/, канал \d+$/,'');
/* the wires of a step as rows: pairs together, long buses as one row */
function netRows(w,i,seen){const S=B.walks[w][i],N=stepNets({w,i,c:A.ch}).filter(n=>!B.rail.has(n)&&!isGnd(n)),M=new Map();for(const n of N){const a=B.nets[n].split('/').pop(),k=/^(Net-|FAST|I_SLOW|LINE)/.test(a)?a.replace(/([(-])([+-])\)$/,'$1)'):a.replace(/_[PN]$/,'');(M.get(k)||M.set(k,[]).get(k)).push(n)}
  let G=[...M.values()];if(G.length>4)G=[N];return G.filter(L=>L.length&&!seen.has(L.join())&&seen.add(L.join())).map(L=>rowOf(`data-n="${L}"${L.length>1?` data-t="${esc(G.length>1?short(L[0]).replace(/_[PN]$|, (вход|выход)?.*$/,''):S[4])}"`:''}`,L.length>1?(G.length>1?esc(short(L[0]).replace(/_[PN]$/,''))+', пара':esc(S[4])):esc(short(L[0])),L.length>2&&G.length===1?wires(L.length):esc(S[4]))).join('')}
const LIST={
  board:()=>rowOf('data-k="home"','Вся карта','обе стороны, все блоки')+ZONES.map(([t,L],z)=>`<h4><i style="background:var(--z${z})"></i>${t}</h4>${L.map(id=>{const i=B.block.get(id),b=B.map.blocks[i];return rowOf(`data-b="${i}"`,esc(b[1]),esc(b[2]))}).join('')}`).join(''),
  parts:()=>{let h=rowOf('data-k="roles"','Зачем столько деталей','шестнадцать работ на 1325 деталей'),last='';D.groups.forEach((g,i)=>{if(g[5]!==last)h+=`<h4>${esc(last=g[5])}</h4>`;h+=rowOf(`data-g="${i}"`,esc(g[4]),esc(first(g[2])))});return h},
  nets:()=>{const seen=new Set(),rail=rowOf('data-k="rails"','Все питания','что должно быть и где мерить')+'<h4>Питание</h4>'+B.rails.map(([n,d,v])=>`<button type="button" class="row" data-n="${n}" style="--d:${d}"><b>${esc(nick(n))}</b></button>`).join('')+rowOf(`data-n="${B.at.get('GND')}"`,'Земля','ноль, общий для всех');
    return chanPick()+rail+Object.keys(TOUR).sort((a,b)=>(b==='out')-(a==='out')).map(w=>{const h=B.walks[w].map((_,i)=>netRows(w,i,seen)).join('');return h?`<h4>${w==='power'?'Стабилизаторы':w==='out'?'Обмен со слотом':esc(TOUR[w][0])}${TOUR[w][2]?`, канал ${A.ch}`:''}</h4>${h}`:''}).join('')},
  walk:()=>{const {w}=A.T.walk.item;let g='';return `<label class="chs"><select data-w aria-label="Проход">${Object.entries(TOUR).map(([k,t],i)=>`<option value="${k}"${k===w?' selected':''}>${i+1}. ${esc(t[0])}</option>`).join('')}</select>${TOUR[w][2]?chanPick():''}</label>`+B.walks[w].map((s,i)=>`${s[5]!==g&&(g=s[5])?`<h4>${esc(g)}</h4>`:''}<div class="stp"><button type="button" class="row st" data-walk="${w}" data-i="${i}"><i>${i+1}</i><b>${s[4]}</b>${s[6]?.l?`<small>${s[6].l}</small>`:''}</button>${(s[6]?.k||[]).map((q,j)=>`<button type="button" class="row st sb" data-walk="${w}" data-i="${i}" data-j="${j}"><i>${i+1}.${j+1}</i><b>${esc(q[0])}</b></button>`).join('')}</div>`).join('')}
};
function fill(t,anew){const x=A.T[t],key=t==='nets'?A.ch:t==='walk'?x.item.w+A.ch:1;if(!anew&&x.key===key)return;const y=x.key===undefined?0:x.list.scrollTop;x.key=key;x.list.innerHTML=LIST[t]();x.list.scrollTop=y}

/* ---- tabs, pages, the way back ---- */
function setView(v){const x=T();if(x)x.view=v;const tall=APP.classList.contains('tall'),w=!tall&&v==='board'?'map':v,big=!tall||w==='board';APP.dataset.view=w;for(const b of $$('#vw button'))b.setAttribute('aria-pressed',b.dataset.v===w);if(W)for(const q of W.F)if(!!q.still===big){q.still=!big;q.fit(q.all)}arrange();for(const q of W?[W.S,W.F[0]]:[])zoomed(q)}
/* leave a tab as it is and come to another */
function enter(t){const x=T();if(x&&W&&A.tab!==t){x.pic=pics();x.marks=A.marks}if(A.tab==='page')A.y=scrollY;const was=A.tab;A.tab=t;APP.dataset.tab=t;body.classList.toggle('art',t==='page');for(const b of $$('#tabs button')){const on=b.dataset.t===t;b.setAttribute('aria-selected',on)}for(const k of TABS){A.T[k].list.hidden=A.T[k].open.hidden=k!==t}
  over(null);if(t==='page'){dock(false);A.marks=[];W?.tag([]);if(was)scrollTo({top:A.y||0,behavior:'instant'});tell();KC?.show(W,'');return}
  fill(t);setView(A.T[t].view)}
/* the page of an item and its place on the pictures. o: at - exactly these pictures, dom - exactly this text, go - bring it to the middle */
function show(it,o={}){if(it.k==='step'&&TOUR[it.w][2]&&it.c>=0||it.k==='step'&&B.walks[it.w]?.[it.i]?.[6]?.c&&it.c>=0)A.ch=it.c;const x=T(),p=o.dom?null:PAGE[it.k](it);x.item=it;x.marks=A.marks=[];if(o.dom)x.open.replaceChildren(...o.dom);else{x.open.innerHTML=`<h2>${esc(p.t)}</h2>${p.m?`<p class="sub">${p.m}</p>`:''}${p.h}`;x.open.scrollTop=0}
  if(A.tab==='walk')fill('walk');const cur=rowFor(x.list,it);for(const r of $$('[aria-current]',x.list))r.removeAttribute('aria-current');if(cur){cur.setAttribute('aria-current','true');if(!o.at){const P=cur.closest('.stp'),q=P&&cur===P.firstElementChild&&P.children[1];if(q){/* a step with its first part under it */const a=x.list.getBoundingClientRect(),hd=x.list.querySelector('.chs')?.offsetHeight||0,b=P.getBoundingClientRect(),e=P.children[Math.min(P.children.length-1,2)].getBoundingClientRect();if(b.top<a.top+hd||e.bottom>a.bottom-4){const pr=P.previousElementSibling,tp=pr&&!pr.matches('.stp,.chs')&&pr.offsetHeight<60?pr.getBoundingClientRect().top:b.top;/* the name of the group of steps comes along whole */x.list.scrollTop+=tp-a.top-hd-6}}else inView(x.list,cur)}}
  const s=selOf(it),walk=it.k==='step';if(!s.at)s.nets=onward(s.nets);const opt=walk?{trail:trail(it),home:HOME[it.w]+'.kicad_sch',group:it.j>=0?groupOf(it):ownSup(it)?groupOf({...it,j:-1}):null,told:B.walks[it.w][it.i][6]?.m&&!ownSup(it)?groupOf({...it,j:-1}).map(refAt):null,near:nearOf(it)}:{};W.zones=A.tab==='board';
  if(s.parts.length||s.nets.length||W.sheet<0||o.at)W.show(s,{...opt,name:`Канал ${A.ch}`,...(o.at?{page:o.at.sheet>=0?o.at.sheet:undefined,at:o.at.S,board:o.at.P}:{}),go:o.go==='fit'});else{const P=B.book.pages,k=it.k==='rails'?P.findIndex(p=>p[1]==='power.kicad_sch'):it.k==='roles'&&!W.S.shown?P.findIndex(p=>p[0]===`Канал ${A.ch}`):W.sheet;W.show(s,W.S.shown&&k===W.sheet?{page:k,at:as(W.S)}:{page:k})}
  WAY.open(walk?it:null);if(o.go==='centre')W.reach(s);if(walk&&!o.at)W.kick(2600);mapLit(it);walkBar();KC?.show(W,o.go||(o.at?'':walk?'fit':'look'));tell()}
function inView(box,el){const hd=el.matches('.sb')?el.closest('.stp')?.firstElementChild.offsetHeight||0:0,a=box.getBoundingClientRect(),b=el.getBoundingClientRect(),top=a.top+(box.querySelector('.chs')?.offsetHeight||0)+hd;if(b.top<top+4)box.scrollTop+=b.top-top-(hd?8:40);else if(b.bottom>a.bottom-4)box.scrollTop+=b.bottom-a.bottom+40}
const rowFor=(box,it)=>{const q={home:'[data-k=home]',roles:'[data-k=roles]',rails:'[data-k=rails]',block:`[data-b="${it.b}"]`,group:`[data-g="${it.g}"]`,part:`[data-g="${it.k==='part'?D.parts[refAt(it.p)]?.[0]:''}"]`,net:`[data-n="${it.n}"]`,step:`[data-i="${it.i}"]${it.j>=0?`[data-j="${it.j}"]`:':not([data-j])'}`}[it.k];return q&&box.querySelector('.row'+q)};
function remember(){const x=T();if(A.tab==='page')A.hist.push({tab:'page',y:scrollY});else if(x?.item&&W)A.hist.push({tab:A.tab,item:x.item,view:x.view,sc:x.open.scrollTop,ls:x.list.scrollTop,at:pics(),marks:A.marks,dom:[...x.open.childNodes],ch:A.ch});if(A.hist.length>60)A.hist.shift()}
function open(it,o={}){if(!it)return;remember();const t=tabOf(it);if(t!==A.tab)enter(t);if(o.view)setView(o.view);show(it,o)}
function back(){const h=A.hist.pop();if(!h)return;if(h.tab==='page'){A.y=h.y;if(A.tab!=='page')enter('page');else scrollTo({top:h.y,behavior:'instant'});tell();return}
  if(h.ch!==A.ch)A.ch=h.ch;if(h.tab!==A.tab)enter(h.tab);else fill(h.tab);setView(h.view);show(h.item,{at:h.at,dom:h.dom});T().open.scrollTop=h.sc;T().list.scrollTop=h.ls;if(h.marks.length)tag(h.marks)}
/* a click on a tab: everything there is as it was left */
function tab(t){if(t===A.tab)return;if(t==='page'){enter(t);return}const x=A.T[t];enter(t);const L=x.marks;if(x.pic){const y=x.open.scrollTop;show(x.item,{at:x.pic,dom:[...x.open.childNodes]});x.open.scrollTop=y;if(L.length)tag(L)}else show(x.item,{go:0})}
const trail=({w,i,c})=>{const S=B.walks[w],N=new Set(S.slice(0,i).filter(s=>s[5]===S[i][5]).flatMap(s=>s[0][parseInt(s[1][c],16)]));for(const n of stepNets({w,i,c}))N.delete(n);return N};
const HOME={power:'power',fpga:'fpga',regs:'channel',dac:'channel',amp:'channel',line:'channel','cur-m':'channel',precise:'precise_adc',scope:'scope_adc',out:'fpga'};
function setChan(c){A.ch=c;for(const t of ['nets','walk'])if(A.T[t].key!==undefined)fill(t);const x=T(),it=x?.item;if(!it)return;if(it.k==='step')show({...it,c});else if(it.k==='net'&&it.n.length===1){const s=B.steps[it.n[0]].find(s=>TOUR[s[0]][2]);if(s){const [U,pu]=B.walks[s[0]][s[1]],j=U[parseInt(pu[s[2]],16)].indexOf(it.n[0]);show({k:'net',n:[U[parseInt(pu[c],16)][j]]})}}else if(it.k==='block')show(it,{at:pics()})}

/* ---- marks: blue, the pictures stay ---- */
let tapK,tapT=0;
const same=(a,b)=>keyOf(a)===keyOf(b);
/* a part chosen on an open step or wire: its pins there, and the wires at them up to the next chip. whole = all of the part was asked for */
function focusOf(L){const m=L[0],N=W.sel.nets;if(W.zones||L.length!==1||!N.length)return null;const p=m.at?B.ref.get(refOf(m.at)):m.parts?.length===1?m.parts[0]:-1;if(p<0)return null;
  const r=refAt(p),Q=B.pins[p].filter(q=>N.includes(q[1])&&(!m.at||m.at===`${r}.${q[0]}`));if(!Q.length)return null;const own=uniq(Q.map(q=>q[1])),pow=own.every(powered);
  return {p,own,pow,few:B.pins[p].length<3,whole:!!m.whole,kind:m.kind||'',pins:new Set(Q.map(q=>`${r}.${q[0]}`)),nets:pow?own:uniq(own.flatMap(n=>{if(powered(n))return [n];const [u,d]=chain(n);return [...u.map(q=>q[0]),n,...d.map(q=>q[0])]}))}}
/* the switch in the line above the schematic: the pins of this step, or the whole part */
const SW=$('sw'),FL=$('flt'),KINDS=['питание','данные','такты','управление','земля'],KW={'питание':'Питание','данные':'Данные','такты':'Такты','управление':'Управление'};
function pinWord(F){const N=uniq(F.own);if(F.pow)return N.length>1&&uniq(N.map(n=>B.rails[B.rail.get(n)]?.[2]||'')).length>1?'Ножки питания':isGnd(N[0])?'Ножки земли':'Ножки '+B.rails[B.rail.get(N[0])][2];const K=uniq(B.pins[F.p].filter(q=>F.pins.has(`${refAt(F.p)}.${q[0]}`)&&!powered(q[1])).map(kindOf));return K.length===1?KW[K[0]]:'Ножки шага'}
function choices(){const m=A.marks[0],F=W?.foc,on=!!F&&!F.few&&!m.at&&B.pins[F.p].length>F.pins.size;SW.hidden=!on;if(on)SW.innerHTML=`<button type="button" data-whole="" aria-pressed="${!F.whole}" title="Только то, что относится к открытому">${esc(pinWord(F))} (${F.pins.size})</button><button type="button" data-whole="1" aria-pressed="${F.whole}" title="Вся схема детали и все её выводы">Вся деталь</button>`;
  const all=on&&F.whole;FL.hidden=!all;if(all){const n={};for(const q of B.pins[F.p])n[kindOf(q)]=(n[kindOf(q)]||0)+1;FL.innerHTML=`<b>${refAt(F.p)}</b>`+['',...KINDS.filter(k=>n[k])].map(k=>`<button type="button" data-kind="${k}" aria-pressed="${F.kind===k}">${k?k[0].toUpperCase()+k.slice(1):'Все'} <small>${k?n[k]:B.pins[F.p].length}</small></button>`).join('')}}
const goBack=m=>{if(m?.was)W.turn(m.was.sheet,{at:m.was.S})};
function whole(on){const m=A.marks[0];if(!m||!!m.whole===on)return;if(on){if(WAY.on)WAY.turn(false);const at=pics();tag([{...m,whole:true,was:at}]);const k=B.pinOn.get([...W.foc.pins][0]);if(k!==undefined){W.turn(k);W.unit()}}else{const {whole,was,kind,...q}=m;tag([q]);goBack(m)}}
SW.addEventListener('click',e=>{const b=e.target.closest('button');if(b)whole(!!b.dataset.whole)});
FL.addEventListener('click',e=>{const b=e.target.closest('button');if(b)tag([{...A.marks[0],kind:b.dataset.kind}])});
function tag(L){const old=A.marks[0];A.marks=L;if(T())T().marks=L;W.tag(L);const F=focusOf(L);W.only(F);WAY.light(new Set(L.flatMap(q=>q.at?[refOf(q.at)]:q.parts).map(p=>typeof p==='string'?p:refAt(p))),'mk');if(!L.length&&old?.whole)goBack(old);const on=new Set(L.map(keyOf));for(const b of $$('.to button:not(.row)[data-p],.to button:not(.row)[data-n],.to [data-pin],.art .see,.art .pt'))b.setAttribute('aria-pressed',on.has(keyOf(selOf(itemAt(b)||{}))));tell();KC?.show(W,'')}
function take(s,e={}){if(!s){if(A.marks.length)tag([]);return}const k=keyOf(s),t=performance.now(),had=A.marks.some(q=>same(q,s)),twice=tapK===k&&t-tapT<450;tapK=twice?'':k;tapT=t;
  if(twice){if(!had)tag([...A.marks,s]);reach(s);return}
  if(e.ctrlKey||e.metaKey||e.shiftKey)tag(had?A.marks.filter(q=>!same(q,s)):[...A.marks,s]);else tag(had&&A.marks.length===1?[]:[s])}
const reach=s=>{W.reach(s);KC?.show(W,'centre',s)};
/* under the mouse. h: what a picture found there, or a choice of a list */
function over(h,view){let s=null;if(h){if(view&&W.zones&&view.kind==='Board'){const p=h.parts[0],z=h.zone??B.blockOf[p];s=p===undefined?{nets:[],parts:[],zone:z}:T().item.b===z&&T().item.k==='block'?{nets:[],parts:[p]}:{nets:[],parts:[p],zone:z}}else s={...h,nets:h.nets||[],parts:h.parts?.length?h.parts:h.own>=0?[h.own]:[]}}
  if(s&&h.board&&W.zones&&s.parts.length&&!s.nets.length)s.zone=B.blockOf[s.parts[0]];if(s&&view&&h.foot&&s.nets.length===1&&powered(s.nets[0]))s={...s,at:h.foot,parts:[],pin:undefined};A.hov=s&&{...s,parts:s.nets.length?[]:s.parts};W?.light(s&&{...s,from:view});WAY.light(new Set(s&&!s.nets.length?s.parts.slice(0,60).map(refAt):s?.at?[refOf(s.at)]:[]),'hv');say();
  const z=s?s.zone>=0?s.zone:s.parts.length===1?B.blockOf[s.parts[0]]:-1:-1,ref=view&&s?.parts.length===1&&!s.nets.length?refAt(s.parts[0]):'',n=view&&s?.nets.length===1?String(s.nets[0]):'';for(const g of $$('#mp .bk'))g.classList.toggle('hv',+g.dataset.b===z);for(const b of $$('.to:not([hidden]) button:not(.row)[data-p],.to:not([hidden]) button:not(.row)[data-n]'))b.classList.toggle('hv',ref&&b.dataset.p===ref||n&&b.dataset.n===n);/* the row of the text that tells about the part under the mouse: lit, and brought into sight */
  {const R=new Set(s&&!s.nets.length?s.parts.slice(0,40).map(refAt):s&&s.at&&!s.nets.length?[refOf(s.at)]:[]),L=$$('.to:not([hidden]) [data-refs]').filter(e=>{const on=R.size>0&&e.dataset.refs.split(' ').some(r=>R.has(r));e.classList.toggle('hv',on);return on});if(L[0]&&(view||h.board)){const T=L[0].closest('.to'),a=T.getBoundingClientRect(),b=L[0].getBoundingClientRect();if(b.top<a.top+4||b.bottom>a.bottom-4)T.scrollTop+=b.top-a.top-Math.max(8,(a.height-b.height)/3)}}
  for(const b of $$('.to:not([hidden]) .pn'))b.classList.toggle('hv',!!view&&b.dataset.pin===h?.foot)}
/* a click on a picture. On the map of functions it opens the block, inside an open block it marks the part */
function press(h,e,view){if(!h){take(null);return}if(W.zones&&view.kind==='Board'){const p=h.parts[0],b=h.zone??B.blockOf[p],it=T().item;if(p===undefined||b>=0&&!(it.k==='block'&&it.b===b)){open({k:'block',b});return}take({nets:[],parts:[p]},e);return}/* a pin of the open supply stands for its part */
  if(h.foot&&h.nets.length&&powered(h.nets[0])&&W.sel.nets.includes(h.nets[0]))h={parts:[B.ref.get(refOf(h.foot))],nets:[]};take(h.nets.length?{nets:h.nets,parts:[]}:{nets:[],parts:h.parts},e)}

/* ---- the line between the pictures and the text ---- */
const IB=$('ib'),IT=$('it'),IG=$('ig'),IM=$('im'),IX=$('ix');
function say(){const M=A.marks,s=A.hov||(M.length===1?M[0]:M.length?{parts:M.flatMap(q=>q.parts),nets:[]}:null),[a,b]=s?(s.parts?.length||s.nets?.length||s.zone>=0?brief(s):[`${M.length} выбрано`,'']):['',''];
  const o=s||!W?null:A.tab!=='page'?brief(selOf(T().item)):A.see?brief(A.see):null;APP.classList.toggle('mk',A.marks.length>0);IT.innerHTML=A.msg&&!A.hov?esc(A.msg):s?`<b>${esc(a)}</b> ${esc(b)}`:o?.[0]?`<b class="o">${esc(o[0])}</b> ${esc(o[1])}`:`<span>Наведите мышь на деталь или провод</span>`;IT.classList.toggle('hv',!!s)}
/* the arrow says where it leads */
const cameFrom=()=>{const h=A.hist.at(-1),q=h?.item;return !h?'':h.tab==='page'?'Описание':q.k==='step'?q.j>=0?B.walks[q.w][q.i][6].k[q.j][0]:B.walks[q.w][q.i][4]:PAGE[q.k]?.(q).t||''};
function tell(){IB.textContent=`← ${cameFrom()}`.trim();const M=A.marks,one=M.length===1&&itemOf(M[0]),cur=A.tab!=='page'&&T()?.item;IB.disabled=!A.hist.length;IM.hidden=!(one||A.tab==='page'&&A.see)||!!(one&&cur&&same(M[0],selOf(cur)));choices();IX.hidden=!M.length&&!(A.tab==='page'&&A.see);IX.title=M.length?'Снять выделение':'Закрыть схему и плату';IG.hidden=A.tab==='page'?!M.length&&!A.see:!M.length&&!['block','group','part','net','step','role','link'].includes(cur.k);say()}
IB.addEventListener('click',back);$('ls').addEventListener('click',()=>APP.classList.toggle('lo'));IX.addEventListener('click',()=>{if(A.marks.length)tag([]);else{dock(false);tell();KC?.show(W,'')}});IM.addEventListener('click',()=>open(itemOf(A.marks[0]||A.see)));
IG.addEventListener('click',()=>{const M=A.marks;if(M.length){reach({nets:uniq(M.flatMap(q=>q.nets||[])),parts:uniq(M.flatMap(q=>q.parts||[]))});return}W.turn(W.sheet,{go:1});const v=face();if(!v.still)v.fit(v.net,v.min,1);KC?.show(W,'fit')});

/* ---- what a button means ---- */
const num=v=>v.split(',').map(Number);
function itemAt(b){const d=b?.dataset;if(!d)return null;if(d.see!==undefined)return {k:'net',n:d.see.split('|').map(n=>B.at.get(n)).filter(n=>n>=0),title:d.t,at:d.at};if(d.part)return {k:'part',p:B.ref.get(d.part)};if(d.pin)return {k:'pin',at:d.pin};if(d.walk)return {k:'step',w:d.walk,i:+d.i||0,...(d.j!==undefined?{j:+d.j}:{}),c:TOUR[d.walk][2]||+d.c>=0?+(d.c>=0?d.c:A.ch):A.ch};if(d.k)return {k:d.k};
  for(const [a,k] of [['b','block'],['l','link'],['g','group'],['r','role']])if(d[a]!==undefined)return {k,[a]:+d[a]};if(d.p)return {k:'part',p:B.ref.get(d.p)};if(d.n)return {k:'net',n:num(d.n),title:d.t};return null}
const MEANT='[data-pin],[data-p],[data-n],[data-b],.row[data-l],.ln[data-l],[data-g],[data-r],[data-ps],[data-all],[data-walk],.see,.hit';
const meant=b=>b.dataset.ps?{nets:[],parts:b.dataset.ps.split(' ').map(r=>B.ref.get(r))}:b.dataset.all?{nets:num(b.dataset.all),parts:[],title:'Весь путь'}:b.dataset.j!==undefined?{nets:[],parts:groupOf(itemAt(b)),title:b.textContent}:selOf(itemAt(b)||{});
let hot=null;
function hover(e){if(!W||e.pointerType==='touch')return;const b=e.target.closest?.(MEANT);if(b===hot)return;hot=b;if(b||A.hov&&!e.target.closest?.('canvas'))over(b?meant(b):null)}
document.addEventListener('pointerover',hover);document.addEventListener('focusin',e=>{if(e.target.matches?.(':focus-visible'))hover(e)});
html.addEventListener('pointerleave',()=>{hot=null;over(null)});
document.addEventListener('click',e=>{if(!W)return;const q=s=>e.target.closest(s);let b;
  if(b=q('#tabs button')){tab(b.dataset.t);return}
  if(b=q('#vw button')){setView(b.dataset.v);if(!b.dataset.quiet)mapLit(T().item);return}
  if(b=q('#ws button')){WAY.turn(!!b.dataset.way);return}
  if(b=q('[data-v2]')){setView(b.dataset.v2);return}
  if(b=q('[data-go]')){step(+b.dataset.go);return}
  if(b=q('.more[data-more]')){b.outerHTML=b.dataset.more;return}
  if(b=q('[data-all]')){const n=num(b.dataset.all).map(n=>({nets:[n],parts:[]}));tag(A.marks.length===n.length&&n.every(s=>A.marks.some(m=>same(m,s)))?[]:n);return}
  if(b=q('.see,.hit,.art .pt')){see(b,e);return}
  if(b=q('.row,[data-walk],#mp [data-b],#mp [data-l]')){e.preventDefault();const it=itemAt(b),k=JSON.stringify(it),t=performance.now(),two=tapK===k&&t-tapT<450;tapK=two?'':k;tapT=t;if(two){reach(selOf(it));return}
    if(b.closest('#map'))open(it,{view:'map'});else if(it.k==='step'&&A.tab==='walk'){if(it.w!==T().item.w)remember();show(it)}else open(it,b.closest('#hits')?{go:'centre'}:{});hits(0);APP.classList.remove('lo');return}
  if(b=q('[data-rest]')){b.closest('.to').querySelector('.rest').hidden=false;b.parentNode.remove();return}
  if(b=q('#wy [data-p],.to button[data-p],.to button[data-n],.to [data-pin]')){take(selOf(itemAt(b)),e);return}
  if((b=q('a[href^="#"]'))&&A.tab!=='page'){e.preventDefault();remember();enter('page');tell();document.querySelector(b.getAttribute('href'))?.scrollIntoView({behavior:'instant'})}});
document.addEventListener('change',e=>{const s=e.target;if(s.matches('[data-ch]'))setChan(+s.value);else if(s.matches('[data-w]'))show({k:'step',w:s.value,i:0,c:A.ch})});

/* ---- a walk ---- */
const ORDER=Object.keys(TOUR);
/* the way of a walk: a step, then its groups, then the next step */
const wayOf=w=>B.walks[w].flatMap((s,i)=>[{i},...(s[6]?.k||[]).map((_,j)=>({i,j}))]);
function step(d){const {j,...it}=T().item,k=ORDER.indexOf(it.w),Q=wayOf(it.w),q=Q[Q.findIndex(q=>q.i===it.i&&q.j===j)+d];if(q)show({...it,...q});else if(d>0&&ORDER[k+1])show({k:'step',w:ORDER[k+1],i:0,c:A.ch})}
function walkBar(){const w=A.tab==='walk',x=$('wn');x.hidden=!w;if(!w)return;const {w:id,i,j}=T().item,n=B.walks[id].length,to=ORDER[ORDER.indexOf(id)+1],Q=wayOf(id),at=Q.findIndex(q=>q.i===i&&q.j===j),end=at===Q.length-1,[a,c,z]=x.children;a.disabled=!at;c.textContent=`шаг ${i+1} из ${n}`+(j>=0?`, часть ${j+1} из ${B.walks[id][i][6].k.length}`:'');z.disabled=end&&!to;const go=end?null:Q[at+1],s=go&&B.walks[id][go.i];z.textContent=!end?`Дальше: ${go.j>=0?s[6].k[go.j][0]:s[4]}`:!to?'Дальше':`Дальше: ${TOUR[to][0]}`}

/* ---- the map of connections: the same blocks as on the board, with the wires between them ---- */
const MP=$('mp');
function mapLit(it){const M=B.map,on=new Set(),to=new Set(),at=it?.k==='block'?it.b:-1,l=it?.k==='link'?it.l:-1;M.links.forEach((q,i)=>{if(i===l||at>=0&&(q[0]===at||q[1]===at)){on.add(i);to.add(q[0]);to.add(q[1])}});MP.classList.toggle('sel',at>=0||l>=0);
  for(const g of $$('.ln',MP)){const a=on.has(+g.dataset.l);g.classList.toggle('on',a);if(a)g.parentNode.insertBefore(g,MP.querySelector('.bk'))}for(const g of $$('.bk',MP)){const i=+g.dataset.b;g.classList.toggle('on',i===at);g.classList.toggle('to',i!==at&&to.has(i))}}

/* ---- the article: a word or a drawn wire lights its place; the pictures open beside the text ---- */
function dock(on){body.classList.toggle('dock',!!on);if(!on){A.see=null;for(const x of $$('.see[aria-pressed=true],.hit.on')){x.setAttribute('aria-pressed',false);x.classList.remove('on')}}}
function see(b,e){const it=itemAt(b);if(!it)return;const s=selOf(it),y=b.getBoundingClientRect().top;dock(true);setView('sheet');scrollBy({top:b.getBoundingClientRect().top-y,behavior:'instant'});A.see=s;W.zones=false;W.show(s,{});KC?.show(W,'look',s);b.setAttribute('aria-pressed',true);b.classList.add('on');tell()}

/* ---- search: blocks, wires, parts, words ---- */
const Q=$('q'),QH=$('hits'),flat=s=>plain(String(s)).toLowerCase().replace(/ё/g,'е').replace(/−/g,'-').replace(/,/g,'.').replace(/[\s\u00a0]+/g,''),latin=s=>s.toUpperCase().replace(/[АВСЕНКМОРТХ]/g,c=>'ABCEHKMOPTX'['АВСЕНКМОРТХ'.indexOf(c)]).replace(/−/g,'-').replace(/\s/g,'');
let IDX=null,at=-1;
function find2(q){IDX||={b:B.map.blocks.map(b=>flat(b[1]+b[2])),n:B.nets.map((x,i)=>[flat(nick(i)),x.split('/').pop().toUpperCase()]),g:D.groups.map((g,i)=>flat(g[4]+role(groupRefs(i)[0])+g[2]))};const a=flat(q).replace(/(\d)v$/,'$1в'),u=latin(q),num=/\d/.test(q),out=[];if(!a)return out;
  const P=B.copper.parts.map(p=>p[0]).filter(r=>r.startsWith(u)).sort((x,y)=>x.length-y.length||(x<y?-1:1));
  const N=IDX.n.map(([s,x],i)=>[i,s.startsWith(a)||x===u?0:s.includes(a)||x.includes(u)?1:9,s.length]).filter(q=>q[1]<9).filter(([i])=>{const c=B.nets[i].match(/CH(\d+)\/|(?:RNG\d_|CONN|BLEED|I_SLOW|LINE|DAC_CLK)(\d+)/),k=c?+(c[1]??c[2]):-1;return num&&u.match(/\d+$/)&&!c?.[1]||k<0||k===A.ch}).sort((x,y)=>x[1]-y[1]||(B.rail.has(y[0])-B.rail.has(x[0]))||x[2]-y[2]);
  const K=a.length>1?IDX.b.map((s,i)=>[i,s.startsWith(a)?0:s.includes(a)?1:9]).filter(q=>q[1]<9).sort((x,y)=>x[1]-y[1]):[],G=a.length>2?IDX.g.map((s,i)=>[i,s.indexOf(a)]).filter(q=>q[1]>=0).sort((x,y)=>x[1]-y[1]):[];
  const part=P.length&&/^[A-Z]{1,3}\d/.test(u);const add=(t,L,k,f)=>{if(L.length)out.push([t,L.slice(0,k).map(f),L.length])};
  const parts=()=>add('Детали',P,part?10:5,r=>rowOf(`data-p="${r}"`,r,esc(brief({parts:[B.ref.get(r)]})[1])));if(part)parts();
  add('Блоки',K,4,([i])=>rowOf(`data-b="${i}"`,esc(B.map.blocks[i][1]),esc(B.map.blocks[i][2])));add('Цепи',N,part?5:10,([i])=>rowOf(`data-n="${i}"`,esc(nick(i)),esc(flow(i))));if(!part)parts();add('Что делают детали',G,8,([i])=>rowOf(`data-g="${i}"`,esc(D.groups[i][4]),esc(first(D.groups[i][2]))));return out}
function hits(on){QH.hidden=!on;if(!on){at=-1;if(Q.value&&document.activeElement===Q)Q.blur();Q.value=''}}
function seek(){const q=Q.value.trim();if(!q){QH.hidden=true;over(null);return}const R=find2(q);QH.innerHTML=R.length?R.map(([t,L,n])=>`<h4>${t}${n>L.length?` <small>показаны ${L.length} из ${n}</small>`:''}</h4>${L.join('')}`).join(''):'<p>Ничего не нашлось. Можно искать номер детали (FB101), цепь (+18, VSET, LINE8) или слово (диод, стабилизатор).</p>';QH.hidden=false;QH.scrollTop=0;at=-1;pickHit(1)}
function pickHit(d){const R=$$('.row',QH);if(!R.length){over(null);return}at=(at+d+R.length)%R.length;R.forEach((r,i)=>r.setAttribute('aria-selected',i===at));inView(QH,R[at]);over(meant(R[at]))}
Q.addEventListener('input',seek);Q.addEventListener('focus',()=>{if(Q.value)seek()});Q.addEventListener('keydown',e=>{if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();pickHit(e.key==='ArrowDown'?1:-1)}else if(e.key==='Enter')$$('.row',QH)[Math.max(at,0)]?.click();else if(e.key==='Escape'){e.stopPropagation();over(null);hits(0)}});
document.addEventListener('pointerdown',e=>{if(!QH.hidden&&!e.target.closest('.srch'))hits(0)});
document.addEventListener('keydown',e=>{if(e.target.matches('input,select,textarea'))return;if(e.key==='Escape'){if(A.marks.length)tag([]);else if(body.classList.contains('dock'))IX.click()}else if(e.key==='/'||e.key==='f'&&(e.ctrlKey||e.metaKey)&&A.tab!=='page'){e.preventDefault();Q.focus();Q.select()}else if(e.altKey&&e.key==='ArrowLeft'||e.key==='Backspace'){e.preventDefault();back()}else if(A.tab==='walk'&&!e.target.matches('canvas')&&(e.key==='ArrowRight'||e.key==='ArrowLeft'))step(e.key==='ArrowRight'?1:-1)});

/* ---- the shape of the window: beside each other when it is wide, one above the other when it is tall. The border can be dragged ---- */
const GR=$('grip');
function layout(){const tall=!!KC||innerWidth<1100||innerWidth<innerHeight*1.15;if(APP.classList.contains('tall')!==tall||!A.shape){A.shape=1;APP.classList.toggle('tall',tall);if(T())setView(T().view)}APP.style.setProperty('--h',store.get('h',KC?62:52)+'%');APP.style.setProperty('--tw',store.get('tw',640)+'px')}
GR.addEventListener('pointerdown',e=>{GR.setPointerCapture(e.pointerId);const tall=APP.classList.contains('tall'),r=APP.getBoundingClientRect(),mv=e=>{if(tall){const h=Math.max(18,Math.min(82,(e.clientY-r.top)/r.height*100));store.set('h',+h.toFixed(1));APP.style.setProperty('--h',h+'%')}else{const w=Math.max(420,Math.min(r.width-460,e.clientX-r.left));store.set('tw',Math.round(w));APP.style.setProperty('--tw',w+'px')}},up=()=>{GR.removeEventListener('pointermove',mv);GR.removeEventListener('pointerup',up)};GR.addEventListener('pointermove',mv);GR.addEventListener('pointerup',up)});
GR.addEventListener('dblclick',()=>{for(const k of ['h','tw'])store.set(k,null);layout()});addEventListener('resize',layout);
/* both faces as large as the place allows, side by side or one under the other; on the coloured board there must be room for the names */
function arrange(){const q=$('fcs'),w=q.clientWidth,h=q.clientHeight;if(w)q.classList.toggle('abreast',Math.min(w/2,2*h)>Math.min(w,h)&&!(APP.classList.contains('tall')&&APP.dataset.view==='board'&&w-Math.min(w,h-50)>330))}
new ResizeObserver(arrange).observe($('fcs'));
/* the side the buttons work on: the only one shown, or the front of the two, the back follows it */
const face=()=>W.F[+$('fcs').dataset.one||0];
for(const b of $$('.nvz button'))b.addEventListener('click',()=>{const v=b.closest('.pb')||APP.dataset.view==='board'?face():W.S,a=b.dataset.a;if(a==='in')v.zoom(1.6);if(a==='out')v.zoom(1/1.6);if(a==='fit')v.near()||v.whole()&&v.net===v.all?v.fit(v.all,0,1):v.whole()?v.fit(v.net,v.min,1):v.net===v.all?v.fit(v.all,0,1):v.fit(v.net,v.min,1)});
/* what the fit button will do */
const FB=$$('[data-a=fit]'),zoomed=v=>{const side=!!W&&W.F.includes(v);if(side)v=face();const big=APP.dataset.view==='board',f=side?big?FB[0]:FB[1]:big?null:FB[0];if(!f)return;const t=v.near()||v.net===v.all?v.kind==='Sheet'?'Весь лист':'Вся плата':'К выбранному';if(f.textContent!==t)f.textContent=t};
for(const b of $$('.fbar [data-one]'))b.addEventListener('click',()=>{$('fcs').dataset.one=b.dataset.one;for(const x of $$('.fbar [data-one]'))x.setAttribute('aria-pressed',x===b);requestAnimationFrame(()=>zoomed(face()))});
function perFace(){const N=W.count();W.F.forEach((v,f)=>v.box.dataset.face=(f?'Обратная':'Лицевая')+(W.sel.parts.length||W.sel.nets.length?`: ${N[f]?details(N[f]):W.wired(f)?'только дорожки':'здесь ничего'}`:''))}

/* ---- start ---- */
for(const h of ['data-theme'])new MutationObserver(()=>{tint();W?.views.forEach(v=>v.paint())}).observe(html,{attributes:true,attributeFilter:[h]});matchMedia('(prefers-color-scheme:dark)').addEventListener('change',()=>{tint();W?.views.forEach(v=>v.paint())});
WAY.on=!!store.get('way',1);APP.querySelector('.p1').append(WY);APP.querySelector('.pa .nvtb').prepend(WS,WC);
const ready=load().then(()=>{for(const g of $$('#map .bk')){g.dataset.b=B.block.get(g.dataset.b);g.style.setProperty('--c',`var(--z${B.zone[g.dataset.b]})`)}MP.innerHTML=$('map').outerHTML.replace('id="map"','').replace(/ar-(way|aux|sup|on)/g,'br-$1');W=new Desk(APP,{over,press,zoomed,sides:perFace});layout();const h=decodeURIComponent(location.hash.slice(1)),el=h&&document.getElementById(h);
  if(el&&el.closest('main')&&!KC){enter('page');el.scrollIntoView({behavior:'instant'});tell()}else{const p=B.ref.get(h),n=B.at.get(h);if(p!==undefined)enter('parts'),show({k:'part',p},{go:'fit'});else if(n!==undefined)enter('nets'),show({k:'net',n:[n]},{go:'fit'});else{enter('board');show(A.T.board.item)}}
  document.fonts?.ready.then(()=>{spans.clear();W.views.forEach(v=>v.paint())})});
