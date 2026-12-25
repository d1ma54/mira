/* Net viewer: a net or a part on the sheet, on the board and in the list of connections. The data come from nets.py, packed into #nvd. */
const NV=$('nv'),cs=n=>getComputedStyle(NV).getPropertyValue(n).trim();
let B,sel={nets:[],part:-1},hist=[],follow=null,ink={},sheetNow=-1;
const load=async()=>B||(B=prep(await new Response(new Blob([Uint8Array.from(atob($('nvd').textContent),c=>c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('deflate'))).json()));
function prep(d){
  const C=d.copper,at=new Map(d.nets.map((n,i)=>[n,i]));d.at=at;d.ref=new Map(C.parts.map((p,i)=>[p[0],i]));d.pins=C.parts.map(()=>[]);
  d.nets.forEach((n,i)=>{for(const p of C.pads[n]||[])d.pins[p[0]].push([p[1],i,p[9]||'',p])});
  for(const f of Object.values(d.book.files)){f.refs=null;f.reft=new Set(f.reft)}
  for(const p of d.book.pages){if(p[5])d.book.files[p[1]].refs=p[5]}
  d.where=d.nets.map(()=>[]);d.home=new Map();
  d.book.pages.forEach((p,k)=>{const f=d.book.files[p[1]],seen=new Map();
    f.syms.forEach((s,j)=>{const r=f.refs[j];if(!r)return;const R=shiftRef(r,p[2]);if(!d.home.has(R))d.home.set(R,k);for(const q of s[8]){const n=p[3][q[1]];if(n>=0)seen.set(n,(seen.get(n)||0)+1)}});
    p[3].forEach(n=>{if(n>=0&&!seen.has(n))seen.set(n,0)});Object.values(p[4]).forEach(b=>b.forEach(n=>{if(!seen.has(n))seen.set(n,-1)}));
    for(const [n,c] of seen)d.where[n].push([k,c])});
  return d;
}
const shiftRef=(r,s)=>s?r.replace(/^([A-Z]+)(\d+)/,(m,a,b)=>a+(+b+s)):r;
const PIN={'+':'вход +','-':'вход −','~':'выход'},nick=i=>{const n=B.nets[i];if(B.names[n])return B.names[n];const c=n.match(/^\/Channels\/CH(\d+)\/(.+)$/);if(c)return `${c[2]}, канал ${c[1]}`;const u=n.match(/^Net-\((.+)-(.+)\)$/);return u?`узел у ${u[1]}, ${PIN[u[2]]||'вывод '+u[2].replace(/^Pad/,'')}`:n.split('/').pop()};
/* one drawing area: pan, zoom, picking */
class View{
  constructor(box,draw,pick){this.box=box;this.cv=box.querySelector('canvas');this.g=this.cv.getContext('2d');this.draw=draw;this.pick=pick;this.k=1;this.x=0;this.y=0;this.w=this.h=0;this.want=null;const P=new Map();let moved=0,last=0;
    new ResizeObserver(()=>{const r=this.cv.getBoundingClientRect(),d=devicePixelRatio||1;if(!r.width||!r.height)return;this.w=r.width;this.h=r.height;this.cv.width=Math.round(r.width*d);this.cv.height=Math.round(r.height*d);this.d=d;if(this.want)this.fit(...this.want);else this.paint()}).observe(this.cv);
    this.cv.addEventListener('wheel',e=>{e.preventDefault();this.zoom(Math.exp(-e.deltaY*(e.deltaMode?.05:e.ctrlKey?.01:.0016)),e.offsetX,e.offsetY)},{passive:false});
    this.cv.addEventListener('pointerdown',e=>{this.cv.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.offsetX,e.offsetY]);if(P.size===1)moved=0});
    this.cv.addEventListener('pointermove',e=>{const p=P.get(e.pointerId);if(!p){this.hint(e);return}const q=[e.offsetX,e.offsetY];
      if(P.size===2){const o=[...P].find(([i])=>i!==e.pointerId)[1],a=Math.hypot(p[0]-o[0],p[1]-o[1]),b=Math.hypot(q[0]-o[0],q[1]-o[1]);if(a>5)this.zoom(b/a,(q[0]+o[0])/2,(q[1]+o[1])/2);moved=9}
      else{moved+=Math.hypot(q[0]-p[0],q[1]-p[1]);if(moved>4){this.want=null;this.x-=(q[0]-p[0])/this.k;this.y-=(q[1]-p[1])/this.k;this.paint();$('nvtip').hidden=true}}P.set(e.pointerId,q)});
    const up=e=>{if(P.delete(e.pointerId)&&e.type==='pointerup'&&moved<=4&&!P.size){const h=this.pick(this.x+e.offsetX/this.k,this.y+e.offsetY/this.k,(e.pointerType==='touch'?14:7)/this.k);if(h)go(h.part>=0?{part:h.part}:{nets:[h.net]})}};
    this.cv.addEventListener('pointerup',up);this.cv.addEventListener('pointercancel',up);this.cv.addEventListener('pointerleave',()=>$('nvtip').hidden=true);
    this.cv.addEventListener('keydown',e=>{const s=60/this.k,m={ArrowLeft:[-s,0],ArrowRight:[s,0],ArrowUp:[0,-s],ArrowDown:[0,s]}[e.key];if(m){e.preventDefault();this.want=null;this.x+=m[0];this.y+=m[1];this.paint()}else if(e.key==='+'||e.key==='=')this.zoom(1.4);else if(e.key==='-')this.zoom(1/1.4)});
    box.addEventListener('click',e=>{const a=e.target.closest('button')?.dataset.a;if(a==='in')this.zoom(1.6);if(a==='out')this.zoom(1/1.6);if(a==='fit')this.near()?this.fit(this.all,0):this.fit(this.net,this.min)})}
  near(){return !!this.want&&this.want[0]===this.net}
  zoom(f,cx=this.w/2,cy=this.h/2){this.want=null;const k=Math.min(this.max,Math.max(this.lo||0,this.k*f));this.x+=cx/this.k-cx/k;this.y+=cy/this.k-cy/k;this.k=k;this.paint()}
  fit(b,min=0){if(!b)return;this.want=[b,min];if(!this.w)return;let [x0,y0,x1,y1]=b,w=Math.max(x1-x0,min),h=Math.max(y1-y0,min*.6),p=22;const cx=(x0+x1)/2,cy=(y0+y1)/2;this.k=Math.min((this.w-2*p)/w,(this.h-2*p)/h,this.max);this.x=cx-this.w/2/this.k;this.y=cy-this.h/2/this.k;const a=this.all;this.lo=Math.min((this.w-16)/(a[2]-a[0]),(this.h-16)/(a[3]-a[1]))*.8;this.paint()}
  paint(){const f=this.box.querySelector('[data-a=fit]'),t=this.near()?f.dataset.all:sel.part>=0?'К детали':'К цепи';if(f.textContent!==t)f.textContent=t;if(!this.w||this.due)return;this.due=requestAnimationFrame(()=>{this.due=0;const g=this.g,k=this.k*this.d;g.setTransform(1,0,0,1,0,0);g.fillStyle=ink.pan;g.fillRect(0,0,this.cv.width,this.cv.height);g.setTransform(k,0,0,k,-this.x*k,-this.y*k);g.lineCap=g.lineJoin='round';this.draw(g,this.k,[this.x,this.y,this.x+this.w/this.k,this.y+this.h/this.k],this.d)})}
  hint(e){const t=$('nvtip'),h=e.pointerType==='mouse'&&this.pick(this.x+e.offsetX/this.k,this.y+e.offsetY/this.k,6/this.k);this.cv.style.cursor=h?'pointer':'grab';if(!h){t.hidden=true;return}t.textContent=h.say;t.hidden=false;const r=NV.getBoundingClientRect(),w=t.offsetWidth;t.style.left=Math.min(e.clientX-r.left+14,r.width-w-8)+'px';t.style.top=Math.max(4,e.clientY-r.top-38)+'px'}
}
const poly=(p,n,o=0,close)=>{p.moveTo(n[o],n[o+1]);for(let i=o+2;i<n.length;i+=2)p.lineTo(n[i],n[i+1]);if(close)p.closePath()};
const near=(x,y,n,o=0)=>{let m=1e9;for(let i=o;i<n.length-3;i+=2){const ax=n[i],ay=n[i+1],dx=n[i+2]-ax,dy=n[i+3]-ay,l=dx*dx+dy*dy,t=l?Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/l)):0;m=Math.min(m,Math.hypot(x-ax-t*dx,y-ay-t*dy))}return m};
const grow=(b,x0,y0,x1=x0,y1=y0)=>{b[0]=Math.min(b[0],x0,x1);b[1]=Math.min(b[1],y0,y1);b[2]=Math.max(b[2],x0,x1);b[3]=Math.max(b[3],y0,y1);return b},none=()=>[1e9,1e9,-1e9,-1e9];
/* ---- schematic ---- */
const shape=(p,s)=>{const n=s.slice(4);if(s[3]===0)poly(p,n);else if(s[3]===1)p.rect(...n);else if(s[3]===2){p.moveTo(n[0]+n[2],n[1]);p.arc(n[0],n[1],n[2],0,7)}else p.addPath(new Path2D(`M${n[0]} ${n[1]}A${n.slice(2).join(' ')}`))};
const page=()=>B.book.pages[sheetNow],file=()=>B.book.files[page()[1]];
const on=c=>sel.nets.includes(page()[3][c]);
const onBus=c=>(page()[4][c]||[]).some(n=>sel.nets.includes(n));
function mark(){const f=file(),p=page(),m={syms:new Set(),box:none()},[atR,atN]=sel.at?sel.at.split('.'):[];let spot;
  f.syms.forEach((s,j)=>{const R=f.refs[j]&&shiftRef(f.refs[j],p[2]);if(sel.part>=0){if(R===B.copper.parts[sel.part][0]){m.syms.add(j);grow(m.box,...s)}}else{const big=s[2]-s[0]>30||s[3]-s[1]>30;for(const q of s[8])if(on(q[1])){m.syms.add(j);if(R===atR&&q[0]===atN)spot=q;big?grow(m.box,q[2]-3,q[3]-3,q[4]+3,q[5]+3):grow(m.box,...s)}}});
  if(sel.part<0){for(const w of f.wires)if(on(w[0]))for(let i=1;i<w.length;i+=2)grow(m.box,w[i],w[i+1]);if(m.box[0]>1e8)for(const w of f.buses)if(onBus(w[0]))for(let i=1;i<w.length;i+=2)grow(m.box,w[i],w[i+1]);for(const [c,t] of f.tags)if(on(c))grow(m.box,f.texts[t][1]-6,f.texts[t][2]-2,f.texts[t][1]+6,f.texts[t][2]+1)}
  if(spot){const [,,x,y,u,w]=spot;m.box=grow(none(),Math.min(x,u)-14,Math.min(y,w)-10,Math.max(x,u)+14,Math.max(y,w)+10);m.spot=spot}
  return m}
