/* The page as a panel of the KiCad board editor (tools/kicad/atlas): afe.html?kicad. The sheet and the words stay here, the board is the real one:
   what is chosen here is sent to KiCad (window.kicad.postMessage), what is clicked on the board comes back through kc.pick(). */
if(new URLSearchParams(location.search).has('kicad')){
  document.body.classList.add('kc');
  const send=m=>{m=JSON.stringify(m);if(window.kicad)window.kicad.postMessage(m);else(window.kclog||=[]).push(m)};
  document.body.insertAdjacentHTML('afterbegin','<div id="kcb" role="group" aria-label="Что показать"><button type="button" data-m="look">Цепь и деталь</button><button type="button" data-m="walk">Проходы</button><button type="button" data-m="page">Вся страница</button><span id="kcs" aria-live="polite"></span></div>');
  $$('.p2 .nvz').forEach(z=>z.insertAdjacentHTML('afterbegin','<button type="button" data-k="all" aria-pressed="false">Все слои</button>'));$$('.p2 [data-a=fit]').forEach(b=>b.textContent='Показать');
  let mode='',all=false,cur=0,src='page',tt,wait,held;
  /* several choices in one breath are one for the board */
  const flush=()=>{clearTimeout(wait);if(held)send(held);held=null},post=m=>{if(m.t!=='show'){flush();send(m);return}clearTimeout(wait);held=m;wait=setTimeout(flush,50)};
  const tip=t=>{$('kcs').textContent=t;clearTimeout(tt);if(t)tt=setTimeout(()=>tip(''),5000)};
  const desk=()=>mode==='walk'?walks[cur].desk:mode==='look'?W1:null;
  KC={
    /* the choice of the open place, for the board */
    show(d,k='show'){if(!d||d!==desk()||!d.sel.nets.length&&!(d.sel.part>=0))return;const C=B.copper,s=d.sel,L=C.layers.length-1,b=d.P.net,inner=new Set();
      for(const n of s.nets)for(const t of [...(C.tracks[B.nets[n]]||[]),...(C.areas[B.nets[n]]||[])])if(t[0]>0&&t[0]<L)inner.add(C.layers[t[0]]);
      post({t:k,nets:s.nets.map(n=>B.nets[n]),part:s.part>=0?C.parts[s.part][0]:null,pin:s.at||null,side:all?null:d.side,inner:[...inner],mm:[(b[2]-b[0])/100,(b[3]-b[1])/100,d.P.min/100],zoom:src==='page'&&k==='show'})},
    layers(d){this.show(d,'layers')},
    fit(d){this.show(d,'fit')},
    async mode(m){const was=mode;mode=m;document.body.dataset.m=m;$$('#kcb button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.m===m));
      if(m!=='walk')for(const w of walks)if(w.big){w.full(false);if(w.desk)w.desk.live=false}
      if(m!=='look'&&!NV.hidden)NV.hidden=true;
      if(m==='look'){await open();NV.classList.add('full');W1.live=true;if(!W1.sel.nets.length&&!(W1.sel.part>=0))$('nvl').innerHTML='<p>Нажмите на деталь или дорожку на плате. Здесь появятся её место на схеме и объяснение: что это, откуда приходит и куда идёт.</p><p>Можно и по шагам: кнопка «Проходы» ведёт по пути сигнала от начала до конца.</p>'}
      if(m==='walk'){const w=walks[cur];if(!w.big)w.full(true);await w.wake();w.desk.sleep(false);w.desk.live=true;w.desk.kick()}
      if(was&&was!==m)this.show(desk())},
    leave(w){cur=w.k},
    /* a part, a pad or a wire clicked on the board */
    async pick(o){await load();const part=o.ref&&!o.net?B.ref.get(o.ref):undefined,net=o.net?B.at.get(o.net):undefined;if(part===undefined&&net===undefined){tip(o.net==='GND'||!o.net&&!o.ref?'':`${o.ref||o.net}: этого в атласе нет`);return}
      const s=net!==undefined?{nets:[net]}:{part};if(mode!=='walk'&&mode!=='look')await this.mode('look');src='board';try{if(mode==='walk')walks[cur].take(s);else go(s)}finally{src='page'}},
    again(){this.show(desk())},
    say:tip};
  window.kc=KC;
  document.addEventListener('click',e=>{const q=s=>e.target.closest(s);let b;
    if(b=q('#kcb button')){KC.mode(b.dataset.m);return}
    if(b=q('[data-k=all]')){all=!all;$$('[data-k=all]').forEach(x=>x.setAttribute('aria-pressed',all));document.body.classList.toggle('kall',all);KC.layers(desk());return}
    if(b=q('.nvd button')){if(all){all=false;$$('[data-k=all]').forEach(x=>x.setAttribute('aria-pressed',false));document.body.classList.remove('kall')}setTimeout(()=>KC.layers(desk()));return}
    if(b=q('[data-walk]')){e.preventDefault();e.stopPropagation();const w=walkOf(b.dataset.walk),c=+(b.dataset.c??-1);for(const x of walks)if(x.big&&x!==w)x.full(false);cur=w.k;w.at=+b.dataset.i||0;if(w.ch&&c>=0&&c!==chNow)setChan(c,w);const same=mode==='walk';KC.mode('walk').then(()=>w.go(w.at,{jump:!same}));return}
    if((b=q('a[href^="#"]'))&&mode!=='page')KC.mode('page')},true);
  load().then(()=>KC.mode('look')).then(()=>send({t:'ready'}));
}
