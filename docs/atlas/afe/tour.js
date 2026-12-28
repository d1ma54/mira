/* The walks: steps on the left, the real sheet and the real board on the right, one Desk (viewer.js) per walk. And the map of connections. */
const HOME={power:'power',fpga:'fpga',regs:'channel',dac:'channel',amp:'channel',line:'channel','cur-m':'channel',precise:'precise_adc',scope:'scope_adc',out:'fpga'};
let chNow=0;
class Walk{
  constructor(el,k){Object.assign(this,{el,k,id:el.dataset.w,at:0,back:[],looking:false});const q=s=>el.querySelector(s);this.steps=$$('details',el);this.list=q('.ws');this.view=q('.wl');this.count=q('.wk');this.fwd=q('.wf');this.prev=q('.wb');this.max=q('.wx');this.ch=q('.wc');this.which=q('.wq');
    this.steps.forEach((d,i)=>d.querySelector('summary').addEventListener('click',e=>{e.preventDefault();this.go(i)}));
    this.fwd.addEventListener('click',()=>{if(this.looking)this.go(this.at);else if(this.at<this.steps.length-1)this.go(this.at+1);else if(walks[this.k+1])this.leave(walks[this.k+1]);else{if(KC)KC.mode('page');else if(this.big)this.full(false);$('fig-map').scrollIntoView({block:'start',behavior:calm.matches?'instant':'smooth'})}});
    this.prev.addEventListener('click',()=>{if(!this.looking){if(this.at)this.go(this.at-1);return}const h=this.back.pop();h?this.peek(h[0],h[1],1):this.go(this.at)});
    this.max.addEventListener('click',()=>this.full(!this.big));this.ch?.addEventListener('change',()=>setChan(+this.ch.value));this.which.addEventListener('change',()=>this.leave(walks[+this.which.value],1));
    el.addEventListener('click',e=>{const b=e.target.closest('button');if(!b||!b.closest('.ws,.wl'))return;const s=pressed(b);if(s)this.take(s)});
    el.addEventListener('keydown',e=>{if(e.key==='Escape'&&this.big&&!KC){e.stopPropagation();this.full(false)}});
    new IntersectionObserver(([e])=>{if(e.isIntersecting)this.wake()},{rootMargin:'700px 0px'}).observe(el);
    new IntersectionObserver(([e])=>{this.seen=e.isIntersecting;document.body.classList.toggle('wv',walks.some(w=>w.seen));if(this.desk){this.desk.live=e.isIntersecting;if(e.isIntersecting)this.desk.kick()}}).observe(el);
    new IntersectionObserver(([e])=>this.desk?.sleep(!e.isIntersecting),{rootMargin:'2500px 0px'}).observe(el)}
  wake(){return this.up||=load().then(()=>{this.desk=new Desk(this.el,s=>this.take(s),()=>this.big);this.desk.wide=64;return this.go(this.at,{jump:1})})}
  nets(i,c=chNow){const [U,pu]=B.walks[this.id][i];return U[parseInt(pu[c],16)]}
  text(i,c=chNow){const [,,X,px]=B.walks[this.id][i];return X[parseInt(px[c],16)]}
  async go(i,o={}){if(!this.desk){this.at=i;if(!o.jump)await this.wake();if(!this.desk)return}this.at=i;this.looking=false;this.back=[];this.el.classList.remove('free');const N=this.nets(i),g=this.steps[i].dataset.g,trail=new Set();
    this.steps.forEach((d,j)=>{d.open=j===i;if(j===i)d.lastElementChild.innerHTML=card(N,this.text(i));if(j<i&&d.dataset.g===g)this.nets(j).forEach(n=>trail.add(n))});N.forEach(n=>trail.delete(n));
    this.desk.show({nets:N},{trail,home:HOME[this.id]+'.kicad_sch',name:`Канал ${chNow}`,glide:!o.jump});this.count.textContent=`${i+1} из ${this.steps.length}`;this.prev.disabled=!i;this.prev.textContent='Назад';const last=i===this.steps.length-1,to=walks[this.k+1];this.fwd.textContent=!last?'Дальше':to?`Дальше: ${to.el.dataset.n}`:'К карте связей';
    const L=this.list,d=this.steps[i];if(L.scrollHeight>L.clientHeight+2){const a=L.getBoundingClientRect(),b=d.getBoundingClientRect(),y=b.top-a.top;L.scrollTo({top:L.scrollTop+y-(y<0||b.height>a.height-60?6:Math.max(0,Math.min(y,a.height-b.height-14))),behavior:o.jump||calm.matches?'auto':'smooth'})}}
  /* a click on a wire or a part: the step of this walk that has it, otherwise a free look in the same place */
  take(s){if(s.part>=0||s.part===0){this.peek(s);return}const n=s.nets[0],N=this.nets(this.at);if(N.includes(n)&&N.length>1){this.peek(s);return}if(N.includes(n)){if(this.looking)this.go(this.at);return}
    const T=this.steps.map((_,i)=>i),order=[...T.slice(this.at),...T.slice(0,this.at)],i=order.find(i=>this.nets(i).includes(n));if(i!==undefined){this.go(i);return}
    const far=B.steps[n].find(([w])=>w===this.id);if(far&&this.ch){this.at=far[1];setChan(far[2],this);return}this.peek(s)}
  peek(s,sheet,back){const d=this.desk;if(this.looking&&!back)this.back.push([d.sel,d.sheet]);this.looking=true;this.el.classList.add('free');d.show(s,{page:sheet,glide:1});const [t,m]=heading(d.sel);this.view.innerHTML=`<h4>${esc(t)}${m?` <small>${esc(m)}</small>`:''}</h4>${d.sel.part>=0?listPart(d.sel):listNets(d.sel)}`;this.view.scrollTop=0;this.prev.disabled=false;this.prev.textContent='Назад';this.fwd.textContent='К шагам';this.count.textContent=''}
  full(on){this.big=on;const y=this.el.getBoundingClientRect().top;this.el.classList.toggle('full',on);document.body.classList.toggle('wfull',on);this.max.textContent=on?'Свернуть':'На весь экран';if(on){this.y=y;this.el.setAttribute('role','dialog');this.which.value=this.k}else{this.el.removeAttribute('role');const now=this.el.getBoundingClientRect().top;if(this.y!==undefined&&Math.abs(now-this.y)>2)scrollBy({top:now-this.y,behavior:'instant'})}}
  /* to another walk; stays on the whole screen */
  async leave(w,first=1){KC?.leave(w);const big=this.big;if(big)this.full(false);w.el.scrollIntoView({block:'start',behavior:big||calm.matches?'instant':'smooth'});if(big)w.full(true);if(first)await w.go(0);w.fwd.focus({preventScroll:true})}
}
const walks=$$('.walk').map((e,k)=>new Walk(e,k)),walkOf=id=>walks.find(w=>w.id===id);
/* one channel for all walks; `lead` is redrawn at once */
function setChan(c,lead){chNow=c;for(const w of walks){if(!w.ch)continue;w.ch.value=c;if(!w.desk)continue;w.steps.forEach((d,j)=>{if(j!==w.at){const x=w.text(j);d.lastElementChild.innerHTML=`<p>${x[0]}</p><p>${x[1]}</p>`}});w.go(w.at,{jump:w!==lead&&!w.big})}}
document.addEventListener('click',e=>{const a=e.target.closest('[data-walk]');if(!a)return;e.preventDefault();const w=walkOf(a.dataset.walk),c=+(a.dataset.c??-1);for(const x of walks)if(x.big&&x!==w)x.full(false);if(NV.classList.contains('full')||innerWidth<=900)shut();w.at=+a.dataset.i||0;if(a.dataset.full!==undefined)w.full(true);else w.el.scrollIntoView({block:'start',behavior:calm.matches?'instant':'smooth'});if(w.ch&&c>=0&&c!==chNow){setChan(c,w);if(w.desk)return}w.go(w.at)});

