/* The drawing of one supply: from the slot through every bead and regulator to the pins that take it. It is made from the netlist in the form of a KiCad
   sheet (nets.py), so everything the viewer can do with a sheet works here too. One page of the book, drawn anew for every supply. */
const VOLT=k=>B.rails[k][2],valT=r=>partVal(r).replace(/ (?=[мкнпМГ]?(Ф|Гн|Ом)$)/,'\u00a0');
/* the rails from the slot down to rail k and the switched wire of a converter */
function upTo(k){const L=[];for(let i=k;i>=0;i=B.rails[i][6])L.unshift(i);return L}
const coilOf=k=>B.rails[k][5]==='buck'?refOf(B.rails[k][8][0]):'',swOf=k=>{const c=coilOf(k);return c?B.pins[B.ref.get(c)].find(q=>q[1]!==B.rails[k][0])[1]:-1};
const supNets=k=>upTo(k).flatMap(i=>[B.rails[i][0],swOf(i)]).filter(n=>n>=0);
const isSup=N=>N.length>0&&N.every(n=>B.rail.has(n));
const runs=R=>{const o=[];for(const r of [...R].sort((a,b)=>a.length-b.length||(a<b?-1:1))){const [,a,n]=r.match(/^([A-Z]+)(\d+)/),l=o.at(-1);if(l&&l[0]===a&&+n===l[2]+1)l[2]=+n;else o.push([a,+n,+n])}return o.map(([a,x,y])=>x===y?a+x:y===x+1?`${a+x}, ${a+y}`:`${a+x}–${a+y}`)};
function supplySheet(N,own,aspect){
  const f={w:0,h:0,shapes:[],texts:[],wires:[],buses:[],syms:[],refs:[],dots:[],tags:[],boxes:[],reft:new Set(),many:new Map(),way:new Map(),stub:new Map(),rows:[]},C=[],cl=n=>{let i=C.indexOf(n);if(i<0)i=C.push(n)-1;return i};
  const text=(ink,x,y,al,s,t)=>f.texts.push([ink,x,y,al,0,s,t])-1,line=(...n)=>f.shapes.push([1,.3,0,0,...n]),wire=(n,d,...p)=>{f.wires.push([cl(n),d,0,...p])};
  const sym=(r,box,draw,many)=>{const a=f.shapes.length,t0=f.texts.length,pins=[];draw((num,n,x,y,X,Y)=>{line(x,y,X,Y);pins.push([num,cl(n),x,y,X,Y,0])});f.syms.push([...box,0,a,f.shapes.length,f.texts.slice(t0).map((_,i)=>t0+i),pins]);f.refs.push(r);if(many)f.many.set(f.syms.length-1,many)};
  const rect=(x,y,w,h)=>f.shapes.push([1,.35,1,1,x,y,w,h]),cut=(t,w,s)=>{const o=[''];for(const q of t.split(' '))if(widthOf((o.at(-1)+' '+q).trim())*s>w&&o.at(-1))o.push(q);else o[o.length-1]=(o.at(-1)+' '+q).trim();return o.length>2?[o[0],o.slice(1).join(' ')]:o};
  const gnd=(x,y)=>{line(x,y,x,y+2);for(const [i,w] of [[0,2.6],[1,1.6],[2,.7]])line(x-w,y+2+i*.9,x+w,y+2+i*.9)};
  let top=0,wide=0;
  for(const n of N){const k=B.rail.get(n),L=upTo(k),y=top+12;let x=2,d=0;const path=[],chain=[],pads=i=>uniq(pinsOf(B.rails[i][0])).map(q=>[refOf(q),q.slice(refOf(q).length+1)]);
    /* what hangs between the wire and the ground: parts of one value are one symbol */
    const shunts=(i,all)=>{const M=new Map(),P=toGround(B.rails[i][0]);for(const r of P){const v=all&&P.length<9?r:all?partVal(r)+r[0]:r[0];(M.get(v)||M.set(v,[]).get(v)).push(r)}return [...M.values()].sort((a,b)=>rank(a[0])-rank(b[0])||a.length-b.length).sort((a,b)=>(a[0][0]==='D')-(b[0][0]==='D'))};
    const hang=(R,X,Y,net)=>{const one=R.length===1,rs=runs(R),t=one?R[0]:rs.length<2?rs[0]:`${rs[0]} и ещё ${R.length-(rs[0].includes('–')?R.filter(r=>{const m=rs[0].match(/\d+/g);return r[0]===rs[0][0]&&+r.slice(1)>=+m[0]&&+r.slice(1)<=+m[1]}).length:rs[0].split(', ').length)}`,vs=uniq(R.map(valT)),v=vs.length>1?`${R.length} шт.`:one?vs[0]:`${R.length} × ${vs[0]}`,w=Math.max(widthOf(t)*2.7,widthOf(v)*2.7)+5.5;
      sym(R[0],[X-3,Y+3,X+w-2,Y+14],pin=>{const q=B.pins[B.ref.get(R[0])];pin(q.find(z=>z[1]===net)[0],net,X,Y,X,Y+7);if(R[0][0]==='D'){f.shapes.push([1,.35,2,0,X-2,Y+10,X+2,Y+10,X,Y+7,X-2,Y+10]);line(X-2.2,Y+7,X+2.2,Y+7);line(X,Y+10,X,Y+11)}else{line(X-2.6,Y+7,X+2.6,Y+7);line(X-2.6,Y+8.4,X+2.6,Y+8.4);line(X,Y+8.4,X,Y+11)}gnd(X,Y+11);text(1,X+3.6,Y+7,0,2.7,t);text(2,X+3.6,Y+10.6,0,2.7,v)},one?0:R);
      for(const r of R)f.way.set(r,[[X,Y]]);return w+1.5};
    const go=(n,X)=>{wire(n,d,x,y,X,y);path.push([x,y,X,y]);d+=X-x;x=X};
    /* the chain: slot, beads, regulators */
    const link=(r,...a)=>{chain.push([f.syms.length,r]);sym(r,...a)};
    for(const i of L){const [net,,volt,amp,part,kind,up,front,feed]=B.rails[i],last=i===k,out=feed.map(q=>q.slice(refOf(q).length+1));
      if(kind==='slot'){const c=feed.length;link(part,[x,y-7,x+19,y+7],pin=>{rect(x,y-7,19,14);for(const q of out)pin(q,net,x+22,y,x+19,y);text(1,x+9.5,y-1.6,1,3.2,part);text(2,x+9.5,y+3,1,2.5,`слот, ${c} ${plural(c,'контакт','контакта','контактов')}`.split(', ')[1])});x+=22}
      else if(kind==='bead'){link(part,[x+2,y-3,x+14,y+3],pin=>{rect(x+2,y-2.6,12,5.2);pin(front[0],B.rails[up][0],x,y,x+2,y);pin(out[0],net,x+16,y,x+14,y);text(1,x+8,y-4.4,1,3,part);text(2,x+8,y+6.4,1,2.5,'бусина')});x+=16}
      else{const buck=kind==='buck',sw=swOf(i),coil=coilOf(i),P=B.pins[B.ref.get(part)],o=buck?P.find(q=>q[1]===sw)[0]:out[0],w=27;
        link(part,[x+3,y-7.5,x+3+w,y+9],pin=>{rect(x+3,y-7.5,w,16.5);for(const q of front)pin(q,B.rails[up][0],x,y,x+3,y);if(buck)pin(o,sw,x+6+w,y,x+3+w,y);else for(const q of out)pin(q,net,x+6+w,y,x+3+w,y);text(1,x+3+w/2,y-3.2,1,3.2,part);const T=cut(role(part),w-3,2.4);T.forEach((t,j)=>text(2,x+3+w/2,y+3.6+j*3,1,2.4,t));text(8,x+4,y+.9,0,2.2,front.join(', '));text(8,x+2+w,y+.9,2,2.2,buck?o:out.join(', '))});x+=w+6;
        if(buck){const p2=B.pins[B.ref.get(coil)].find(q=>q[1]===sw)[0];wire(sw,0,x,y,x+3,y);path.push([x,y,x+3,y]);x+=3;link(coil,[x+2,y-3,x+14,y+3],pin=>{rect(x+2,y-2.6,12,5.2);pin(p2,sw,x,y,x+2,y);pin(out[0],net,x+16,y,x+14,y);text(1,x+8,y-4.4,1,3,coil);text(2,x+8,y+6.4,1,2.5,'дроссель')});x+=16}}
      const at=x;if(!last){const S=shunts(i,0);let q=x+4;for(const R of S){f.dots.push([cl(net),q,y]);q+=hang(R,q,y,net)}const X=Math.max(q+(S.length?1:0),at+widthOf(volt)*3.4+4);text(9,at+2,y-2.4,0,3.4,volt);go(net,X)}
      else{/* the supply itself: capacitors, then everybody who takes it, in as many rows as the window likes */
        text(9,at+2,y-2.4,0,3.6,volt);if(amp)text(8,at+4+widthOf(volt)*3.6,y-2.4,0,2.5,amp);
        const M=new Map(),R2=[],src=new Set([part,coil0(i)]);for(const [r,p] of pads(i))if(!src.has(r)&&!f.way.has(r)&&!toGround(net).includes(r))(M.get(r)||M.set(r,[]).get(r)).push(p);
        const G=new Map();for(const [r,P] of M){const two=B.pins[B.ref.get(r)].length===2&&/^[RC]/.test(r),kid=B.rails.findIndex(z=>z[6]===k&&z[4]===r),key=kid>=0?r:two?r[0]:`${D.parts[r]?.[0]}|${P.length}`;(G.get(key)||G.set(key,[]).get(key)).push([r,P])}
        const items=[...G].flatMap(([key,Q])=>Q.length>3||key==='R'&&Q.length>2||Q.length>1&&Q[0][1].length>4?[Q]:Q.map(q=>[q])).map(Q=>{const rep=Q.find(q=>own.includes(q[0]))||Q.find(q=>chanOf(q[0])===A.ch)||Q[0],[r,P]=rep,kid=B.rails.findIndex(z=>z[6]===k&&z[4]===r),two=/^[RC]\d/.test(r)&&Q.length>1,o=B.pins[B.ref.get(r)].length===2&&beyond(r,P[0]),rows=two?[]:P.length>14?[[P[0],`и ещё ${P.length-1}`]]:P.map(p=>[p,(B.pins[B.ref.get(r)].find(q=>q[0]===p)[2]||'').replace(/[{}~]/g,'')]);
          const T=two?[`${Q.length} ${plural(Q.length,'деталь','детали','деталей')}`,uniq(Q.map(q=>valT(q[0]))).slice(0,3).join(', ')]:kid>=0?[role(r),`дальше ${VOLT(kid)}`]:[...cut(o!==undefined&&o!==false?partVal(r):role(r),25,2.5),...(o!==undefined&&o!==false&&!isGnd(o)?[`→ ${short(o)}`.slice(0,24)]:[])],more=Q.length>1&&!two?[`и ещё ${Q.length-1} ${Q.length===2?'такой':'таких'} же`]:[];
          return {r,P,rows,T:[...T,...more].slice(0,4),all:two?Q.map(q=>q[0]):0,Q,name:two?runs(Q.map(q=>q[0]))[0]+(Q.length>2?'…':''):r}});
        items.sort((a,b)=>rank(a.r)-rank(b.r)||b.P.length-a.P.length||a.r.length-b.r.length||(a.r<b.r?-1:1));for(const q of items){q.w=Math.max(17,...q.T.map(t=>widthOf(t)*2.5+4),widthOf(q.name)*3.2+4,...q.rows.map(z=>widthOf(z[0]+'  '+z[1])*2.4+4));q.h=5.2+q.T.length*3.2+Math.max(q.rows.length*3.7,3.7)+1.6}
        /* nothing but the next bead: it stands in the line */
        if(items.length===1&&!shunts(i,1).length&&B.pins[B.ref.get(items[0].r)].length===2){const q=items[0],X=at+widthOf(volt)*3.6+6,o=B.pins[B.ref.get(q.r)].find(z=>z[1]!==net);go(net,X);link(q.r,[X+2,y-3,X+14,y+3],pin=>{rect(X+2,y-2.6,12,5.2);pin(q.P[0],net,X,y,X+2,y);pin(o[0],o[1],X+16,y,X+14,y);text(1,X+8,y-4.4,1,3,q.r);text(2,X+8,y+6.4,1,2.5,role(q.r))});text(8,X+18,y+.9,0,2.6,'дальше '+short(o[1]));wide=Math.max(wide,X+22+widthOf('дальше '+short(o[1]))*2.6);top+=24;continue}
        const S=shunts(i,1),sw=S.map(R=>{const rs=runs(R);return Math.max(widthOf(rs[0]+(rs.length>1?' и ещё 99':''))*2.7,widthOf(`${R.length} × ${valT(R[0])}`)*2.7)+7}),blocks=[...S.map((R,j)=>({S:R,w:sw[j]-5,h:15})),...items];
        /* rows: the widest scale wins */
        const lay=W=>{const O=[[]];let a=at+5,m=0;for(const b of blocks){const w=b.w+(b.S?5:9);if(a+w>W&&O.at(-1).length){O.push([]);a=at+5}b.x=a;O.at(-1).push(b);a+=w;m=Math.max(m,a)}const H=O.reduce((s,R)=>s+Math.max(...R.map(b=>b.h))+6,0);return {O,w:Math.max(m,at+12),h:H+12}};
        let best=null;for(let W=at+40;W<at+620;W+=12){const q=lay(W),s=Math.min(aspect/q.w,1/(q.h*N.length));if(!best||s>best.s+1e-9)best={s,W}}const {O}=lay(best.W);let Y=y,ends=[];O.forEach((R,j)=>{const xs=R.map(b=>b.x),X1=R.at(-1).x,x0=j?at+2:at;
          if(j){f.dots.push([cl(net),at+2,ends.at(-1)]);wire(net,d+Y-y,at+2,ends.at(-1),at+2,Y)}ends.push(Y);if(X1>x0)wire(net,d+Y-y,x0,Y,X1,Y);
          for(const b of R){const lead=[...(j?[[at,y,at+2,y],[at+2,y,at+2,Y]]:[]),[x0,Y,b.x,Y]];if(b!==R.at(-1)||j)f.dots.push([cl(net),b.x,Y]);if(b.S){hang(b.S,b.x,Y,net);for(const r of b.S)f.way.set(r,lead);continue}
            const X=b.x+5,Y0=Y+2.4,yr=q=>Y0+5.2+b.T.length*3.2+2.2+q*3.7,n0=Math.max(1,b.rows.length);wire(net,d+b.x-at+Y-y,b.x,Y,b.x,yr(n0-1));
            sym(b.r,[X,Y0,X+b.w,Y0+b.h],pin=>{rect(X,Y0,b.w,b.h);text(1,X+b.w/2,Y0+4,1,3.2,b.name);b.T.forEach((t,z)=>text(2,X+b.w/2,Y0+7.4+z*3.2,1,2.5,t));if(!b.rows.length)pin(b.P[0],net,b.x,yr(0),X,yr(0));const all=b.rows.length&&b.rows.length<b.P.length?b.P:null;b.rows.forEach(([p,t],z)=>{for(const q of all||[p]){pin(q,net,b.x,yr(z),X,yr(z));f.stub.set(`${b.r}.${q}`,[b.x,yr(z),X,yr(z)])}text(2,X+1.2,yr(z)+.9,0,2.4,`${p}  ${t}`)})},b.all);
            for(const r of b.all||[b.r])f.way.set(r,[...lead,[b.x,Y,b.x,yr(n0-1)]]),f.stub.has(`${r}.${b.P[0]}`)||f.stub.set(`${r}.${b.P[0]}`,[b.x,yr(0),X,yr(0)])}
          Y+=Math.max(...R.map(b=>b.h))+6});
        const fin=lay(best.W);wide=Math.max(wide,fin.w);top+=Math.max(fin.h,32)}}
    f.rows.push({n,path,chain})}
  f.w=wide+4;f.h=top+2;return {f,C}}
const coil0=k=>coilOf(k)||B.rails[k][4];
/* from the slot to one part: the wires and the parts they go through */
function supplyWay(f,p,own){const r=refAt(p),o={segs:[...f.way.get(r)||[]],syms:new Set()};for(const q of f.rows)if(own.includes(q.n)){const i=q.chain.findIndex(c=>c[1]===r),end=i<0?1e9:f.syms[q.chain[i][0]][0]+.1;for(const s of q.path)if(s[2]<=end)o.segs.push(s);for(const [j] of q.chain)if(f.syms[j][0]<=end)o.syms.add(j)}o.segs.sort((a,b)=>a[0]-b[0]);return o}
/* the page of the book. Called when a supply is opened and when a part is chosen that the drawing shows only by another of its kind */
function supplyPage(N,own=[],w=950,h=380){const P=B.book.pages;B.SP??=P.push(['Схема питания','#supply',0,[],{},0])-1;const {f,C}=supplySheet(N,own,w/h),q=P[B.SP];q[3]=C;q.sup=N;q.up=new Set(N.flatMap(n=>supNets(B.rail.get(n))).filter(n=>!N.includes(n)));B.book.files['#supply']=f;return B.SP}
