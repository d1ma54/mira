/* The schematic of one supply: from the slot through every bead and regulator to the chips that take it, also behind the last beads.
   Nothing here is drawn by hand: symbols, pins, values and wires are cut out of the KiCad sheets (nets.py) and put side by side in the order of the current.
   Only empty places are squeezed and symbols are moved apart where two names lie on each other. One page of the book, made anew for every supply. */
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

/* clamp diodes stand in two columns left and right of one wire, one below the other: bring every pair to one height */
function pairUp(D,L){const Q=D.filter(d=>/^D\d/.test(d.r)&&d.s[8].length===3);if(Q.length<4)return;const mid=Q.reduce((s,d)=>s+d.s[0],0)/Q.length,A=Q.filter(d=>d.s[0]<mid).sort((a,b)=>a.s[1]-b.s[1]),R=Q.filter(d=>d.s[0]>=mid).sort((a,b)=>a.s[1]-b.s[1]);
  const pinY=z=>(z.s[8].find(q=>q[0]==='2')||z.s[8][0])[3],y0=pinY(A[0]);[...A.map((d,i)=>[d,i]),...R.map((d,i)=>[d,i])].forEach(([d,i])=>{const dy=y0+i*17.6-pinY(d);const mine=D.filter(z=>!z.r&&z.s[8].some(q=>d.s[8].some(e=>Math.hypot(e[2]-q[2],e[3]-q[3])<8&&e[1]===q[1])));for(const z of [d,...mine]){z.s=[z.s[0],z.s[1]+dy,z.s[2],z.s[3]+dy,...z.s.slice(4,8),z.s[8].map(q=>[q[0],q[1],q[2],q[3]+dy,q[4],q[5]+dy,q[6]])];z.body=[z.body[0],z.body[1]+dy,z.body[2],z.body[3]+dy];z.T=z.T.map(t=>[t[0],t[1],t[2]+dy,...t.slice(3)]);z.dy=(z.dy||0)+dy}
    for(const w of L)if(d.s[8].some(e=>isGndAt(w)&&[[w[1],w[2]],[w[3],w[4]]].some(([x,y])=>Math.hypot(x-e[2],y+dy-e[3])<8))){w[2]+=dy;w[4]+=dy}});
  const pin=A.map(d=>d.s[8].find(q=>q[0]==='2')||d.s[8][0]),x=Math.max(...pin.map(q=>q[2])),end=Math.max(...pin.map(q=>q[3]));for(const w of L)if(w[0]!==undefined&&!isGndAt(w)&&Math.abs(w[1]-w[3])<.01&&Math.abs(w[1]-x)<6){const z=Math.max(end,...L.filter(v=>v[0]===w[0]&&v[2]===v[4]&&Math.min(v[1],v[3])<=w[1]&&Math.max(v[1],v[3])>=w[1]).map(v=>v[2]).filter(y=>y<=end+1));w[2]=Math.min(w[2],z);w[4]=Math.min(w[4],z)}}
const isGndAt=w=>isGnd(w[0]);