let MK;
function drawSheet(g,k,v,d){const f=file(),p=page(),px=1/k,any=sel.nets.length||sel.part>=0,dim=any?ink.mid:ink.ink,T=f.texts;
  if(!f.base){f.base=new Map();f.shapes.forEach(s=>{const q=s[0]===7?`n${s[1]}`:`${s[2]}|${s[1]}`;let b=f.base.get(q);if(!b)f.base.set(q,b=new Path2D());shape(b,s)});f.wp=new Path2D();f.wires.forEach(w=>poly(f.wp,w,1));f.bp=new Path2D();f.buses.forEach(w=>poly(f.bp,w,1));f.entries.forEach(w=>poly(f.bp,w))}
  g.fillStyle=ink.bg;g.fillRect(0,0,f.w,f.h);
  for(const [q,b] of f.base){if(q[0]==='n'){g.strokeStyle=ink.line;g.lineWidth=Math.max(+q.slice(1),px);g.stroke(b);continue}const [full,w]=q.split('|');if(full==='1'){g.fillStyle=ink.pan;g.fill(b)}else if(full==='2'){g.fillStyle=dim;g.fill(b)}g.strokeStyle=dim;g.lineWidth=Math.max(+w,px*.8);g.stroke(b)}
  g.strokeStyle=dim;g.lineWidth=Math.max(.15,px);g.stroke(f.wp);g.lineWidth=Math.max(.4,px*1.6);g.strokeStyle=any?ink.line:ink.lv;g.stroke(f.bp);
  g.fillStyle=dim;for(const d of f.dots)if(!on(d[0])){g.beginPath();g.arc(d[1],d[2],.45,0,7);g.fill()}
  for(const j of MK.syms){const s=f.syms[j];g.strokeStyle=sel.part>=0||s[4]?ink.red:ink.ink;for(let i=s[5];i<s[6];i++){const q=f.shapes[i],b=new Path2D();shape(b,q);if(q[2]){g.fillStyle=q[2]===1?ink.bg:g.strokeStyle;g.fill(b)}g.lineWidth=Math.max(q[1]*1.3,px*1.3);g.stroke(b)}}
  if(sel.part<0){g.strokeStyle=g.fillStyle=ink.red;const b=new Path2D();f.buses.forEach(w=>{if(onBus(w[0]))poly(b,w,1)});g.globalAlpha=.45;g.lineWidth=Math.max(.7,px*2);g.stroke(b);g.globalAlpha=1;const a=new Path2D();f.wires.forEach(w=>{if(on(w[0]))poly(a,w,1)});for(const s of f.syms)for(const q of s[8])if(on(q[1]))poly(a,q.slice(2));g.lineWidth=Math.max(.4,px*2.4);g.stroke(a);for(const d of f.dots)if(on(d[0])){g.beginPath();g.arc(d[1],d[2],Math.max(.65,px*2.6),0,7);g.fill()}}
  for(const b of f.boxes){g.strokeStyle=dim;g.lineWidth=Math.max(.25,px);g.strokeRect(...b.slice(0,4))}
  const hot=new Set(sel.part<0?f.tags.filter(t=>on(t[0])||onBus(t[0])).map(t=>t[1]):[]),own=new Set([...MK.syms].flatMap(j=>f.syms[j][7]));
  g.save();g.setTransform(d,0,0,d,0,0);
  T.forEach((t,i)=>{const s=t[5]*k,x=(t[1]-v[0])*k,y=(t[2]-v[1])*k;if(s<6.2||any&&k<4.6&&own.has(i)&&!hot.has(i)||x<-400||x>(v[2]-v[0])*k+400||y<-200||y>(v[3]-v[1])*k+200)return;const h=hot.has(i);g.fillStyle=h?ink.red:own.has(i)?ink.ink:any?ink.fade:t[0]===7||t[0]===2?ink.mut:ink.ink;g.font=`${h||own.has(i)&&t[0]===1?600:400} ${s}px Inter,Arial,sans-serif`;g.textAlign=['left','center','right'][t[3]];const str=f.reft.has(i)?shiftRef(t[6],p[2]):t[6];if(t[4]){g.save();g.translate(x,y);g.rotate(t[4]*Math.PI/180);g.fillText(str,0,0);g.restore()}else g.fillText(str,x,y)});
  g.restore();
  if(any&&k<4.6){const seen=new Set();names(g,k,v,d,[...MK.syms].filter(j=>f.refs[j]).map(j=>{const s=f.syms[j],q=s[2]-s[0]>30||s[3]-s[1]>30?s[8].find(q=>on(q[1])):0;const own=s[7].map(i=>f.texts[i][6]).find(t=>t.startsWith(f.refs[j])&&t.length<=f.refs[j].length+1)||f.refs[j],R=shiftRef(own,p[2]);return q?[R,Math.min(q[2],q[4]),Math.min(q[3],q[5]),Math.max(q[2],q[4]),Math.max(q[3],q[5])]:[R,s[0],s[1],s[2],s[3]]}).filter(q=>!seen.has(q[0])&&seen.add(q[0])).slice(0,60))}}
