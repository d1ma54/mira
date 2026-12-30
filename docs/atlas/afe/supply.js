/* A supply on the sheet: which nets and parts belong to it, from the slot through every bead and regulator to the chips that take it, also behind the last beads.
   The drawing itself is made in leaf.js: frames cut out of the KiCad sheets (nets.py), nothing is drawn by hand. One page of the book, made anew for every supply. */
const VOLT=k=>B.rails[k][2];
/* the rails from the slot down to rail k and the switched wire of a converter */
function upTo(k){const L=[];for(let i=k;i>=0;i=B.rails[i][6])L.unshift(i);return L}
const coilOf=k=>B.rails[k][5]==='buck'?refOf(B.rails[k][8][0]):'',swOf=k=>{const c=coilOf(k);return c?B.pins[B.ref.get(c)].find(q=>q[1]!==B.rails[k][0])[1]:-1};
const supNets=k=>upTo(k).flatMap(i=>[B.rails[i][0],swOf(i)]).filter(n=>n>=0);
const isSup=N=>N.length>0&&N.every(n=>B.rail.has(n));
/* a bead is no end: what is open goes on behind it, down to the chips. The four wires of the slot stay as they are, their bead is the next step */
function behind(n){const k=B.rail.get(n);if(k===undefined)return [n];return [n,...(B.rails[k][5]==='slot'?[]:B.rails.flatMap((r,i)=>r[6]===k&&r[5]==='bead'?behind(r[0]):[]))]}
const onward=N=>isSup(N)?uniq(N.flatMap(behind)):N;

/* a page of the book with its symbols found by the drawn piece of wire (isle) they hang on */
function sheetOf(k){const p=B.book.pages[k],f=B.book.files[p[1]];if(p.sup0)return p.sup0;const on=new Map(),nets=new Map(),wires=new Map(),put=(M,k,v)=>(M.get(k)||M.set(k,[]).get(k)).push(v);
  f.syms.forEach((s,j)=>{for(const q of s[8]){put(on,q[6],[j,q]);nets.set(q[6],p[3][q[1]])}});for(const w of f.wires){put(wires,w[2],w);nets.set(w[2],p[3][w[0]])}
  return p.sup0={k,p,f,on,nets,wires,ref:j=>f.refs[j]?shiftRef(f.refs[j],p[2]):'',flag:j=>!f.refs[j]&&f.syms[j][7].some(t=>f.texts[t][6]==='PWR_FLAG'),str:i=>f.reft.has(i)?shiftRef(f.texts[i][6],p[2]):f.texts[i][6]}}
const small=r=>/^(C|R|D|FB|L)\d/.test(r)&&B.pins[B.ref.get(r)].length===2;
/* everything drawn together with one piece of wire. open: wires that are followed through beads, go: parts shown with all that is around them (a regulator with its divider) */
function cutOut(S,first,open,go){const isles=new Set(),syms=new Set(),gnd=new Set(),Q=[...first];let more=1;
  while(more){more=0;while(Q.length){const i=Q.pop();if(isles.has(i))continue;isles.add(i);for(const [j] of S.on.get(i)||[])if(!S.flag(j)&&!syms.has(j)){syms.add(j);const r=S.ref(j);if(r)for(const q of S.f.syms[j][8]){const n=S.nets.get(q[6]);if(n===undefined)continue;if(isGnd(n))gnd.add(q[6]);else if(open.has(n)&&(small(r)||go.has(r)))Q.push(q[6])}}}
    for(const j of syms){const r=S.ref(j);if(r&&(small(r)||go.has(r)))for(const q of S.f.syms[j][8]){const n=S.nets.get(q[6]);if(n===undefined||isGnd(n)||B.rail.has(n)||isles.has(q[6]))continue;if((S.on.get(q[6])||[]).every(([i])=>{const x=S.ref(i);return !x||small(x)||go.has(x)||syms.has(i)})){Q.push(q[6]);more=1}}}}
  return {S,isles,syms,gnd}}