/* one piece as a small drawing of its own: own coordinates, no holes, no name on another */
function pieceOf({S,isles,syms,gnd},feeds,named=[]){const {f,p}=S,o={S,syms:[],wires:[],texts:[],dots:[],ports:[],notes:[]},J=[...syms],key=(x,y)=>x.toFixed(2)+' '+y.toFixed(2);
  for(const i of gnd)for(const [j] of S.on.get(i)||[])if(!S.ref(j)&&!S.flag(j)&&!syms.has(j)){syms.add(j);J.push(j)}
  /* where the supply comes in: the arrow with its name becomes the end of the drawn wire, one for every piece of wire */
  const gone=new Set(),W=[...isles,...gnd].flatMap(i=>S.wires.get(i)||[]).map(w=>[p[3][w[0]],...w.slice(3)]).flatMap(w=>{const r=[];for(let i=1;i+3<w.length;i+=2)r.push([w[0],w[i],w[i+1],w[i+2],w[i+3]]);return r});
  for(const n of feeds)for(const i of isles)if(S.nets.get(i)===n){const A=(S.on.get(i)||[]).filter(([j])=>!S.ref(j)&&!S.flag(j)).map(([j,q])=>{gone.add(j);return [q[2],q[3]]});if(A.length){A.sort((a,b)=>a[0]-b[0]||a[1]-b[1]);o.ports.push({n,x:A[0][0],y:A[0][1],all:A})}
    else{const q=(S.on.get(i)||[]).find(([j])=>syms.has(j))?.[1];const t=f.tags.find(t=>t[2]===i&&p[3][t[0]]===n);if(q)o.ports.push({n,x:q[2],y:q[3],all:[[q[2],q[3]]],tag:t?.[1]})}}
  for(const n of named)for(const i of isles)if(S.nets.get(i)===n)for(const [j] of S.on.get(i)||[])if(!S.ref(j)&&!S.flag(j))gone.add(j);
  /* ends of wires that lead to nothing shown here are cut back */
  const keep=new Set();for(const j of J)if(!gone.has(j))for(const q of f.syms[j][8])keep.add(key(q[2],q[3]));for(const q of o.ports)keep.add(key(q.x,q.y));
  let L=W;for(let again=1;again;){again=0;const deg=new Map();for(const w of L)for(const e of [key(w[1],w[2]),key(w[3],w[4])])deg.set(e,(deg.get(e)||0)+1);const M=L.filter(w=>[key(w[1],w[2]),key(w[3],w[4])].every(e=>deg.get(e)>1||keep.has(e)));if(M.length<L.length){L=M;again=1}}
  /* a ground arrow that lost its wire goes too */
  const used=new Set(L.flatMap(w=>[key(w[1],w[2]),key(w[3],w[4])]));const G=J.filter(j=>!gone.has(j)&&(S.ref(j)||f.syms[j][8].some(q=>used.has(key(q[2],q[3]))||J.some(i=>i!==j&&S.ref(i)&&f.syms[i][8].some(z=>key(z[2],z[3])===key(q[2],q[3]))))));
  const D=G.map(j=>{const s0=f.syms[j],s=[...grow(s0.slice(0,4),...none().map((v,i)=>s0[8].length?Math[i<2?'min':'max'](...s0[8].flatMap(q=>[q[2+i%2],q[4+i%2]])):s0[i])),...s0.slice(4)],r=S.ref(j),body=none(),ps=new Set(s[8].map(q=>q.slice(2,6).join()));for(let i=s[5];i<s[6];i++){const a=f.shapes[i],n=a.slice(4);if(a[3]===1)grow(body,n[0],n[1],n[0]+n[2],n[1]+n[3]);else if(a[3]===3)grow(body,Math.min(n[0],n.at(-2)),n[1]-n[3],Math.max(n[0],n.at(-2)),n[1]);else if(a[3]===0&&s[8].length<3)for(let z=0;z<n.length;z+=2)grow(body,n[z],n[z+1])}
    if(body[0]>1e8)grow(body,...s.slice(0,4));const chip=r&&!small(r)&&s[8].length>2,T=s[7].map(i=>{const t=[...f.texts[i]],big=t[5]>1.5;t[6]=S.str(i);if(big)t[5]*=1.3;return {t,big}}),tight=T.some((q,i)=>!q.big&&T.some((z,h)=>{if(h>=i||z.big)return 0;const [a,b]=[q,z].map(v=>textBox([...v.t.slice(0,5),v.t[5]*1.25,v.t[6]]));return a[0]<b[2]&&b[0]<a[2]&&a[1]<b[3]&&b[1]<a[3]}));for(const q of T)if(!q.big&&!tight)q.t[5]*=/^[A-Z]?\d+$/.test(q.t[6])&&q.t[6].length>2?1.05:1.25;
    if(r&&!T.some(q=>q.t[6].startsWith(r)))T.push({t:[1,0,-1e4,0,0,2.2,r],big:1});
    if(chip){const H=T.filter(q=>q.big&&!q.t[4]&&q.t[6].length>1).sort((a,b)=>a.t[2]-b.t[2]),mid=body[2]-body[0]>33&&body[3]-body[1]>25;for(const q of H)q.t[5]=2.2;const wd=Math.max(...H.map(q=>widthOf(q.t[6])*2.2)),P=[0,1].map(u=>s[8].filter(q=>Math.abs(q[2]-q[4])<.1&&(u?q[3]>q[5]+.1:q[3]<q[5]-.1)).map(q=>q[2])),free=(u,x)=>P[u].every(p=>p<x-.4||p>x+wd+.4);
      const at=[[0,body[0]],[1,body[0]],[1,P[1].length?Math.max(...P[1])+1:body[0]],[0,P[0].length?Math.max(...P[0])+1:body[0]]].find(([u,x])=>free(u,x))||[1,body[2]+1];H.forEach((q,z)=>Object.assign(q.t,mid?{1:(body[0]+body[2])/2,2:(body[1]+body[3])/2+z*3,3:1}:at[0]?{1:at[1],2:body[3]+2.6+z*2.6,3:0}:{1:at[1],2:body[1]-1-(H.length-1-z)*2.6,3:0}))}
    /* the two lines beside a small standing part start at its body */
    else if(r&&s[3]-s[1]>s[2]-s[0]){const H=T.filter(q=>q.big).sort((a,b)=>a.t[2]-b.t[2]),mid=(s[1]+s[3])/2;H.forEach((q,z)=>Object.assign(q.t,{1:body[2]+.8,2:mid+.9+(z-(H.length-1)/2)*2.7,3:0}))}
    else if(r){const H=T.filter(q=>q.big).sort((a,b)=>a.t[2]-b.t[2]),low=L.some(w=>w[2]===w[4]&&w[2]<body[1]&&w[2]>body[1]-5&&Math.min(w[1],w[3])<body[2]&&Math.max(w[1],w[3])>body[0])?1:0;H.forEach((q,z)=>Object.assign(q.t,{1:(body[0]+body[2])/2,2:z+low?body[3]+3+(z+low-1)*2.6:body[1]-1.1,3:1}))}
    return {j,s,r,body,T:T.map(q=>q.t)}});
  /* names of wires that go on elsewhere */
  for(const d of D)if(d.r&&small(d.r))for(const q of d.s[8]){const n=S.nets.get(q[6]);if(n===undefined||isGnd(n)||isles.has(q[6])||o.ports.some(z=>z.x===q[2]&&z.y===q[3]))continue;const up=Math.abs(q[2]-q[4])<.1;d.T.push(up?[8,q[2],q[3]+(q[3]>q[5]?2.3:-.8),1,0,1.9,nick(n)]:[8,q[2]+(q[2]<q[4]?-.8:.8),q[3]+.6,q[2]>q[4]?0:2,0,1.9,nick(n)])}
  /* squeeze: along one axis every symbol stays rigid, the space between two of them becomes what their names need */
  const lies=d=>d.r&&small(d.r)?d.s[2]-d.s[0]>d.s[3]-d.s[1]?0:-1:-1,axis=a=>{const b=1-a,R=[];
    for(const d of D){const m=(d.s[a]+d.s[a+2])/2,X=[d.s.slice(0,4),...d.T.map(textBox)];lies(d)===a?R.push([m,m,X]):R.push([d.s[a],d.s[a+2],X])}
    for(const w of L){for(const z of [w[1+a],w[3+a]])R.push([z,z,[]]);if(Math.abs(w[1+a]-w[3+a])<.01)R.push([w[1+a],w[1+a],[[Math.min(w[1],w[3])+.3,Math.min(w[2],w[4])+.3,Math.max(w[1],w[3])-.3,Math.max(w[2],w[4])-.3].map((v,i)=>i%2===a?w[1+a]:v)]])}for(const q of o.ports)R.push([a?q.y:q.x,a?q.y:q.x,[]]);R.sort((x,y)=>x[0]-y[0]||x[1]-y[1]);
    const M=[];for(const r of R){const l=M.at(-1);if(l&&r[0]<=l[1]+.02){l[1]=Math.max(l[1],r[1]);l[2].push(...r[2])}else M.push([r[0],r[1],[...r[2]]])}
    const to=[];M.forEach((m,i)=>{if(!i){to.push(0);return}const pr=M[i-1],gap=m[0]-pr[1];let at=to[i-1]+pr[1]-pr[0]+Math.min(gap,a?4:3);
      for(let h=0;h<i;h++)for(const u of M[h][2])for(const v of m[2])if(u[b]<v[b+2]+.2&&v[b]<u[b+2]+.2)at=Math.max(at,to[h]+u[a+2]-M[h][0]+(u[a]===u[a+2]&&v[a]===v[a+2]?0:.9)+(m[0]-v[a]));to.push(at)});
    return z=>{let i=M.length-1;while(i&&M[i][0]>z+.01)i--;const m=M[i];if(z<=m[1]+.02||i===M.length-1)return to[i]+z-m[0];const n=M[i+1];return to[i]+m[1]-m[0]+(z-m[1])/(n[0]-m[1])*(to[i+1]-to[i]-m[1]+m[0])}};
  const extra=[],move=(fx,fy)=>{for(const d of D){const c=lies(d),h=(f,a)=>c===a?f((d.s[a]+d.s[a+2])/2)-(d.s[a]+d.s[a+2])/2:f(d.s[a])-d.s[a],dx=h(fx,0),dy=h(fy,1);
    if(c>=0)for(const q of d.s[8]){const X=fx(q[2]),Y=fy(q[3]),x=q[2]+dx,y=q[3]+dy;if(Math.hypot(X-x,Y-y)>.02&&(L.some(w=>[[w[1],w[2]],[w[3],w[4]]].some(e=>Math.abs(e[0]-q[2])<.02&&Math.abs(e[1]-q[3])<.02))||o.ports.some(z=>Math.abs(z.x-q[2])<.02&&Math.abs(z.y-q[3])<.02)||D.some(e=>e!==d&&e.s[8].some(z=>Math.abs(z[2]-q[2])<.02&&Math.abs(z[3]-q[3])<.02))))extra.push([p[3][q[1]],x,y,X,Y])}d.s=[d.s[0]+dx,d.s[1]+dy,d.s[2]+dx,d.s[3]+dy,...d.s.slice(4,8),d.s[8].map(q=>[q[0],q[1],q[2]+dx,q[3]+dy,q[4]+dx,q[5]+dy,q[6]])];d.body=[d.body[0]+dx,d.body[1]+dy,d.body[2]+dx,d.body[3]+dy];d.T=d.T.map(t=>[t[0],t[1]+dx,t[2]+dy,...t.slice(3)]);d.dx=(d.dx||0)+dx;d.dy=(d.dy||0)+dy}
    L=L.map(w=>[w[0],fx(w[1]),fy(w[2]),fx(w[3]),fy(w[4])]);for(const q of o.ports){q.x=fx(q.x);q.y=fy(q.y)}};
  const id=z=>z,flush=()=>{L.push(...extra.splice(0).filter(w=>w[0]!==undefined))};pairUp(D,L);move(axis(0),id);flush();move(id,axis(1));flush();const b=none();for(const d of D){grow(b,...d.s.slice(0,4));for(const t of d.T)grow(b,...textBox(t))}for(const w of L)grow(b,...w.slice(1));for(const q of o.ports)grow(b,q.x,q.y);move(x=>x-b[0],y=>y-b[1]);extra.length=0;
  o.syms=D;o.wires=L;o.w=b[2]-b[0];o.h=b[3]-b[1];return o}