function pickSheet(x,y,r){const f=file(),p=page();let m=r,c=-1;for(const w of f.wires){const d=near(x,y,w,1);if(d<m){m=d;c=w[0]}}let pin='';f.syms.forEach((s,j)=>{for(const q of s[8]){const d=near(x,y,q,2);if(d<m&&p[3][q[1]]>=0){m=d;c=q[1];pin=f.refs[j]?`${shiftRef(f.refs[j],p[2])}, вывод ${q[0]}: `:''}}});
  if(c>=0&&p[3][c]>=0)return {net:p[3][c],part:-1,say:pin+nick(p[3][c])};
  for(const [c2,t] of f.tags){const q=f.texts[t],w=q[6].length*q[5]*.62,x0=q[1]-[0,w/2,w][q[3]];if(!q[4]&&p[3][c2]>=0&&x>x0&&x<x0+w&&y<q[2]+.5&&y>q[2]-q[5])return {net:p[3][c2],part:-1,say:nick(p[3][c2])}}
  let best=-1,a=1e9;f.syms.forEach((s,j)=>{if(f.refs[j]&&x>=s[0]&&x<=s[2]&&y>=s[1]&&y<=s[3]&&(s[2]-s[0])*(s[3]-s[1])<a){a=(s[2]-s[0])*(s[3]-s[1]);best=j}});
  if(best>=0){const R=shiftRef(f.refs[best],p[2]),i=B.ref.get(R);if(i>=0)return {part:i,say:`${R}, ${partVal(R)}`}}return null}