/* the whole drawing for the supplies N. own: parts asked for, they decide which of the sixteen channels is shown */
/* parts outside the channel sheets that also belong to one channel each (its register, its input to the oscilloscope): number -> channel */
const seats=N=>{const M=new Map();for(const n of N)for(const [w,i] of B.steps[n]||[])for(const [,R] of B.walks[w][i][6]?.c||[])if(new Set(R).size===16)R.forEach((r,c)=>M.set(r,c));return M};
function flowOf(f,C,segs,cl,far,top,N,roots,fs=0,seed=null){const key=(x,y)=>Math.round(x*50)+' '+Math.round(y*50),pts=new Map(),add=(x,y)=>pts.set(key(x,y),[x,y]);for(const s of segs){add(s[1],s[2]);add(s[3],s[4])}for(const s of f.syms)for(const q of s[8])add(q[2],q[3]);
  /* cut the wires where another one meets them, the same piece once */
  const all=[...pts.values()],cut=new Map();for(const [n,a,b,c,d] of segs){const on=all.filter(([x,y])=>Math.abs((c-a)*(y-b)-(d-b)*(x-a))<.03*Math.hypot(c-a,d-b)&&x>=Math.min(a,c)-.02&&x<=Math.max(a,c)+.02&&y>=Math.min(b,d)-.02&&y<=Math.max(b,d)+.02).sort((p,q)=>Math.hypot(p[0]-a,p[1]-b)-Math.hypot(q[0]-a,q[1]-b));
    for(let i=0;i+1<on.length;i++){const k=[key(...on[i]),key(...on[i+1])];if(k[0]===k[1])continue;const id=[n,...k.sort()].join();if(!cut.has(id))cut.set(id,[n,...on[i],...on[i+1]])}}
  const E=[...cut.values()],G=new Map(),at=(n,x,y)=>n+'@'+key(x,y),link=(a,b,l,s)=>{(G.get(a)||G.set(a,[]).get(a)).push([b,l,s]);(G.get(b)||G.set(b,[]).get(b)).push([a,l,s])},net=q=>C[q[1]];E.forEach((s,i)=>link(at(s[0],s[1],s[2]),at(s[0],s[3],s[4]),Math.hypot(s[1]-s[3],s[2]-s[4]),i));
  /* the same wire goes on in another frame under its name */
  for(const [n,x,y] of f.hops||[])if(pts.has(key(x,y)))link(at(n,x,y),n+'@hub',500,null);
  /* through beads, regulators and coils of the tree */
  const open=new Set(seed?N:[...N,...N.flatMap(n=>B.rails[B.rail.get(n)][5]==='slot'?B.rails.filter(r=>r[6]===B.rail.get(n)).flatMap(r=>behind(r[0])):[]),...roots.flatMap(n=>supNets(B.rail.get(n)))]),pass=new Set();for(const n of open){const k=B.rail.get(n);if(k===undefined)continue;if(B.rails[k][6]>=0)pass.add(B.rails[k][4]);if(coilOf(k))pass.add(coilOf(k))}
  f.syms.forEach((s,j)=>{if(pass.has(f.refs[j])){const Q=s[8].filter(q=>open.has(net(q)));for(const a of Q)for(const b of Q)if(net(a)!==net(b))link(at(net(a),a[2],a[3]),at(net(b),b[2],b[3]),5,-1-j)}});
  const dist=new Map(),from=new Map(),H=[];f.syms.forEach((s,j)=>{if(seed||f.refs[j]==='J101')for(const q of s[8]){if(seed&&!seed.has(f.refs[j]+'.'+q[0]))continue;const a=at(net(q),q[2],q[3]);dist.set(a,0);H.push([0,a])}});while(H.length){let m=0;for(let i=1;i<H.length;i++)if(H[i][0]<H[m][0])m=i;const [d,a]=H.splice(m,1)[0];if(d>dist.get(a))continue;for(const [b,l,s] of G.get(a)||[])if(d+l<(dist.get(b)??1e9)-1e-6){dist.set(b,d+l);from.set(b,[a,s]);H.push([d+l,b])}}
  f.back=(r,ok)=>{const o={segs:new Set(),syms:new Set()};f.syms.forEach((s,j)=>{if(f.refs[j]===r)for(const q of s[8])if(ok(q,net(q))){let a=at(net(q),q[2],q[3]);while(from.has(a)){const [b,s]=from.get(a);if(s>=0&&s!==null)o.segs.add(s);else if(s!==null)o.syms.add(-1-s);a=b}}});return o};
  const run=new Set();f.syms.forEach((s,j)=>{const r=f.refs[j];if(r&&r!=='J101'&&(seed||!small(r)||pass.has(r)))for(const i of f.back(r,(q,n)=>open.has(n)).segs)run.add(i)});
  const ink=n=>cl(n);f.wires=E.map((s,i)=>{const a=dist.get(at(s[0],s[1],s[2])),b=dist.get(at(s[0],s[3],s[4])),turn=a>b;return [ink(s[0]),run.has(i)?Math.min(a,b):-1,0,...(turn?[s[3],s[4],s[1],s[2]]:s.slice(1))]});
  const deg=new Map();for(const s of E)for(const e of [at(s[0],s[1],s[2]),at(s[0],s[3],s[4])])deg.set(e,(deg.get(e)||0)+1);for(const [e,c] of deg)if(c>2){const [n,p]=e.split('@'),[x,y]=pts.get(p);f.dots.push([cl(+n),x,y])}
  f.reach=(r,n)=>f.syms.some((s,j)=>f.refs[j]===r&&s[8].some(q=>net(q)===n&&dist.has(at(n,q[2],q[3]))));
  /* a name that is read in the whole drawing and still touches something moves to the freest place at its part */
  if(fs){const pad=fs*.32,word=t=>f.texts[f.texts.indexOf(t)+0]===t&&t[8],box=(t,x=t[1],y=t[2],u=t[3])=>{const q=t[7]===1&&t[8],w=q&&widthOf(q[6])*q[5]>widthOf(t[6])*t[5]?q:t,b=textBox([t[0],x,y,u,0,w[5],w[6]]),c=textBox([t[0],x,y,u,...t.slice(4)]);return [b[0]-pad,c[1],b[2]+pad,c[3]+fs*(q?1.3:.33)]},W=f.wires.map(w=>[Math.min(w[3],w[5])-.4,Math.min(w[4],w[6])-.4,Math.max(w[3],w[5])+.4,Math.max(w[4],w[6])+.4]),shown=f.texts.filter(t=>t[7]!==2&&(t[7]||t[5]>=fs/2)),
    cost=(b,t)=>[...W,...W,...W,...f.syms,...shown.filter(q=>q!==t).map(q=>q[7]?box(q):textBox(q))].reduce((a,u)=>{const w=Math.min(b[2],u[2])-Math.max(b[0],u[0]),h=Math.min(b[3],u[3])-Math.max(b[1],u[1]);return w>0&&h>0?a+w*h+.5:a},0);
    for(const s of f.syms){const t=s[7].map(i=>f.texts[i]).find(t=>t[7]===1);if(t)t[8]=s[7].map(i=>f.texts[i]).find(t=>t[7]===2)}f.syms.forEach((s,j)=>{const t=s[7].map(i=>f.texts[i]).find(t=>t[7]===1);if(!t)return;const now=cost(box(t),t);if(!now||t[2]>s[1]&&t[2]<s[3]&&t[3]===1)return;const up=s[1]-fs*(t[8]?1.54:.4),dn=s[3]+fs*.98,mid=(s[1]+s[3])/2+fs*.35,c=(s[0]+s[2])/2,X=[[s[0]+pad,0],[c,1],[s[2]-pad,2],[c+pad+.6,0],[c-pad-.6,2]],Q=[...[up,dn,up-fs*.7,dn+fs*.7,up-fs*1.4,dn+fs*1.4].flatMap((y,z)=>X.map(([x,u])=>[x,y,u,z>1?z*.6:0])),[s[2]+pad+.6,mid-(t[8]?fs*.55:0),0,0],[s[0]-pad-.6,mid-(t[8]?fs*.55:0),2,0]];
      const best=Q.map(q=>[cost(box(t,q[0],q[1],q[2]),t)+q[3],q]).sort((a,b)=>a[0]-b[0])[0];if(best[0]<now){[t[1],t[2],t[3]]=best[1];if(t[8])Object.assign(t[8],{1:t[1],2:t[2]+fs*1.14,3:t[3]});let y=t[2]>s[3]?t[2]+fs*.35:t[2]-fs*1.05;const low=t[2]>s[3];for(const i of s[7]){const q=f.texts[i],[a,b]=[textBox(q),textBox(t)];if(q!==t&&q!==t[8]&&!q[4]&&a[0]<b[2]&&b[0]<a[2]&&a[1]<b[3]&&b[1]<a[3]){q[2]=low?y+q[5]:y;y+=low?q[5]*1.2:-q[5]*1.2}}}})}
  /* the line under a bunch of small parts: never on a wire, a part or another name. The nearest free place wins */
  if(fs)for(const [j,s] of f.syms.entries()){if(f.solo?.some(([a,b])=>j>=a&&j<b))continue;const G=new Map();for(const i of s[7]){const t=f.texts[i];if(t[7]===4&&t[9]!==undefined)(G.get(t[9])||G.set(t[9],[]).get(t[9])).push(t)}
    for(const T of G.values()){const b=T.map(textBox).reduce((a,c)=>grow(a,...c),none()),m=fs*.08,near=(r,d=fs*7)=>r[0]<b[2]+d&&r[2]>b[0]-d&&r[1]<b[3]+d&&r[3]>b[1]-d,O=[];for(const w of f.wires)for(let i=3;i+3<w.length;i+=2){const r=[Math.min(w[i],w[i+2]),Math.min(w[i+1],w[i+3]),Math.max(w[i],w[i+2]),Math.max(w[i+1],w[i+3])];if(near(r))O.push([r,m,1])}for(const q of f.syms)if(near(q))O.push([q,.1,3]);for(const t of f.texts)if(!T.includes(t)&&!t[4]){const r=textBox(t);if(near(r))O.push([r,.1,9])}
      const bad=(x,y)=>O.reduce((n,[r,e,z])=>n+z*(r[0]<b[2]+x+e&&r[2]>b[0]+x-e&&r[1]<b[3]+y+e&&r[3]>b[1]+y-e),0);let best=[bad(0,0)*1e3,0,0];for(let y=-7;y<=9&&best[0]>=1e3;y++)for(let x=-4;x<=8;x++){const dx=x*fs*.3,dy=y*fs*.25,c=bad(dx,dy)*1e3+Math.hypot(dx,dy)*(y<0?1.3:1);if(c<best[0])best=[c,dx,dy]}for(const t of T){t[1]+=best[1];t[2]+=best[2]}}}
  /* a frame round the parts of one channel, with the words that there are sixteen */
  for(const [lots,name] of [...f.rooms||[],...(f.solo?[[f.solo,w=>[`${f.solo.length} резисторов держат выводы микросхем в нужном состоянии`,`${f.solo.length} резисторов держат выводы`].find(t=>widthOf(t)<=w)||`${f.solo.length} резисторов`]]:[])]){const X=none();for(const [a,b] of lots)for(let j=a;j<b;j++){grow(X,...f.syms[j].slice(0,4));for(const i of f.syms[j][7])if(!f.texts[i][4])grow(X,...textBox(f.texts[i]))}if(X[0]>1e8)continue;const s=Math.max(3,fs*1.05),w=name((X[2]-X[0])/s);X[2]=Math.max(X[2],X[0]+widthOf(w)*s);f.texts.push([9,X[0],X[3]+s*1.5+2,0,0,s,w,3]);(f.frames||=[]).push([X[0]-2.5,X[1]-2.5,X[2]+2.5,X[3]+s*2+2.5])}
  /* a margin on every side */
  const b=none();for(const q of f.frames||[])grow(b,...q);for(const s of f.syms)grow(b,...s.slice(0,4));for(const t of f.texts)grow(b,...textBox(t));for(const w of f.wires)for(let i=3;i<w.length;i+=2)grow(b,w[i],w[i+1]);const dx=4-b[0],dy=4-b[1];
  for(const s of f.shapes){if(s[3]===0)for(let z=4;z<s.length;z+=2){s[z]+=dx;s[z+1]+=dy}else{s[4]+=dx;s[5]+=dy;if(s[3]===3){s[s.length-2]+=dx;s[s.length-1]+=dy}}}for(const t of f.texts){t[1]+=dx;t[2]+=dy}for(const w of f.wires)for(let i=3;i<w.length;i+=2){w[i]+=dx;w[i+1]+=dy}for(const d of f.dots){d[1]+=dx;d[2]+=dy}for(const q of f.frames||[]){q[0]+=dx;q[2]+=dx;q[1]+=dy;q[3]+=dy}
  /* the graph keeps its own coordinates, the ways are asked for by number */
  const place=f.back;f.syms=f.syms.map(s=>s);const old=f.syms;f.syms=old.map(s=>[s[0]+dx,s[1]+dy,s[2]+dx,s[3]+dy,...s.slice(4,8),s[8].map(q=>[q[0],q[1],q[2]+dx,q[3]+dy,q[4]+dx,q[5]+dy,q[6]])]);
  const steps=(r,ok)=>{const o={segs:new Set(),syms:new Set()};old.forEach((s,j)=>{if(f.refs[j]===r)for(const q of s[8])if(ok(q,net(q))){let a=at(net(q),q[2],q[3]);while(from.has(a)){const [b,z]=from.get(a);if(z>=0&&z!==null)o.segs.add(z);else if(z!==null)o.syms.add(-1-z);a=b}}});return o};f.back=steps;f.reach=(r,n)=>old.some((s,j)=>f.refs[j]===r&&s[8].some(q=>net(q)===n&&dist.has(at(n,q[2],q[3]))));
  for(const n of roots){const k=B.rail.get(n),L=upTo(k);for(const i of L)f.refs.forEach((r,j)=>{if(r===B.rails[i][4]||r&&r===coilOf(i))f.main.add(j)})}
  f.w=b[2]-b[0]+8;f.h=b[3]-b[1]+8;return {f,C}}