/* the whole drawing for the supplies N. own: parts asked for, they decide which of the sixteen channels is shown */
function supplySheet(N,own,aspect,only){
  const f={w:0,h:0,shapes:[],texts:[],wires:[],buses:[],syms:[],refs:[],dots:[],tags:[],boxes:[],reft:new Set(),main:new Set()},C=[],cl=n=>{let i=C.indexOf(n);if(i<0)i=C.push(n)-1;return i},text=(ink,x,y,al,s,t)=>f.texts.push([ink,x,y,al,0,s,t])-1,segs=[],seg=(n,...p)=>{if(Math.hypot(p[0]-p[2],p[1]-p[3])>.01)segs.push([n,...p])};
  const P=B.book.pages,real=P.map((q,k)=>k).filter(k=>P[k][1]!=='#supply'&&B.book.files[P[k][1]].syms.length),ch=own.map(chanOf).find(c=>c>=0)??A.ch,roots=N.filter(n=>{const r=B.rails[B.rail.get(n)];return only&&r[5]!=='bead'||!N.includes(B.rails[r[6]]?.[0])}),here=real.filter(k=>P[k][1]!=='channel.kicad_sch'||P[k][2]===ch*100);
  const pinIsle=(r,ok)=>{for(const k of here){const S=sheetOf(k);for(let j=0;j<S.f.syms.length;j++)if(S.ref(j)===r)for(const q of S.f.syms[j][8])if(ok(q,S.nets.get(q[6])))return [S,q[6]]}return null};
  /* put a piece on the sheet */
  const lay=(o,X,Y)=>{for(const d of o.syms){const F=o.S.f,a=f.shapes.length,dx=X+d.dx,dy=Y+d.dy;for(let i=d.s[5];i<d.s[6];i++){const s=[...F.shapes[i]];if(s[3]===0)for(let z=4;z<s.length;z+=2){s[z]+=dx;s[z+1]+=dy}else if(s[3]===3){s[4]+=dx;s[5]+=dy;s[s.length-2]+=dx;s[s.length-1]+=dy}else{s[4]+=dx;s[5]+=dy}f.shapes.push(s)}
      const T=d.T.map(t=>f.texts.push([t[0],t[1]+X,t[2]+Y,...t.slice(3)])-1);f.syms.push([d.s[0]+X,d.s[1]+Y,d.s[2]+X,d.s[3]+Y,d.s[4],a,f.shapes.length,T,d.s[8].map(q=>[q[0],cl(o.S.p[3][q[1]]),q[2]+X,q[3]+Y,q[4]+X,q[5]+Y,0])]);f.refs.push(d.r)}
    for(const w of o.wires)seg(w[0],w[1]+X,w[2]+Y,w[3]+X,w[4]+Y)};
  let top=0,far=0;
  for(const n0 of roots){const k0=B.rail.get(n0),bead=B.rails[k0][5]==='slot'?B.rails.findIndex(r=>r[6]===k0):-1,over=B.rails[k0][6],/* a bead on the sheet of its chip hangs under the supply before it */hang=B.rails[k0][5]==='bead'&&over>=0&&B.rails[over][5]!=='slot',n=hang?B.rails[over][0]:bead<0?n0:B.rails[bead][0],k=B.rail.get(n),L=upTo(k),kids=hang?behind(n0):behind(n).slice(1),open=new Set([...supNets(k),...kids]),go=new Set([...L.slice(1).flatMap(i=>[B.rails[i][4],coilOf(i)]),...kids.map(m=>B.rails[B.rail.get(m)][4])].filter(Boolean)),done=new Set(),mark=c=>{for(const i of c.isles)done.add(c.S.k+' '+i)};
    /* the chain: a new piece begins where the sheet goes on under a name */
    const chain=[];let cur=null;const slot=B.rails[L[0]],[S0,i0]=pinIsle('J101',(q,m)=>m===slot[0]);
    L.forEach((i,z)=>{if(!z)return;const r=B.rails[i],up=B.rails[L[z-1]][0],g=pinIsle(r[4],(q,m)=>m===up);if(!cur||!(cur.S===g[0]&&cur.isles.has(g[1]))){cur={S:g[0],first:[g[1]],up,isles:new Set()};chain.push(cur)}
      const out=pinIsle(refOf(r[8][0]),(q,m)=>m===r[0]);cur.first.push(out[1]);const c=cutOut(cur.S,cur.first,new Set([B.rails[L[z-1]][0],r[0],swOf(i),...(cur.open||[])]),go);cur.open=[up,r[0],swOf(i),...(cur.open||[])];Object.assign(cur,c)});
    for(const c of chain)mark(c);
    /* the slot connector: its contacts with this voltage, cut out of the large symbol */
    let x=0;const y0=top,contacts=slot[8].map(q=>q.split('.')[1]).sort((a,b)=>a-b),hJ=contacts.length*2.54+2.54,parts=[];
    for(const c of chain){for(const j of [...c.syms])if(c.S.ref(j)==='J101')c.syms.delete(j);const o=pieceOf(c,[c.up],[...open].filter(m=>!kids.includes(m)));o.up=c.up;parts.push(o)}
    const feed=o=>o.ports.find(q=>q.n===o.up)||(()=>{const d=o.syms.find(d=>B.pins[B.ref.get(d.r)]?.some(q=>q[1]===o.up)),q=d.s[8].find(q=>o.S.p[3][q[1]]===o.up);return {x:q[2],y:q[3]}})();
    /* wires of the slot are drawn anew: they ran across half of the sheet */
    if(parts[0]&&parts[0].up===slot[0])parts[0].wires=parts[0].wires.filter(w=>w[0]!==slot[0]);
    const ys=parts.map(o=>feed(o).y),line=Math.max(7+(contacts.length-1)*2.54/2+3,...ys)+2,yl=top+line;
    {const a=f.shapes.length,t0=f.texts.length,yy=yl-(contacts.length-1)*1.27,w=17;f.shapes.push([1,.3,1,0,w,yy-2,3,yy-2,1.6,yy-2+(hJ-1.3)/3,4.2,yy-2+(hJ-1.3)*2/3,3,yy-2+hJ+.2,w,yy-2+hJ+.2,w,yy-2]);const pins=contacts.map((c,i)=>{const y=yy+i*2.54;f.shapes.push([1,.15,0,0,w,y,w+4,y]);text(1,w+2,y-.5,1,1.7,c);text(0,w-.8,y+.6,2,1.7,B.nets[slot[0]]?VOLT(L[0]).replace(/ /g,'\u00a0'):'');return [c,cl(slot[0]),w+4,y,w,y,0]});
      text(1,3,yy-5.9,0,2.2,'J101');text(1,3,yy-3.2,0,2.2,'DIMM-288, слот');f.syms.push([1.6,yy-2,w+4,yy+hJ,0,a,f.shapes.length,Array.from({length:f.texts.length-t0},(_,i)=>t0+i),pins]);f.refs.push('J101');
      for(let i=0;i+1<contacts.length;i++)seg(slot[0],w+4,yy+i*2.54,w+4,yy+(i+1)*2.54);x=w+4;const yc=yl;seg(slot[0],x,yc,x+6,yc);x+=6}
    let end={x,y:yl},pn=slot[0];const volt=(m,x,y)=>{const i=B.rail.get(m);return i===undefined?'':text(9,x,y,0,roots.length>2?3.6:2.5,VOLT(i))};volt(slot[0],end.x-4,yl-1.2);end.x+=4;seg(slot[0],end.x-4,yl,end.x,yl);
    let last=0;parts.forEach((o,z)=>{const q=feed(o),X=end.x+Math.max(0,widthOf('+3,3 В')*2.5+1-q.x),Y=yl-q.y;seg(o.up,end.x,end.y,X+q.x,end.y);if(z)volt(o.up,end.x+.6,end.y-1.2);lay(o,X,Y);
      const nx=z+1<parts.length?parts[z+1].up:n,S=o.S,E=[];for(const w of o.wires)if(w[0]===nx)E.push([w[1],w[2]],[w[3],w[4]]);for(const d of o.syms)for(const p of d.s[8])if(S.p[3][p[1]]===nx)E.push([p[2],p[3]]);const e=E.sort((a,b)=>b[0]-a[0]||Math.abs(a[1]-q.y)-Math.abs(b[1]-q.y))[0];o.X=X;o.Y=Y;if(z+1===parts.length&&!here.some(h=>{const S=sheetOf(h);return [...S.nets].some(([i,m])=>(m===n||kids.includes(m))&&!done.has(h+' '+i))})){end={x:X+o.w,y:yl};last=1;return}const xr=X+Math.max(o.w,e[0])+2;seg(nx,X+e[0],Y+e[1],xr,Y+e[1]);if(Y+e[1]!==yl)seg(nx,xr,Y+e[1],xr,yl);end={x:xr,y:yl};o.X=X;o.Y=Y});
    if(!parts.length)end.x+=2;
    const bottom=Math.max(yl+hJ/2+3,...parts.map(o=>o.Y+o.h))+3;
    /* everybody who takes it: the pieces of the other sheets, those that share a symbol together */
    const got=[],take=(S,i)=>{const key=S.k+' '+i;if(done.has(key))return;const c=cutOut(S,[i],open,new Set(kids.map(m=>B.rails[B.rail.get(m)][4])));let m=c;for(let z=got.length-1;z>=0;z--){const g=got[z];if(g.S===S&&([...g.syms].some(j=>m.syms.has(j))||[...g.isles].some(j=>m.isles.has(j)))){for(const q of ['isles','syms','gnd'])for(const v of g[q])m[q].add(v);got.splice(z,1)}}got.push(m);mark(m)};
    /* several buses of the slot at once: each one up to its bead and its capacitors, behind them only the names */
    const brief=bead>=0&&roots.length>1;for(const m of brief?[]:hang?kids:[n,...kids])for(const h of here){const S=sheetOf(h);for(const [i,net] of S.nets)if(net===m)take(S,i)}
    const few=only&&new Set([...only,...own]),items=got.map(c=>{const o=pieceOf(c,[n,...kids.filter(m=>!c.isles.size||![...c.syms].some(j=>c.S.ref(j)===B.rails[B.rail.get(m)][4]))]);o.chips=o.syms.filter(d=>d.r&&!small(d.r)).length;return o}).filter(o=>o.syms.some(d=>d.r)&&!(o.syms.every(d=>!d.r||d.r==='J101'))&&(!few||o.syms.some(d=>few.has(d.r))));
    items.sort((a,b)=>a.S.k-b.S.k||(b.chips>0)-(a.chips>0)||b.h-a.h);
    /* from a port up to the line above: straight if nothing is in the way, otherwise round the side */
    for(const o of items){const box=o.syms.flatMap(d=>[d.s.slice(0,4),...d.T.map(textBox)]);let L0=0,R0=0;const clear=(x,y0,y1)=>!box.some(b=>b[0]<x-.05&&b[2]>x+.05&&b[1]<y1-.05&&b[3]>y0+.05),flat=(y,x0,x1)=>!box.some(b=>b[1]<y-.05&&b[3]>y+.05&&b[0]<x1-.05&&b[2]>x0+.05);
      for(const q of o.ports){if(clear(q.x,-9,q.y))q.go=[[q.x,q.y]];else{const left=flat(q.y,-9,q.x),right=flat(q.y,q.x,o.w+9);if(right&&!left){R0+=2.5;q.go=[[o.w+R0,q.y]]}else{L0+=2.5;q.go=[[-L0,q.y]]}}}o.L=L0;o.R=R0;o.W=o.w+L0+R0;/* room for the name beside a lone small chip */{const u=o.syms.filter(d=>d.r&&!small(d.r));if(u.length===1&&/^OPA/.test(partVal(u[0].r)))o.W+=7}o.sh=P[o.S.k]}
    /* two fields with the trunk between them: right of the chain and under it */
    const label=last?0:widthOf(VOLT(k))*2.5+(B.rails[k][3]?widthOf(B.rails[k][3])*1.9+1.5:0)+1;if(!last){seg(n,end.x,end.y,end.x+label,end.y);volt(n,end.x,end.y-1.4)}if(brief){const on=new Set(parts.flatMap(o=>o.syms.map(d=>d.r))),T=uniq(pinsOf(n).map(refOf)).filter(r=>/^(U|FB)\d/.test(r)&&!on.has(r)).sort((a,b)=>rank(a)-rank(b)||a.length-b.length||(a<b?-1:1));if(T.length)text(8,end.x+label+2,end.y+1.2,0,3.6,'дальше '+T.slice(0,6).join(', ')+(T.length>6?` и ещё ${T.length-6}`:''))}
    if(!last&&B.rails[k][3])text(8,end.x+widthOf(VOLT(k))*2.5+1.5,end.y-1.4,0,1.9,B.rails[k][3]);end.x+=label;
    const xt=end.x+2,GAP=6,order=[...items].sort((a,b)=>b.h*b.W-a.h*a.W),place=(W,lean)=>{const side=lean?[{x:xt,w:W-xt,y:end.y,rows:[],s:1},{x:0,w:xt-2,y:bottom,rows:[],s:0}]:[{x:0,w:W,y:bottom,rows:[],s:2}],put=o=>{let b=null;for(const z of side){if(o.W+GAP>z.w&&!(z.s===1&&z.w>0&&o.W+GAP>xt-2))continue;for(const r of z.rows)if(r.w+o.W+GAP<=z.w&&(!b||Math.max(0,o.h-r.h)+(b.r?0:-1e3)<b.c))b={z,r,c:Math.max(0,o.h-r.h)};const c=(z.y+o.h-end.y)*(z.s?1:lean)+5;if(!b||c<b.c)b={z,c}}
        if(!b)return 0;const {z}=b;let r=b.r;if(!r){r={y:z.y,w:0,h:0,it:[],z};z.rows.push(r);z.y+=8}const grown=Math.max(0,o.h-r.h);r.h+=grown;z.y+=grown;for(const q of z.rows)if(q.y>r.y)q.y+=grown;r.it.push(o);r.w+=o.W+GAP;return 1};
      for(const o of order)if(!put(o))return null;const R=side[0].rows,w=Math.max(end.x+4,...R.map(r=>side[0].x+r.w));return {side,w,h:Math.max(bottom,...side.map(z=>z.y))-top}};
    let best=null;for(let W=xt+20;W<xt+900;W+=10)for(const lean of [0,.6,1,1.6]){const q=place(W,lean);if(!q)continue;const s=Math.min(aspect/q.w,1/(q.h*roots.length));if(!best||s>best.s*1.005)best={s,q}}
    if(items.length){let low=end.y,up=end.y;for(const z of best.q.side)for(const r of z.rows){const Y=r.y;let x=z.s===1?xt+GAP/2:z.s?GAP/2:xt-GAP/2-r.w+GAP;const lead=z.s===2&&r!==z.rows[0]?-2:xt,xs=[lead];if(z.s===2&&r===z.rows[0]&&z.rows.length>1)xs.push(-2);r.it.sort((a,b)=>a.S.k-b.S.k||(b.chips>0)-(a.chips>0));for(const o of r.it){const X=x+o.L,Yo=Y+5;lay(o,X,Yo);for(const q of o.ports){const [gx,gy]=q.go[0];if(q.n!==n)volt(q.n,X+gx+.6,Yo+gy-3);seg(q.n,X+q.x,Yo+q.y,X+gx,Yo+gy);seg(q.n,X+gx,Yo+gy,X+gx,Y);xs.push(X+gx)}x+=o.W+GAP}
        seg(n,Math.min(...xs),Y,Math.max(...xs),Y);if(lead===-2)seg(n,-2,z.rows[0].y,-2,Y);else{low=Math.max(low,Y);up=Math.min(up,Y)}}seg(n,end.x,end.y,xt,end.y);seg(n,xt,up,xt,low)}
    const chans=items.some(o=>P[o.S.k][1]==='channel.kicad_sch');let H=items.length?best.q.h:bottom-top;if(chans){text(8,0,top+H+3,0,2.4,`Показан канал ${ch}. Остальные 15 каналов питаются так же.`);H+=5}
    top+=H+6}
  /* the wires with their direction: the shortest way from the slot to every pin */
  return flowOf(f,C,segs,cl,far,top,N,roots)}