/* ---- board ---- */
function drawBoard(g,k,v,d){const C=B.copper,px=1/k,mm=k*100,any=sel.nets.length||sel.part>=0,b=n=>B.nets[n];
  if(!C.base){C.base=new Path2D();C.edge.forEach(e=>poly(C.base,e,0,1));C.pd=[new Path2D(),new Path2D()];for(const q of Object.values(C.pads))for(const p of q)pad(C.pd[p[8]>0?1:0],p,C.layers.length);C.bd=[[new Path2D(),new Path2D()],[new Path2D(),new Path2D()]];C.parts.forEach(p=>C.bd[p[1]][(p[4]-p[2])*(p[5]-p[3])>90000?0:1].rect(p[2],p[3],p[4]-p[2],p[5]-p[3]));C.ct=new Map();for(const q of Object.values(C.tracks))for(const t of q){const s=`${t[0]}|${t[1]}`;let a=C.ct.get(s);if(!a)C.ct.set(s,a=new Path2D());poly(a,t[2])}}
  g.fillStyle=ink.bg;g.fill(C.base);g.strokeStyle=ink.mut;g.lineWidth=px*1.2;g.stroke(C.base);
  if(mm>7){for(const [s,a] of C.ct){const [l,w]=s.split('|').map(Number);g.strokeStyle=ink.line;g.globalAlpha=l===0||l===7?.8:.35;g.lineWidth=Math.max(w,px*.6);g.stroke(a)}g.globalAlpha=1}
  g.fillStyle=ink.steel;g.fill(C.pd[1]);g.fillStyle=ink.steel;g.fill(C.pd[0]);g.strokeStyle=ink.mid;g.lineWidth=px;for(const s of [1,0]){g.setLineDash(s?[4*px,3*px]:[]);g.stroke(C.bd[s][0]);if(mm>9)g.stroke(C.bd[s][1])}g.setLineDash([]);
  const L=C.layers.length-1,ref=new Set();
  if(sel.part<0)for(const n of sel.nets){const N=b(n);g.fillStyle=g.strokeStyle=ink.red;
    for(const a of C.areas[N]||[]){const p=new Path2D();a.slice(1).forEach(r=>poly(p,r,0,1));g.globalAlpha=a[0]===0||a[0]===L?.42:.26;g.fill(p,'evenodd');g.globalAlpha=1}
    for(const a of C.drops[N]||[]){const p=new Path2D();a.slice(1).forEach(r=>poly(p,r,0,1));g.globalAlpha=a[0]===0||a[0]===L?1:.6;g.fill(p,'evenodd')}g.globalAlpha=1;
    for(const t of [...(C.tracks[N]||[])].sort((x,y)=>y[0]-x[0])){const p=new Path2D();poly(p,t[2]);g.lineWidth=Math.max(t[1],px*2.2);g.globalAlpha=t[0]===0||t[0]===L?1:.6;g.setLineDash(t[0]===L?[px*7,px*4+t[1]]:[]);g.stroke(p)}g.setLineDash([]);g.globalAlpha=1;
    const many=(C.pads[N]||[]).length>150;for(const q of C.vias[N]||[]){g.beginPath();g.arc(q[0],q[1],Math.max(q[2]/2,px*(many?1.2:2.4)),0,7);g.fill()}
    const p=new Path2D();for(const q of C.pads[N]||[]){pad(p,q);ref.add(q[0])}g.fill(p);g.lineWidth=px*(many?.6:1.6);g.stroke(p)}
  else ref.add(sel.part);
  const few=ref.size<=60;for(const i of ref){const p=C.parts[i],x=p[2],y=p[3],w=p[4]-x,h=p[5]-y;if(few||w*h*k*k>500){g.strokeStyle=sel.part>=0?ink.red:ink.ink;g.lineWidth=px*(sel.part>=0?2.4:1.4);g.setLineDash(p[1]?[5*px,3*px]:[]);g.strokeRect(x,y,w,h);g.setLineDash([])}}
  if(sel.at){const [a,n]=sel.at.split('.'),q=sel.nets.flatMap(i=>C.pads[b(i)]).find(p=>C.parts[p[0]][0]===a&&p[1]===n),e=3*px;g.strokeStyle=ink.ink;g.lineWidth=2.4*px;g.strokeRect(q[2]-q[4]/2-e,q[3]-q[5]/2-e,q[4]+2*e,q[5]+2*e);names(g,k,v,d,[[`контакт ${n}`,q[2]-q[4]/2-e,q[3]-q[5]/2-e,q[2]+q[4]/2+e,q[3]+q[5]/2+e]]);return}
  if(any)names(g,k,v,d,[...ref].sort((a,c)=>size(c)-size(a)).slice(0,few?60:12).map(i=>C.parts[i]).map(p=>[p[0],p[2],p[3],p[4],p[5]]))}