/* ---- the map ---- */
const MI=$('mi'),MAP=$('map');
async function mapShow(kind,k){await load();const M=B.map,num=n=>`${n} ${plural(n,'провод','провода','проводов')}`,at=kind==='b'?M.blocks.findIndex(b=>b[0]===k):+k,name=i=>esc(M.blocks[i][1]);
  const L=M.links.map((l,i)=>[l,i]),inn=L.filter(([l])=>l[1]===at),out=L.filter(([l])=>l[0]===at),sig=q=>q.filter(([l])=>l[2]),sup=q=>q.filter(([l])=>!l[2]),lit=new Set(),to=new Set();let h='';
  const all=n=>`<button type="button" class="see" data-t="${esc(n[0])}" data-see="${esc(n[1].map(i=>B.nets[i]).join('|'))}">`;
  if(kind==='b'){const b=M.blocks[at],main=[...b[4]].sort((x,y)=>rank(x)-rank(y)||x.length-y.length)[0],row=([l,i],o)=>`<li><button type="button" data-l="${i}">${o?'→':'←'} ${name(o?l[1]:l[0])} <small>${num(l[5].length)}</small></button><span>${esc(l[2])}</span></li>`;
    for(const [l,i] of [...inn,...out]){lit.add(i);to.add(l[0]===at?l[1]:l[0])}
    const feed=sup(inn).flatMap(([l])=>l[5]),gives=sup(out);
    h=`<h3>${name(at)}</h3><p>${esc(b[2])}</p><p class="mb">${main?`<button type="button" class="see" data-part="${main}">Показать ${main}</button> `:''}<a href="#${b[3]}">К разделу</a></p>${sig(inn).length?`<h4>Приходит</h4><ul>${sig(inn).map(q=>row(q,0)).join('')}</ul>`:''}${sig(out).length?`<h4>Уходит</h4><ul>${sig(out).map(q=>row(q,1)).join('')}</ul>`:''}${gives.length?`<h4>Питает</h4><ul>${gives.map(([l])=>`<li>${name(l[1])}: ${l[5].map(n=>all([nick(n),[n]])+esc(nick(n))+'</button>').join(' ')}</li>`).join('')}</ul>`:''}${feed.length?`<h4>Питается от</h4><p>${uniq(feed).map(n=>all([nick(n),[n]])+esc(nick(n))+'</button>').join(' ')}</p>`:''}`}
  else{const l=M.links[at],n=l[5],t=`${M.blocks[l[0]][1]} → ${M.blocks[l[1]][1]}`;lit.add(at);to.add(l[0]);to.add(l[1]);
    h=`<h3>${esc(t)}</h3><p><b>${num(n.length)}.</b> ${esc(l[2]||'Питание.')}</p><p class="mb">${all([t,n])}Показать на схеме и плате</button> <a href="#w-${l[3]}" data-walk="${l[3]}" data-i="${l[4]}">Разобрать по шагам</a></p><h4>Провода</h4><p class="mw">${more(n.map(i=>all([nick(i),[i]])+esc(nick(i))+'</button>'),14)}</p>`}
  MI.innerHTML=h;MI.scrollTop=0;for(const g of $$('.ln',MAP)){const on=lit.has(+g.dataset.l);g.classList.toggle('on',on);if(on)g.parentNode.insertBefore(g,MAP.querySelector('.bk'))}
  $$('.bk',MAP).forEach((g,i)=>{const own=kind==='b'&&g.dataset.b===k;g.classList.toggle('on',own);g.classList.toggle('to',!own&&to.has(M.blocks.findIndex(b=>b[0]===g.dataset.b)));g.setAttribute('aria-pressed',own)});MAP.classList.add('sel')}
MAP.addEventListener('click',e=>{const b=e.target.closest('.bk'),l=e.target.closest('.ln');if(b)mapShow('b',b.dataset.b);else if(l)mapShow('l',l.dataset.l)});
MAP.addEventListener('keydown',e=>{const b=e.target.closest('.bk');if(b&&(e.key==='Enter'||e.key===' ')){e.preventDefault();mapShow('b',b.dataset.b)}});
MI.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.more)b.outerHTML=b.dataset.more;else if(b.dataset.l)mapShow('l',b.dataset.l)});