/* from the slot to one part: the wires and the parts they go through */
function supplyWay(f,p,own){const {segs,syms}=f.back(refAt(p),(q,n)=>own.includes(n)),J=f.refs.indexOf('J101');if(J>=0)syms.add(J);return {segs:[...segs].map(i=>f.wires[i]).sort((a,b)=>a[1]-b[1]).map(w=>w.slice(3)),syms}}
/* wires of a step; a supply among them is shown only as far as its own piece of wire goes */
const isStep=N=>N.length>0&&!N.every(n=>B.rail.has(n))&&!N.some(isGnd);

/* the ground goes to a thousand pins: no schematic shows it. The board from its edge does: two of the eight layers are nothing but ground */
const isGround=N=>N.length===1&&isGnd(N[0]);
function groundSheet(n){const f={w:0,h:0,shapes:[],texts:[],wires:[],buses:[],syms:[],refs:[],dots:[],tags:[],boxes:[],reft:new Set(),main:new Set(),back:()=>({segs:new Set(),syms:new Set()}),reach:()=>false},T=(x,y,s,t,a=0,b=3)=>f.texts.push([1,x,y,a,0,s,t,b]),rect=(x,y,w,h,fill=0)=>f.shapes.push([1,.25,fill,1,x,y,w,h]);
  const L=[['верх','детали и короткие дорожки'],['In1','сигналы'],['In2','земля, весь слой',1],['In3','питание'],['In4','питание и длинные сигналы'],['In5','земля, весь слой',1],['In6','сигналы'],['низ','детали и короткие дорожки']],y=i=>24+i*9,x0=20,x1=118;
  T(x0,5,4.6,'Плата с торца: восемь слоёв меди');L.forEach(([a,b,g],i)=>{T(x0-2,y(i)+1.3,3.9,a,2);T(x1+3,y(i)+1.3,3.9,b,0,g?3:2);if(g)for(const d of [-.7,0,.7])f.wires.push([0,-1,0,x0,y(i)+d,x1,y(i)+d]);else rect(x0,y(i)-.35,x1-x0,.7,1)});
  for(const [x,up,t] of [[34,1,'микросхема'],[62,1,'конденсатор'],[90,0,'микросхема']]){const w=t.length*2.3;rect(x-4,up?y(0)-7:y(7)+1.2,w,5.8,1);T(x-3,up?y(0)-2.9:y(7)+5.3,3.6,t,0,2);f.wires.push([0,-1,0,x,up?y(0)-1.2:y(7)+1.2,x,up?y(5):y(2)]);for(const i of [2,5])f.dots.push([0,x,y(i)])}
  T(x0,y(7)+13.5,3.9,'Красный столбик — переход: от вывода детали сразу вниз, в оба слоя земли',0,2);f.w=x1+66;f.h=y(7)+18;return {f,C:[n]}}
function supplyPage(N,own=[],w=950,h=380){const P=B.book.pages;B.SP??=P.push(['Лист KiCad','#supply',0,[],{},0])-1;if(isGround(N)){const {f,C}=groundSheet(N[0]),q=P[B.SP];q[3]=C;q.sup=N;q.up=new Set();B.book.files['#supply']=f;return B.SP}
  const D=leafSheet(N,own,w,h); const {f,C}=D,q=P[B.SP];q[3]=C;q.sup=N;q.up=new Set(isStep(N)?[]:N.flatMap(n=>supNets(B.rail.get(n))).filter(n=>!N.includes(n)));B.book.files['#supply']=f;return B.SP}