function names(g,k,v,d,L){const used=[],fs=12.5,W=(v[2]-v[0])*k,H=(v[3]-v[1])*k;g.save();g.setTransform(d,0,0,d,0,0);g.textAlign='left';g.font=`600 ${fs}px Inter,Arial,sans-serif`;
  for(const [t,...b] of L){const w=g.measureText(t).width,[x0,y0,x1,y1]=b.map((q,i)=>(q-v[i%2])*k);if(x1<0||x0>W||y1<0||y0>H)continue;for(const [x,y] of [[x1+4,(y0+y1)/2+fs*.35],[x0-w-4,(y0+y1)/2+fs*.35],[(x0+x1-w)/2,y0-4],[(x0+x1-w)/2,y1+fs]]){const r=[x-2,y-fs,x+w+2,y+3];if(r[0]<0||r[2]>W||r[1]<0||r[3]>H||used.some(u=>r[0]<u[2]&&r[2]>u[0]&&r[1]<u[3]&&r[3]>u[1]))continue;used.push(r);g.strokeStyle=ink.bg;g.lineWidth=4;g.globalAlpha=.85;g.strokeText(t,x,y);g.globalAlpha=1;g.fillStyle=ink.ink;g.fillText(t,x,y);break}}g.restore()}
const size=i=>{const p=B.copper.parts[i];return (p[4]-p[2])*(p[5]-p[3])};
function pad(p,q){const [,,x,y,w,h,a,r]=q;if(r&&Math.abs(w-h)<2){p.moveTo(x+w/2,y);p.arc(x,y,w/2,0,7);return}if(a){const t=-a*Math.PI/180,c=Math.cos(t),s=Math.sin(t);[[-w,-h],[w,-h],[w,h],[-w,h]].forEach(([u,z],i)=>p[i?'lineTo':'moveTo'](x+(u*c-z*s)/2,y+(u*s+z*c)/2));p.closePath();return}p.rect(x-w/2,y-h/2,w,h)}
const LAY=i=>{const L=B.copper.layers.length-1;return i===0?'спереди':i===L?'сзади':`внутри, слой ${B.copper.layers[i].replace('.Cu','')}`};
function pickBoard(x,y,r){const C=B.copper;let m=r,h=null,L=C.layers.length-1;const put=(d,n,say,bonus=0)=>{d-=sel.nets.includes(n)?r*.3:0;d-=bonus;if(d<m){m=d;h={net:n,part:-1,say}}};
  B.nets.forEach((N,n)=>{for(const p of C.pads[N]||[]){const dx=Math.max(0,Math.abs(x-p[2])-p[4]/2),dy=Math.max(0,Math.abs(y-p[3])-p[5]/2),d=Math.hypot(dx,dy);if(d<r)put(d,n,`${C.parts[p[0]][0]}, вывод ${p[1]}: ${nick(n)}`,p[8]===L?0:r*.2)}
    for(const q of C.vias[N]||[]){const d=Math.max(0,Math.hypot(x-q[0],y-q[1])-q[2]/2);if(d<r)put(d,n,`${nick(n)}, переход между слоями`)}
    for(const t of C.tracks[N]||[]){const d=Math.max(0,near(x,y,t[2])-t[1]/2);if(d<r)put(d,n,`${nick(n)}: дорожка ${(t[1]/100).toFixed(2).replace('.',',').replace(/0$/,'')} мм, ${LAY(t[0])}`,t[0]===0?r*.1:0)}});
  if(h)return h;let best=-1,a=1e12;C.parts.forEach((p,i)=>{if(x>=p[2]&&x<=p[4]&&y>=p[3]&&y<=p[5]){const s=size(i)*(p[1]?1.01:1);if(s<a){a=s;best=i}}});return best>=0?{part:best,say:`${C.parts[best][0]}, ${partVal(C.parts[best][0])}`}:null}
