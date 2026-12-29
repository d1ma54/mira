/* The page as a panel of the KiCad board editor (tools/kicad/atlas): afe.html?kicad. The board is the real one beside it: what is open, marked or under the
   mouse here is sent to KiCad (window.kicad.postMessage), what is clicked on the board comes back through kc.pick(). Only what is opened or gone to by
   a double click may move the real board, and an opened thing moves it only if it cannot be seen. */
if(new URLSearchParams(location.search).has('kicad')){
  body.classList.add('kc');
  const send=m=>{m=JSON.stringify(m);if(window.kicad)window.kicad.postMessage(m);else(window.kclog||=[]).push(m)},BX=$('kct');
  BX.innerHTML='<p>На плате в KiCad</p><div class="seg2"><button type="button" data-side="0" title="Слои лицевой стороны">Лицевая<small></small></button><button type="button" data-side="1" title="Слои обратной стороны">Обратная<small></small></button></div><div class="seg2"><button type="button" data-lay="net" title="Только слои, где идёт выбранное">Слои цепи</button><button type="button" data-lay="all" title="Слои, как были до атласа">Все слои</button></div><button type="button" data-lay="clean" title="Убрать с платы номиналы, надписи и чужую заливку">Чисто</button>';
  let side=0,lay=store.get('lay','side'),clean=false,set=0,src='page',wait,held,timer,sent='';
  /* several choices in one breath are one for the board */
  const flush=()=>{clearTimeout(wait);if(held){sent='';send(held)}held=null},post=m=>{clearTimeout(wait);if(held?.go&&!m.go&&String([held.nets,held.parts,held.pins])===String([m.nets,m.parts,m.pins]))Object.assign(m,{go:held.go,at:held.at});held=m;wait=setTimeout(flush,50)};
  const look=()=>{const N=W?W.count():[0,0],any=W&&(W.sel.parts.length||W.sel.nets.length);for(const b of $$('[data-side]',BX)){b.setAttribute('aria-pressed',lay==='side'&&+b.dataset.side===side&&!!(any||set));b.querySelector('small').textContent=any?N[b.dataset.side]||'нет':''}for(const b of $$('[data-lay]',BX))b.setAttribute('aria-pressed',b.dataset.lay==='clean'?clean:b.dataset.lay===lay)};
  KC={
    /* what is open and what is marked. go: 'look' = the board moves if this is out of sight, 'fit' = all of it in the window, 'centre' = to the middle at the same scale, '' = the board stays */
    show(d,go='',s){const C=B.copper,L=C.layers.length-1,M=d.marks.filter(q=>!q.board),o=A.tab==='page'&&!A.see?{nets:[],parts:[]}:d.sel,mn=uniq(M.flatMap(q=>q.nets)),mp=uniq(M.flatMap(q=>q.parts)),F=d.foc,few=F&&!F.whole&&!F.few,nets=F?F.few?o.nets:F.whole?F.own:F.nets:mn.length?mn:o.nets,all=few?[]:mn.length||mp.length?mp:o.parts,parts=all,/* of a chosen part only its pins; the inner copper of a supply is hidden then, it would cover half the board */pins=few?[...F.pins]:[],any=nets.length||all.length;if(go&&any)side=d.facing(side,s||{nets:o.nets,parts:o.parts,at:o.at});look();if(src==='board')return;
      const on=new Set(),own=n=>[...(C.tracks[n]||[]),...(C.areas[n]||[])].map(t=>t[0]),flat=nets.some(n=>(C.areas[B.nets[n]]||[]).length||(C.planes[B.nets[n]]||[]).length),face=f=>{for(const l of ['Cu','SilkS','Fab'])on.add(`${'FB'[f]}.${l}`)},as=lay==='all'||!any&&!set;
      if(!as){on.add('Edge.Cuts');if(lay==='side'||!any){face(side);if(!(few&&F.pow))for(const n of nets)for(const l of own(B.nets[n]))if(l>0&&l<L)on.add(C.layers[l])}
        else{for(const n of nets){const N=B.nets[n];for(const l of [...own(N),...(C.planes[N]||[])])on.add(C.layers[l]);for(const q of C.pads[N]||[])if(q[8]>=0)on.add(C.layers[q[8]])}for(const p of all)face(C.on[p]===3?side:C.parts[p][1])}}
      const top=C.layers[side?L:0],q=s||{nets,parts:all,at:o.at},mm=v=>+(v/100).toFixed(2);
      /* the places of the choice, first those of this side, the main one first: the board moves only if none of them is in the window */
      let at=[];if(go==='look'){const P=(q.parts||[]).map(i=>[C.on[i]&1<<side?0:1,-size(i),refAt(i),'',(C.parts[i][2]+C.parts[i][4])/2,(C.parts[i][3]+C.parts[i][5])/2]),N=P.length?P:(q.nets||[]).flatMap(n=>{const src=new Set(B.ends[n][0]);return (C.pads[B.nets[n]]||[]).filter(p=>!q.at||`${refAt(p[0])}.${p[1]}`===q.at).map(p=>[p[8]<0||p[8]===(side?L:0)?0:1,src.has(`${refAt(p[0])}.${p[1]}`)?0:1,refAt(p[0]),p[1],p[2],p[3]])});N.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);at=N.filter(p=>p[0]===N[0][0]).slice(0,300).map(p=>[p[2],p[3],mm(p[4]),mm(p[5])])}
      post({t:'show',pins,nets:nets.map(n=>B.nets[n]),parts:parts.concat(d.marks.filter(q=>q.board).flatMap(q=>q.parts)).map(refAt),layers:as?null:[...on],top:as?null:on.has(top)?top:[...on].find(l=>l.endsWith('.Cu'))||top,clean,flat,go,at,goal:s&&go?few?{nets:[],parts:[],pins}:{nets:s.parts?.length?[]:s.nets.map(n=>B.nets[n]),parts:(s.parts||[]).map(refAt)}:null,least:(q.parts||[]).length&&!few?16:11})},
    /* the mouse over something: selected on the board while the mouse is there, nothing else changes. A part of the hidden side lights the button of its side */
    hover(d){const h=d.hov?.board?null:d.hov,C=B.copper,P=h?h.zone>=0&&!h.parts.length&&!h.nets.length?B.map.blocks[h.zone][5]:h.parts:[],p=P,N=h&&!P.length?h.nets.filter(n=>(C.pads[B.nets[n]]||[]).length<=150).slice(0,40):[],pin=h?.at&&!P.length?[h.at]:[],key=pin.length?'a'+pin:p.length?'p'+p:N.length?'n'+N:'';
      for(const b of $$('[data-side]',BX))b.classList.toggle('there',lay==='side'&&!!P.length&&!P.some(i=>C.on[i]&1<<side)&&+b.dataset.side!==side);
      clearTimeout(timer);timer=setTimeout(()=>{if(key===sent)return;sent=key;send({t:'hover',pins:pin,parts:p.map(refAt),nets:N.map(n=>B.nets[n])})},key?60:90)},
    /* a part or a wire clicked on the board: marked here, as by a click here. The page stays, «Подробнее» opens it. The board is left as it is: one may be working on it */
    async pick(o){await ready;const wire=()=>A.marks.some(m=>m.nets?.length),lit=wire();src='board';try{const net=o.net?B.at.get(o.net):undefined,P=(o.refs||[]).map(r=>B.ref.get(r)).filter(p=>p!==undefined),part=o.pad?P.length&&(net===undefined||byPart(P[0],net)||powered(net)&&W.sel.nets.includes(net)):net===undefined;if(!part&&net===undefined||o.net&&net===undefined&&!P.length||o.refs?.length&&!P.length){this.say(`${o.net||o.refs[0]}: этого в атласе нет`);return}
      tag(part?P.map(p=>({nets:[],parts:[p],board:1})):[{nets:[net],parts:[],board:1}])}finally{src='page';if(lit&&!wire())this.show(W)}},
    /* the mouse over the real board: what lies there lights up here. x, y in mm from the corner of the board, r = how near counts */
    over(x,y,r){if(!W||A.tab==='page')return;if(x===undefined){if(A.hov?.board)over(null);return}W.side=side;const h=W.pickBoard(x*100,y*100,r*100,false,false);over(h&&{...h,board:1})},
    again(){if(W)this.show(W)},
    say(t){A.msg=t;say();clearTimeout(A.tt);if(t)A.tt=setTimeout(()=>this.say(''),6000)}};
  window.kc=KC;
  BX.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const k=b.dataset.lay;for(const q of [...A.marks,...W.marks])delete q.board;if(k==='clean')clean=!clean;else if(k){lay=lay===k?'side':k;store.set('lay',lay)}else{side=+b.dataset.side;lay='side';store.set('lay',lay);set=1}KC.show(W)});
  look();ready.then(()=>send({t:'ready'}));
}