function flowOf(f,C,segs,cl,far,top,N,roots){const key=(x,y)=>Math.round(x*50)+' '+Math.round(y*50),pts=new Map(),add=(x,y)=>pts.set(key(x,y),[x,y]);for(const s of segs){add(s[1],s[2]);add(s[3],s[4])}for(const s of f.syms)for(const q of s[8])add(q[2],q[3]);
  /* cut the wires where another one meets them, the same piece once */
  const all=[...pts.values()],cut=new Map();for(const [n,a,b,c,d] of segs){const on=all.filter(([x,y])=>Math.abs((c-a)*(y-b)-(d-b)*(x-a))<.03*Math.hypot(c-a,d-b)&&x>=Math.min(a,c)-.02&&x<=Math.max(a,c)+.02&&y>=Math.min(b,d)-.02&&y<=Math.max(b,d)+.02).sort((p,q)=>Math.hypot(p[0]-a,p[1]-b)-Math.hypot(q[0]-a,q[1]-b));
    for(let i=0;i+1<on.length;i++){const k=[key(...on[i]),key(...on[i+1])];if(k[0]===k[1])continue;const id=[n,...k.sort()].join();if(!cut.has(id))cut.set(id,[n,...on[i],...on[i+1]])}}
  const E=[...cut.values()],G=new Map(),at=(n,x,y)=>n+'@'+key(x,y),link=(a,b,l,s)=>{(G.get(a)||G.set(a,[]).get(a)).push([b,l,s]);(G.get(b)||G.set(b,[]).get(b)).push([a,l,s])},net=q=>C[q[1]];E.forEach((s,i)=>link(at(s[0],s[1],s[2]),at(s[0],s[3],s[4]),Math.hypot(s[1]-s[3],s[2]-s[4]),i));
  /* through beads, regulators and coils of the tree */
  const open=new Set([...N,...N.flatMap(n=>B.rails[B.rail.get(n)][5]==='slot'?B.rails.filter(r=>r[6]===B.rail.get(n)).flatMap(r=>behind(r[0])):[]),...roots.flatMap(n=>supNets(B.rail.get(n)))]),pass=new Set();for(const n of open){const k=B.rail.get(n);if(k===undefined)continue;if(B.rails[k][6]>=0)pass.add(B.rails[k][4]);if(coilOf(k))pass.add(coilOf(k))}
  f.syms.forEach((s,j)=>{if(pass.has(f.refs[j])){const Q=s[8].filter(q=>open.has(net(q)));for(const a of Q)for(const b of Q)if(net(a)!==net(b))link(at(net(a),a[2],a[3]),at(net(b),b[2],b[3]),5,-1-j)}});
  const dist=new Map(),from=new Map(),H=[];f.syms.forEach((s,j)=>{if(f.refs[j]==='J101')for(const q of s[8]){const a=at(net(q),q[2],q[3]);dist.set(a,0);H.push([0,a])}});while(H.length){let m=0;for(let i=1;i<H.length;i++)if(H[i][0]<H[m][0])m=i;const [d,a]=H.splice(m,1)[0];if(d>dist.get(a))continue;for(const [b,l,s] of G.get(a)||[])if(d+l<(dist.get(b)??1e9)-1e-6){dist.set(b,d+l);from.set(b,[a,s]);H.push([d+l,b])}}
  f.back=(r,ok)=>{const o={segs:new Set(),syms:new Set()};f.syms.forEach((s,j)=>{if(f.refs[j]===r)for(const q of s[8])if(ok(q,net(q))){let a=at(net(q),q[2],q[3]);while(from.has(a)){const [b,s]=from.get(a);if(s>=0)o.segs.add(s);else o.syms.add(-1-s);a=b}}});return o};
  const run=new Set();f.syms.forEach((s,j)=>{const r=f.refs[j];if(r&&r!=='J101'&&(!small(r)||pass.has(r)))for(const i of f.back(r,(q,n)=>open.has(n)).segs)run.add(i)});
  const ink=n=>cl(n);f.wires=E.map((s,i)=>{const a=dist.get(at(s[0],s[1],s[2])),b=dist.get(at(s[0],s[3],s[4])),turn=a>b;return [ink(s[0]),run.has(i)?Math.min(a,b):-1,0,...(turn?[s[3],s[4],s[1],s[2]]:s.slice(1))]});
  const deg=new Map();for(const s of E)for(const e of [at(s[0],s[1],s[2]),at(s[0],s[3],s[4])])deg.set(e,(deg.get(e)||0)+1);for(const [e,c] of deg)if(c>2){const [n,p]=e.split('@'),[x,y]=pts.get(p);f.dots.push([cl(+n),x,y])}
  f.reach=(r,n)=>f.syms.some((s,j)=>f.refs[j]===r&&s[8].some(q=>net(q)===n&&dist.has(at(n,q[2],q[3]))));
  /* a margin on every side */
  const b=none();for(const s of f.syms)grow(b,...s.slice(0,4));for(const t of f.texts)grow(b,...textBox(t));for(const w of f.wires)for(let i=3;i<w.length;i+=2)grow(b,w[i],w[i+1]);const dx=4-b[0],dy=4-b[1];
  for(const s of f.shapes){if(s[3]===0)for(let z=4;z<s.length;z+=2){s[z]+=dx;s[z+1]+=dy}else{s[4]+=dx;s[5]+=dy;if(s[3]===3){s[s.length-2]+=dx;s[s.length-1]+=dy}}}for(const t of f.texts){t[1]+=dx;t[2]+=dy}for(const w of f.wires)for(let i=3;i<w.length;i+=2){w[i]+=dx;w[i+1]+=dy}for(const d of f.dots){d[1]+=dx;d[2]+=dy}
  /* the graph keeps its own coordinates, the ways are asked for by number */
  const place=f.back;f.syms=f.syms.map(s=>s);const old=f.syms;f.syms=old.map(s=>[s[0]+dx,s[1]+dy,s[2]+dx,s[3]+dy,...s.slice(4,8),s[8].map(q=>[q[0],q[1],q[2]+dx,q[3]+dy,q[4]+dx,q[5]+dy,q[6]])]);
  const steps=(r,ok)=>{const o={segs:new Set(),syms:new Set()};old.forEach((s,j)=>{if(f.refs[j]===r)for(const q of s[8])if(ok(q,net(q))){let a=at(net(q),q[2],q[3]);while(from.has(a)){const [b,z]=from.get(a);if(z>=0)o.segs.add(z);else o.syms.add(-1-z);a=b}}});return o};f.back=steps;f.reach=(r,n)=>old.some((s,j)=>f.refs[j]===r&&s[8].some(q=>net(q)===n&&dist.has(at(n,q[2],q[3]))));
  for(const n of roots){const k=B.rail.get(n),L=upTo(k);for(const i of L)f.refs.forEach((r,j)=>{if(r===B.rails[i][4]||r&&r===coilOf(i))f.main.add(j)})}
  f.w=b[2]-b[0]+8;f.h=b[3]-b[1]+8;return {f,C}}
/* from the slot to one part: the wires and the parts they go through */
function supplyWay(f,p,own){const {segs,syms}=f.back(refAt(p),(q,n)=>own.includes(n)),J=f.refs.indexOf('J101');if(J>=0)syms.add(J);return {segs:[...segs].map(i=>f.wires[i]).sort((a,b)=>a[1]-b[1]).map(w=>w.slice(3)),syms}}
/* the page of the book. Called when a supply is opened and when a part of another channel is chosen */
function supplyPage(N,own=[],w=950,h=380,only){const P=B.book.pages;B.SP??=P.push(['Схема питания','#supply',0,[],{},0])-1;const {f,C}=supplySheet(N,own,w/h,only),q=P[B.SP];q[3]=C;q.sup=N;q.few=N.join()+'|'+(only||'');q.up=new Set(N.flatMap(n=>supNets(B.rail.get(n))).filter(n=>!N.includes(n)));B.book.files['#supply']=f;return B.SP}