/* ---- list of connections ---- */
const partVal=r=>{const p=D.parts[r];return p?D.values[p[1]][0].replace(/\u00a0/g,' '):''},rank=r=>({J:0,U:1,Y:2,Q:2,FB:3,L:3,D:4,RN:5,R:5,C:6}[r.match(/^[A-Z]+/)[0]]??4);
const mmT=v=>(v<10?v.toFixed(1):v.toFixed(0)).replace('.',',').replace(/,0$/,''),plural=(n,a,b,c)=>n%10===1&&n%100!==11?a:n%10>1&&n%10<5&&(n%100<10||n%100>20)?b:c;
function metal(i){const C=B.copper,N=B.nets[i],L=C.layers.length-1,l=C.length[N]||{},s=[0,0,0];for(const k in l)s[+k===0?0:+k===L?2:1]+=l[k];const all=s[0]+s[1]+s[2],a=new Set((C.areas[N]||[]).map(q=>q[0])),v=(C.vias[N]||[]).length,o=[];
  if(C.planes[N])o.push(`Сплошные слои ${C.planes[N].map(k=>C.layers[k].replace('.Cu','')).join(' и ')} во всю плату.`);
  {if(a.size)o.push(`Сплошная медь: ${[...a].sort((x,y)=>x-y).map(k=>LAY(k).replace('внутри, ','')).join(', ')}.`);if(all)o.push(`Дорожки ${mmT(all)} мм: ${[['спереди',s[0]],['внутри',s[1]],['сзади',s[2]]].filter(q=>q[1]>=.5||q[1]===all).map(q=>`${q[0]} ${mmT(q[1])}`).join(', ')}.`)}
  o.push(v?`${v} ${plural(v,'переход','перехода','переходов')} между слоями.`:'Переходов между слоями нет.');return o.join(' ')}
const btn=(r)=>`<button data-p="${B.ref.get(r)}">${r}</button>`,netBtn=i=>`<button data-n="${i}">${esc(nick(i))}</button>`;
const pinsT=(L,j)=>{const q=[...new Map(L.map(p=>[p[0],p])).values()].map(p=>j?p[0]:p[2]&&!/^(\d+|~|Pad\d+)$/.test(p[2])?`${p[0]} (${p[2]})`:p[0]);return (j?plural(q.length,'контакт','контакты','контакты'):q.length>1?'выводы':'вывод')+' '+q.slice(0,12).join(', ')+(q.length>12?` и ещё ${q.length-12}`:'')};
function rowsOf(i){const M=new Map();for(const p of B.copper.pads[B.nets[i]]||[]){const r=B.copper.parts[p[0]][0];(M.get(r)||M.set(r,[]).get(r)).push([p[1],i,p[9]||''])}
  const refs=[...M.keys()].sort((a,b)=>rank(a)-rank(b)||a.length-b.length||(a<b?-1:1)),G=new Map(),pack=refs.length>14;
  for(const r of refs){const p=D.parts[r],k=pack?`${p?.[0]}|${rank(r)}|${partVal(r)}`:r;(G.get(k)||G.set(k,[]).get(k)).push(r)}
  return [...G.values()].map(R=>{const r=R[0],P=B.pins[B.ref.get(r)],p=D.parts[r],what=p?D.groups[p[0]][2]:'';let next='';const nets=new Set(P.map(q=>q[1]));
    if(nets.size===2&&P.length===2&&R.length===1){const o=[...nets].find(n=>n!==i);if(o!==undefined)next=B.nets[o]==='GND'?'<span>второй вывод на земле</span>':`<span>дальше ${netBtn(o)}</span>`}
    else if(P.length===8&&/^RN/.test(r)&&R.length===1){const o=P.find(q=>+q[0]===9-+M.get(r)[0][0]);if(o)next=`<span>дальше ${netBtn(o[1])}</span>`}
    const names=R.slice(0,3).map(btn).join(' ')+(R.length>3?` <button class="more" data-more="${R.slice(3).map(x=>B.ref.get(x)).join(',')}">ещё ${R.length-3}</button>`:'');
    return `<li>${names} <em>${R.length===1?pinsT(M.get(r),/^J101$/.test(r)):`${partVal(r)}, ${R.length} шт.`}</em>${next}${what?`<small>${esc(what)}</small>`:''}</li>`}).join('')}
function listNets(){return sel.nets.map(i=>`<section>${sel.nets.length>1||sel.title?`<h4>${esc(nick(i))}</h4>`:''}<p>${metal(i)}</p><ul>${rowsOf(i)}</ul></section>`).join('')}
function listPart(){const r=B.copper.parts[sel.part][0],p=D.parts[r],G=p&&D.groups[p[0]],M=new Map();for(const q of B.pins[sel.part])(M.get(q[1])||M.set(q[1],[]).get(q[1])).push(q);
  return `<section>${G?`<p>${esc(G[2])}</p><p>${esc(G[3])} <a href="#${G[0]}">Раздел «${esc(G[1])}»</a></p>`:''}<ul>${[...M].sort((a,b)=>B.copper.pads[B.nets[a[0]]].length-B.copper.pads[B.nets[b[0]]].length).map(([n,L])=>`<li>${netBtn(n)} <em>${pinsT(L,r==='J101')}</em></li>`).join('')}</ul></section>`}
function seek(){const q=$('nvq').value.trim();if(!q){list();return}const n=q.toUpperCase().replace(/С/g,'C').replace(/Р/g,'R').replace(/К/g,'K').replace(/−/g,'-'),low=q.toLowerCase().replace(/−/g,'-'),P=B.copper.parts.map(p=>p[0]).filter(r=>r.startsWith(n)).sort((a,b)=>a.length-b.length||(a<b?-1:1)).slice(0,24),N=B.nets.map((x,i)=>[i,nick(i).toLowerCase().replace(/−/g,'-'),x]).filter(([,a,x])=>a.includes(low)||x.split('/').pop().toUpperCase().includes(n)).sort((a,b)=>a[1].length-b[1].length).slice(0,30);
  $('nvl').innerHTML=P.length||N.length?`<section>${N.length?`<h4>Цепи</h4><p>${N.map(x=>netBtn(x[0])).join(' ')}</p>`:''}${P.length?`<h4>Детали</h4><p>${P.map(btn).join(' ')}</p>`:''}</section>`:'<p>Ничего не найдено. Введите имя цепи, например LINE8, или номер детали, например FB101.</p>'}
function list(){$('nvl').innerHTML=sel.part>=0?listPart():listNets();$('nvl').scrollTop=0}
/* ---- choosing what to show ---- */
let VS,VB;
function pagesOf(){const M=new Map();if(sel.part>=0){const k=B.home.get(B.copper.parts[sel.part][0]);if(k!==undefined)M.set(k,1)}else for(const n of sel.nets)for(const [k,c] of B.where[n])M.set(k,(M.get(k)||0)+(c>0?c+1e4+(B.names[B.nets[n]]&&B.book.pages[k][1]==='power.kicad_sch'?5e3:0):c*1e-3));return [...M].sort((a,b)=>b[1]-a[1]||a[0]-b[0])}
function setSheet(k,fit=true){sheetNow=k;MK=mark();VS.all=[0,0,file().w,file().h];VS.net=MK.box[0]<1e8?MK.box:VS.all;VS.min=46;VS.max=26;for(const b of $('nvs').querySelectorAll('button'))b.setAttribute('aria-pressed',+b.dataset.s===k);const s=$('nvs').querySelector('select');if(s)s.value=k;fit?VS.fit(VS.net,VS.min):VS.paint()}
function go(s,o={}){
  if(o.how!=='back'&&o.how!=='scroll'&&(sel.nets.length||sel.part>=0))hist.push([sel,sheetNow]);if(o.how===undefined)follow=null;
  sel={nets:s.nets||[],part:s.part??-1,title:s.title,at:s.at};$('nvq').value='';
  const r=sel.part>=0?B.copper.parts[sel.part][0]:'',P=pagesOf(),one=sel.nets.length===1?B.nets[sel.nets[0]].split('/').pop():'';
  $('nvt').textContent=r||sel.title||nick(sel.nets[0]);$('nvm').textContent=r?`${partVal(r)}, ${D.values[D.parts[r]?.[1]]?.[1]||''}`.replace(/\u00a0/g,' '):one&&one!==$('nvt').textContent?`в KiCad: ${one}`:'';
  const S=$('nvs'),pick=`<select aria-label="Лист схемы">${P.map(([k])=>`<option value="${k}">${B.book.pages[k][0]}</option>`).join('')}</select>`;S.innerHTML=P.length>3?pick:P.map(([k])=>`<button data-s="${k}">${B.book.pages[k][0]}</button>`).join('');if(P.length<4&&S.scrollWidth>S.clientWidth+1)S.innerHTML=pick;
  const want=o.page??(!o.how&&!o.best&&P.some(([k,c])=>k===sheetNow&&c>0)?sheetNow:P[0]?.[0]??0);setSheet(want);
  const C=B.copper,b=none();if(sel.part>=0){const p=C.parts[sel.part];grow(b,p[2],p[3],p[4],p[5])}else if(sel.at){const [a,n]=sel.at.split('.');for(const N of sel.nets)for(const p of C.pads[B.nets[N]])if(C.parts[p[0]][0]===a&&p[1]===n)grow(b,p[2]-p[4]/2,p[3]-p[5]/2,p[2]+p[4]/2,p[3]+p[5]/2)}
  else for(const n of sel.nets){const N=B.nets[n];for(const p of C.pads[N]||[])grow(b,p[2]-p[4]/2,p[3]-p[5]/2,p[2]+p[4]/2,p[3]+p[5]/2);for(const t of C.tracks[N]||[])for(let i=0;i<t[2].length;i+=2)grow(b,t[2][i],t[2][i+1]);for(const a of C.areas[N]||[])for(let i=0;i<a[1].length;i+=2)grow(b,a[1][i],a[1][i+1])}
  VB.all=[0,0,C.w,C.h];VB.net=b;VB.min=sel.at||sel.part>=0?1600:1100;VB.max=1.6;VB.fit(b,VB.min);list();const l=new Set(sel.nets.flatMap(n=>(C.tracks[B.nets[n]]||[]).map(t=>t[0]===0?0:t[0]===C.layers.length-1?2:1)));$('nvk').innerHTML=[['','спереди'],['in','внутри'],['bk','сзади']].map(([c,t],i)=>l.has(i)?`<span><i class="${c}"></i>${t}</span>`:'').join('');$('nvb').disabled=!hist.length}
function tint(){const p=document.createElement('i');NV.append(p);for(const [k,v] of Object.entries({bg:'bg',pan:'pan',ink:'ink',mut:'mut',mid:'mid',steel:'steel',line:'line',lv:'lv',red:'red',fade:'lv'})){p.style.color=`var(--${v})`;ink[k]=getComputedStyle(p).color}p.remove();VS?.paint();VB?.paint()}
async function open(b){const y=b?.getBoundingClientRect().top;NV.hidden=false;document.body.classList.add('nvo');if(b){scrollBy(0,b.getBoundingClientRect().top-y);const s=b.closest('.sig,tr')?.getBoundingClientRect(),r=b.getBoundingClientRect(),low=NV.offsetWidth<innerWidth*.7?innerHeight:innerHeight-NV.offsetHeight;if(r.bottom>low-12)scrollBy({top:s?s.top-74:Math.min(r.bottom-low+60,r.top-90),behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
  if(!VS){$('nvl').textContent='Загружаю схему и плату…';await load();VS=new View($('nvp1'),drawSheet,pickSheet);VB=new View($('nvp2'),drawBoard,pickBoard);tint();new MutationObserver(tint).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});matchMedia('(prefers-color-scheme:dark)').addEventListener('change',tint);document.fonts?.ready.then(()=>{VS.paint();VB.paint()})}}
const press=b=>{document.querySelectorAll('.see[aria-pressed=true]').forEach(e=>e.setAttribute('aria-pressed','false'));document.querySelectorAll('.hit.on').forEach(e=>e.classList.remove('on'));if(b?.matches('.hit'))b.classList.add('on');else b?.setAttribute('aria-pressed','true')};
let from;
function shut(){const back=NV.contains(document.activeElement);NV.hidden=true;NV.classList.remove('full');$('nvf').textContent='Развернуть';document.body.classList.remove('nvo');press();if(back)from?.focus?.({preventScroll:true})}
async function see(b,how='page'){await open(how==='page'?b:null);press(b);follow=b.closest('.sig');const d=b.dataset;
  if(d.part)go({part:B.ref.get(d.part)},{how});else go({nets:d.see.split('|').map(n=>B.at.get(n)),title:d.t,at:d.at},{how})}
document.addEventListener('click',e=>{const b=e.target.closest('.see,.hit');if(b){see(b);from=b;if(!e.detail)NV.focus()}});
$('nvo').addEventListener('click',()=>{const b=[...document.querySelectorAll('.sig .see')].find(b=>{const q=b.closest('.sig').getBoundingClientRect();return q.top<innerHeight*.6&&q.bottom>innerHeight*.2});if(b)see(b);else if(sel.nets.length||sel.part>=0)open();else see(document.querySelector('#s-18 .see'),'open')});
$('nvl').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;if(b.dataset.more){b.outerHTML=b.dataset.more.split(',').map(i=>btn(B.copper.parts[i][0])).join(' ');return}go(b.dataset.p?{part:+b.dataset.p}:{nets:[+b.dataset.n]},{best:!!$('nvq').value})});
$('nvs').addEventListener('click',e=>{const b=e.target.closest('button');if(b)setSheet(+b.dataset.s)});$('nvs').addEventListener('change',e=>setSheet(+e.target.value));
$('nvb').addEventListener('click',()=>{const h=hist.pop();if(h)go(h[0],{how:'back',page:h[1]})});$('nvx').addEventListener('click',shut);$('nvf').addEventListener('click',()=>{const f=NV.classList.toggle('full');$('nvf').textContent=f?'Уменьшить':'Развернуть'});
$('nvq').addEventListener('input',seek);document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!NV.hidden)shut()});
$('nvv').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;NV.dataset.v=b.dataset.v;for(const x of $('nvv').children)x.setAttribute('aria-pressed',x===b)});
let tick=0;addEventListener('scroll',()=>{if(NV.hidden||!follow||tick||NV.classList.contains('full'))return;tick=setTimeout(()=>{tick=0;if(NV.hidden||!follow)return;const side=NV.offsetWidth<innerWidth*.7,y=(side?innerHeight:innerHeight-NV.offsetHeight)*.45,s=[...document.querySelectorAll('.sig')].find(q=>{const r=q.getBoundingClientRect();return r.top<=y&&r.bottom>y});if(s&&s!==follow){const b=s.querySelector('.see');if(b)see(b,'scroll')}},140)},{passive:true});
