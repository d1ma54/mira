/* The viewer: a net or a part on the KiCad sheet, on the board and in words. A Desk is a sheet and a board that show the same choice. The window (#nv)
   holds one, every walk of tour.js holds one. The data come from nets.py, packed into #nvd. */
const NV=$('nv'),$$=(q,e=document)=>[...e.querySelectorAll(q)],calm=matchMedia('(prefers-reduced-motion:reduce)'),desks=new Set(),ink={};
let B,B0,beatOn=0,KC=null; /* KC: the page is a panel of KiCad, see kicad.js */
const load=()=>B0||=(async()=>B=prep(await new Response(new Blob([Uint8Array.from(atob($('nvd').textContent),c=>c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('deflate'))).json()))();
function prep(d){
  const C=d.copper;d.at=new Map(d.nets.map((n,i)=>[n,i]));d.ref=new Map(C.parts.map((p,i)=>[p[0],i]));d.pins=C.parts.map(()=>[]);
  d.nets.forEach((n,i)=>{for(const p of C.pads[n]||[])d.pins[p[0]].push([p[1],i,p[9]||'',p])});
  const last=C.layers.length-1;C.on=C.parts.map((p,i)=>{const F=new Set(d.pins[i].map(q=>q[3][8]));return F.has(0)&&F.has(last)?3:1<<p[1]});
  for(const f of Object.values(d.book.files)){f.refs=null;f.reft=new Set(f.reft)}
  for(const p of d.book.pages){if(p[5])d.book.files[p[1]].refs=p[5]}
  d.where=d.nets.map(()=>[]);d.home=new Map();d.pinOn=new Map();
  d.book.pages.forEach((p,k)=>{const f=d.book.files[p[1]],seen=new Map();
    f.syms.forEach((s,j)=>{const r=f.refs[j];if(!r)return;const R=shiftRef(r,p[2]);if(!d.home.has(R))d.home.set(R,k);for(const q of s[8]){d.pinOn.set(`${R}.${q[0]}`,k);const n=p[3][q[1]];if(n>=0)seen.set(n,(seen.get(n)||0)+1)}});
    p[3].forEach(n=>{if(n>=0&&!seen.has(n))seen.set(n,0)});Object.values(p[4]).forEach(b=>b.forEach(n=>{if(!seen.has(n))seen.set(n,-1)}));
    for(const [n,c] of seen)d.where[n].push([k,c])});
  d.steps=d.nets.map(()=>[]);for(const [w,S] of Object.entries(d.walks))S.forEach(([U,pu],i)=>U.forEach((v,u)=>v.forEach(n=>d.steps[n].push([w,i,[...pu].findIndex(c=>parseInt(c,16)===u)]))));
  return d;
}
const shiftRef=(r,s)=>s?r.replace(/^([A-Z]+)(\d+)/,(m,a,b)=>a+(+b+s)):r;
const PIN={'+':'вход +','-':'вход −','~':'выход'},nick=i=>{const n=B.nets[i];if(B.names[n])return B.names[n];const c=n.match(/^\/Channels\/CH(\d+)\/(.+)$/);if(c)return `${c[2]}, канал ${c[1]}`;const u=n.match(/^Net-\((.+)-(.+)\)$/);return u?`узел у ${u[1]}, ${PIN[u[2]]||'вывод '+u[2].replace(/^Pad/,'')}`:n.split('/').pop()};
/* one drawing area: pan, zoom, picking, and the arrows that run along the chosen wires */
class View{
  constructor(desk,box,kind){Object.assign(this,{desk,box,kind,k:1,x:0,y:0,w:0,h:0,want:null,phase:9,run:[],skip:[]});[this.cv,this.fc,this.hc]=box.querySelectorAll('canvas');this.g=this.cv.getContext('2d');this.f=this.fc.getContext('2d');this.o=this.hc.getContext('2d');const P=new Map(),cv=this.cv;let moved=0;
    new ResizeObserver(()=>this.size()).observe(cv);
    cv.addEventListener('wheel',e=>{if(!e.ctrlKey&&!desk.free()){desk.advise(e);return}e.preventDefault();this.zoom(Math.exp(-e.deltaY*(e.deltaMode?.05:e.ctrlKey&&Math.abs(e.deltaY)<40?.01:.0016)),e.offsetX,e.offsetY)},{passive:false});
    cv.addEventListener('pointerdown',e=>{cv.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.offsetX,e.offsetY]);if(P.size===1)moved=0});
    cv.addEventListener('pointermove',e=>{const p=P.get(e.pointerId);if(!p){this.hint(e);return}const q=[e.offsetX,e.offsetY];
      if(P.size===2){const o=[...P].find(([i])=>i!==e.pointerId)[1],a=Math.hypot(p[0]-o[0],p[1]-o[1]),b=Math.hypot(q[0]-o[0],q[1]-o[1]);if(a>5)this.zoom(b/a,(q[0]+o[0])/2,(q[1]+o[1])/2);moved=9}
      else{moved+=Math.hypot(q[0]-p[0],q[1]-p[1]);if(moved>4){this.hold();this.x-=(q[0]-p[0])/this.k;this.y-=(q[1]-p[1])/this.k;this.paint();desk.say();desk.light()}}P.set(e.pointerId,q)});
    const up=e=>{if(P.delete(e.pointerId)&&e.type==='pointerup'&&moved<=4&&!P.size){const h=desk['pick'+kind](this.x+e.offsetX/this.k,this.y+e.offsetY/this.k,(e.pointerType==='touch'?14:7)/this.k);if(h){desk.say();desk.take(h.part>=0?{part:h.part}:{nets:[h.net]})}}};
    cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);cv.addEventListener('pointerleave',()=>{desk.say();desk.light()});
    cv.addEventListener('keydown',e=>{const s=60/this.k,m={ArrowLeft:[-s,0],ArrowRight:[s,0],ArrowUp:[0,-s],ArrowDown:[0,s]}[e.key];if(m){e.preventDefault();this.hold();this.x+=m[0];this.y+=m[1];this.paint()}else if(e.key==='+'||e.key==='=')this.zoom(1.4);else if(e.key==='-')this.zoom(1/1.4)});
    box.addEventListener('click',e=>{const a=e.target.closest('button')?.dataset.a;if(a==='in')this.zoom(1.6);if(a==='out')this.zoom(1/1.6);if(a==='fit'&&KC&&kind==='Board')KC.fit(desk);else if(a==='fit')this.near()?this.fit(this.all,0,1):this.fit(this.net,this.min,1)});
    for(const t of ['pointerenter','pointerleave'])cv.addEventListener(t,e=>{desk.over=t==='pointerenter'&&e.pointerType==='mouse';desk.kick(0)})}
  size(){const r=this.cv.getBoundingClientRect(),d=devicePixelRatio||1;if(!r.width||!r.height||this.desk.asleep)return;this.w=r.width;this.h=r.height;for(const c of [this.cv,this.fc,this.hc]){c.width=Math.round(r.width*d);c.height=Math.round(r.height*d)}this.d=d;this.want?this.fit(...this.want):this.paint()}
  hold(){this.want=null;cancelAnimationFrame(this.move)}
  near(){return !!this.want&&this.want[0]===this.net}
  zoom(f,cx=this.w/2,cy=this.h/2){this.hold();const k=Math.min(this.max,Math.max(this.lo||0,this.k*f));this.x+=cx/this.k-cx/k;this.y+=cy/this.k-cy/k;this.k=k;this.paint()}
  fit(b,min=0,glide=0){if(!b)return;cancelAnimationFrame(this.move);this.want=[b,min];if(!this.w)return;const [x0,y0,x1,y1]=b,w=Math.max(x1-x0,min),h=Math.max(y1-y0,min*.6),p=26,a=this.all;this.lo=Math.min((this.w-16)/(a[2]-a[0]),(this.h-16)/(a[3]-a[1]))*.8;
    const k=Math.min((this.w-2*p)/w,(this.h-2*p)/h,this.max),X=(x0+x1)/2,Y=(y0+y1)/2,put=(q,u,v)=>{this.k=q;this.x=u-this.w/2/q;this.y=v-this.h/2/q;this.paint()};
    if(!glide||calm.matches||!this.shown){this.shown=1;put(k,X,Y);return}
    const k0=this.k,X0=this.x+this.w/2/k0,Y0=this.y+this.h/2/k0,t0=performance.now(),go=t=>{const u=Math.max(0,Math.min(1,(t-t0)/340)),e=u*u*(3-2*u),q=k0*(k/k0)**e,s=Math.abs(k/k0-1)<.02?e:(1/k0-1/q)/(1/k0-1/k);put(q,X0+(X-X0)*s,Y0+(Y-Y0)*s);if(u<1)this.move=requestAnimationFrame(go)};this.move=requestAnimationFrame(go)}
  paint(){if(KC&&this.kind==='Board')return;const f=this.box.querySelector('[data-a=fit]'),t=this.near()?f.dataset.all:this.desk.sel.part>=0?'К детали':'К цепи';if(f.textContent!==t)f.textContent=t;if(!this.w||this.due||this.desk.sheet<0)return;this.due=requestAnimationFrame(()=>{this.due=0;if(this.desk.asleep)return;const g=this.g,k=this.k*this.d;g.setTransform(1,0,0,1,0,0);g.fillStyle=ink.pan;g.fillRect(0,0,this.cv.width,this.cv.height);g.setTransform(k,0,0,k,-this.x*k,-this.y*k);g.lineCap=g.lineJoin='round';this.desk['draw'+this.kind](g,this.k,[this.x,this.y,this.x+this.w/this.k,this.y+this.h/this.k],this.d);this.arrows();this.glow()})}
  hint(e){const h=e.pointerType==='mouse'&&this.desk['pick'+this.kind](this.x+e.offsetX/this.k,this.y+e.offsetY/this.k,6/this.k);this.cv.style.cursor=h?'pointer':'grab';const r=h&&h.own>=0?B.copper.parts[h.own][0]:'';this.desk.say(h?(r&&!h.say.startsWith(r)?r+'. ':'')+h.say:'',e);this.desk.light(h?{nets:h.net>=0?[h.net]:[],part:h.part>=0?h.part:h.own??-1,from:this}:null)}
  /* what is under the mouse, in blue, on its own layer: the sheet and the board show the same */
  glow(){const g=this.o,k=this.k*this.d,h=this.desk.hov;if(!h&&!this.lit)return;g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,this.hc.width,this.hc.height);this.lit=!!h;if(!h||!this.w)return;g.setTransform(k,0,0,k,-this.x*k,-this.y*k);g.lineCap=g.lineJoin='round';g.strokeStyle=g.fillStyle=ink.hov;this.desk['glow'+this.kind](g,this.k,[this.x,this.y,this.x+this.w/this.k,this.y+this.h/this.k])}
  /* boxes [[x0,y0,x1,y1],...] of one thing: outlined if `line`, named if in view, otherwise a pointer at the edge */
  mark(g,B,name,line,dash){const k=this.k,W=this.w,H=this.h,v=[this.x,this.y,this.x+W/k,this.y+H/k],own=this.desk.hov.from===this;if(!B.length)return;
    if(line)for(const b of B){const e=Math.max(2/k,(15/k-Math.min(b[2]-b[0],b[3]-b[1]))/2),q=[b[0]-e,b[1]-e,b[2]-b[0]+2*e,b[3]-b[1]+2*e];g.globalAlpha=.26;g.fillRect(...q);g.globalAlpha=1;g.lineWidth=2.4/k;g.setLineDash(dash?[6/k,4/k]:[]);g.strokeRect(...q);g.setLineDash([])}
    const seen=B.filter(b=>b[2]>v[0]&&b[0]<v[2]&&b[3]>v[1]&&b[1]<v[3]);if(seen.length){if(line&&!own)names(g,k,v,this.d,[[name,...seen[0].map((c,i)=>c+(i<2?-3:3)/k),3]]);return}
    const cx=(v[0]+v[2])/2,cy=(v[1]+v[3])/2,D=B.map(b=>[(b[0]+b[2])/2-cx,(b[1]+b[3])/2-cy]).sort((a,b)=>Math.hypot(...a)-Math.hypot(...b))[0],t=Math.min((W/2-12)/Math.max(1e-6,Math.abs(D[0])),(H/2-20)/Math.max(1e-6,Math.abs(D[1])));
    this.pill(g,`${name} ${'→↘↓↙←↖↑↗'[(Math.round(Math.atan2(D[1],D[0])/(Math.PI/4))+8)%8]}`,W/2+D[0]*t,H/2+D[1]*t)}
  pill(g,t,x,y){g.save();g.setTransform(this.d,0,0,this.d,0,0);g.font='600 13px Inter,Arial,sans-serif';g.textAlign='left';const w=g.measureText(t).width+14;x=Math.max(6,Math.min(this.w-w-6,x-w/2));y=Math.max(18,Math.min(this.h-18,y));g.fillStyle=ink.hov;g.fillRect(x,y-12,w,24);g.fillStyle=ink.bg;g.fillText(t,x+7,y+4.5);g.restore()}
  /* run: [points, distance of the start from the source, width]. Small arrowheads move away from the source */
  aim(run){this.lots=new Set(run.map(q=>q[3])).size;this.run=run.map(([p,d,w,i])=>{let l=0;const b=none(),L=[];for(let i=0;i<p.length;i+=2){grow(b,p[i],p[i+1]);if(i){const s=Math.hypot(p[i]-p[i-2],p[i+1]-p[i-1]);L.push(s);l+=s}}return {p,d,w,l,b,L,i}});this.far=Math.max(0,...this.run.map(q=>q.d+q.l))}
  arrows(){const g=this.f,k=this.k,W=this.w,H=this.h;g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,this.fc.width,this.fc.height);if(!this.run.length)return;g.setTransform(this.d,0,0,this.d,0,0);const S=Math.min(46,Math.max(15,this.far*k/2.3)),thin=new Path2D(),fat=new Path2D(),part=this.lots>4?Math.max(1,Math.ceil(14/(k*(this.kind==='Board'?30:2.54)))):1;let n=0;
    for(const {p,d,w,l,b,L,i:who} of this.run){if(who%part||(b[2]-this.x)*k<-9||(b[0]-this.x)*k>W+9||(b[3]-this.y)*k<-9||(b[1]-this.y)*k>H+9)continue;let s=((this.phase-d*k)%S+S)%S,a=0;if(n>2500)break;
      for(let i=0;i<L.length&&s<l*k;i++){const q=L[i]*k;if(q>0&&s<a+q){const ux=(p[2*i+2]-p[2*i])*k/q,uy=(p[2*i+3]-p[2*i+1])*k/q,x0=(p[2*i]-this.x)*k,y0=(p[2*i+1]-this.y)*k,T=w*k>12?fat:thin,h=w*k>12?Math.min(6,w*k*.3):4.4;for(;s<a+q;s+=S){const x=x0+ux*(s-a),y=y0+uy*(s-a);if(this.skip.some(r=>x>r[0]-6&&x<r[2]+6&&y>r[1]-6&&y<r[3]+6))continue;n++;T.moveTo(x+ux*h*1.3,y+uy*h*1.3);T.lineTo(x-ux*h-uy*h,y-uy*h+ux*h);T.lineTo(x-ux*h+uy*h,y-uy*h-ux*h);T.closePath()}}a+=q}}
    g.strokeStyle=ink.bg;g.lineWidth=1.5;g.stroke(thin);g.fillStyle=ink.red;g.fill(thin);g.fillStyle=ink.bg;g.fill(fat)}
}
const poly=(p,n,o=0,close)=>{p.moveTo(n[o],n[o+1]);for(let i=o+2;i<n.length;i+=2)p.lineTo(n[i],n[i+1]);if(close)p.closePath()};
const near=(x,y,n,o=0)=>{let m=1e9;for(let i=o;i<n.length-3;i+=2){const ax=n[i],ay=n[i+1],dx=n[i+2]-ax,dy=n[i+3]-ay,l=dx*dx+dy*dy,t=l?Math.max(0,Math.min(1,((x-ax)*dx+(y-ay)*dy)/l)):0;m=Math.min(m,Math.hypot(x-ax-t*dx,y-ay-t*dy))}return m};
const grow=(b,x0,y0,x1=x0,y1=y0)=>{b[0]=Math.min(b[0],x0,x1);b[1]=Math.min(b[1],y0,y1);b[2]=Math.max(b[2],x0,x1);b[3]=Math.max(b[3],y0,y1);return b},none=()=>[1e9,1e9,-1e9,-1e9];
const shape=(p,s)=>{const n=s.slice(4);if(s[3]===0)poly(p,n);else if(s[3]===1)p.rect(...n);else if(s[3]===2){p.moveTo(n[0]+n[2],n[1]);p.arc(n[0],n[1],n[2],0,7)}else p.addPath(new Path2D(`M${n[0]} ${n[1]}A${n.slice(2).join(' ')}`))};
const ruler=document.createElement('canvas').getContext('2d'),spans=new Map(),widthOf=s=>{let w=spans.get(s);if(w===undefined){ruler.font='600 100px Inter,Arial,sans-serif';spans.set(s,w=ruler.measureText(s).width/100)}return w};
const textBox=t=>{const w=widthOf(t[6])*t[5],x=t[1]-[0,w/2,w][t[3]];return t[4]?[t[1]-t[5],t[2]-w,t[1],t[2]]:[x,t[2]-t[5],x+w,t[2]]};
const size=i=>{const p=B.copper.parts[i];return (p[4]-p[2])*(p[5]-p[3])},refOf=q=>q.slice(0,q.lastIndexOf('.'));
function pad(p,q){const [,,x,y,w,h,a,r]=q;if(r&&Math.abs(w-h)<2){p.moveTo(x+w/2,y);p.arc(x,y,w/2,0,7);return}if(a){const t=-a*Math.PI/180,c=Math.cos(t),s=Math.sin(t);[[-w,-h],[w,-h],[w,h],[-w,h]].forEach(([u,z],i)=>p[i?'lineTo':'moveTo'](x+(u*c-z*s)/2,y+(u*s+z*c)/2));p.closePath();return}p.rect(x-w/2,y-h/2,w,h)}
const FACE=['на лицевой стороне','на обратной стороне'];
const LAY=i=>{const L=B.copper.layers.length-1;return i===0?'спереди':i===L?'сзади':`внутри, слой ${B.copper.layers[i].replace('.Cu','')}`};
/* names of parts next to them: [text, box, kind], kind 1 = the source, on red, 2 = where the wire goes to or comes from on another sheet */
function names(g,k,v,d,L,full=[]){const used=[],badge=[],same=[],at=q=>[(q[0]-v[0])*k,(q[1]-v[1])*k,(q[2]-v[0])*k,(q[3]-v[1])*k],busy=full.map(at),hits=(r,Q)=>Q.some(u=>r[0]<u[2]&&r[2]>u[0]&&r[1]<u[3]&&r[3]>u[1]),fs=12.5,W=(v[2]-v[0])*k,H=(v[3]-v[1])*k;g.save();g.setTransform(d,0,0,d,0,0);g.textAlign='left';g.font=`600 ${fs}px Inter,Arial,sans-serif`;
  for(const [t,x0,y0,x1,y1,hot,left] of [...L].sort((a,b)=>(a[5]===1?0:1)-(b[5]===1?0:1))){const w=g.measureText(t).width,b=at([x0,y0,x1,y1]),e=hot?4:0;if(b[2]<0||b[0]>W||b[3]<0||b[1]>H||hot&&/^(в|из) /.test(t)&&same.some(q=>q[0]===t&&Math.abs(q[1]-b[0])<50&&Math.abs(q[2]-b[1])<34))continue;if(hot)same.push([t,b[0],b[1]]);
    const mid=(b[1]+b[3])/2+fs*.35,R=b[2]+5+e,Q=b[0]-w-5-e,over=b[1]-5-e,below=b[3]+fs+1+e,c=(b[0]+b[2]-w)/2,spots=[...(left?[[Q,mid],[R,mid]]:[[R,mid],[Q,mid]]),[c,over],[c,below],[R,over],[R,below],[Q,over],[Q,below],[Math.min(W-w-8,Math.max(8,c)),Math.min(H-8,Math.max(20,(b[1]+b[3])/2))]].map(([x,y])=>[x,y,[x-2-e,y-fs-e/2,x+w+2+e,y+3+e/2]]).filter(([,,r])=>r[0]>=0&&r[2]<=W&&r[1]>=0&&r[3]<=H&&!hits(r,used)),best=spots.find(q=>!hits(q[2],busy))||spots[0];
    for(const [x,y,r] of best?[best]:[]){used.push(r);
      if(hot){badge.push(r);g.fillStyle=hot===1?ink.red:hot===3?ink.hov:ink.bg;g.fillRect(r[0],r[1],r[2]-r[0],r[3]-r[1]);if(hot===2){g.strokeStyle=ink.ink;g.lineWidth=1;g.strokeRect(r[0],r[1],r[2]-r[0],r[3]-r[1])}g.fillStyle=hot===2?ink.ink:ink.bg}
      else{g.strokeStyle=ink.bg;g.lineWidth=4;g.globalAlpha=.85;g.strokeText(t,x,y);g.globalAlpha=1;g.fillStyle=ink.ink}g.fillText(t,x,y)}}g.restore();return badge}

/* a sheet and a board that show the same choice */
class Desk{
  constructor(root,take,free){Object.assign(this,{root,take,free,sel:{nets:[],part:-1},trail:new Set(),src:new Set(),sheet:-1,side:0,until:0,over:false,live:true,asleep:false,hints:0});const q=s=>root.querySelector(s);this.tabs=q('.nvs');this.key=q('.nvk');this.faces=[...q('.nvd').children];q('.nvd').addEventListener('click',e=>{const b=e.target.closest('button');if(b)this.flip(+b.dataset.f)});this.tip=q('.nvtip');
    this.S=new View(this,q('.p1'),'Sheet');this.P=new View(this,q('.p2'),'Board');this.S.max=26;this.P.max=1.6;
    this.tabs.addEventListener('click',e=>{const b=e.target.closest('button');if(b)this.turn(+b.dataset.s,1)});this.tabs.addEventListener('change',e=>this.turn(+e.target.value,1));desks.add(this)}
  get page(){return B.book.pages[this.sheet]}
  get file(){return B.book.files[this.page[1]]}
  on(c){return this.sel.nets.includes(this.page[3][c])}
  onBus(c){return (this.page[4][c]||[]).some(n=>this.sel.nets.includes(n))}
  say(t='',e){const p=this.tip;clearTimeout(this.tt);if(!t){p.hidden=true;return}p.textContent=t;p.hidden=false;const r=this.root.getBoundingClientRect(),w=p.offsetWidth;p.style.left=Math.max(4,Math.min(e.clientX-r.left+14,r.width-w-8))+'px';p.style.top=Math.max(4,e.clientY-r.top-38)+'px'}
  advise(e){if(this.hints>1)return;this.say('Крупнее и мельче: Ctrl и колесо или кнопки + и −',e);clearTimeout(this.tt);this.tt=setTimeout(()=>{this.say();this.hints++},1600)}
  sleep(on){if(this.asleep===on)return;this.asleep=on;for(const v of [this.S,this.P]){if(on){for(const c of [v.cv,v.fc,v.hc])c.width=c.height=1;v.w=0}else v.size()}}
  /* the arrows run for six seconds after a change and while the mouse is over a picture, then stay where they are */
  kick(ms=6000){this.until=Math.max(this.until,performance.now()+ms);if(!beatOn&&!calm.matches){this.last=0;beatOn=requestAnimationFrame(beat)}}
  beat(t){const run=this.live&&!this.asleep&&(t<this.until||this.over);if(run&&(this.S.run.length||this.P.run.length)){const dt=Math.min(60,t-(this.last||t))*.036;for(const v of [this.S,this.P])if(v.w){v.phase+=dt;v.arrows()}}this.last=t;return run}
  /* ---- under the mouse: the part and the wire there, on both pictures ---- */
  light(h){const s=this.sel,C=B.copper;if(h){let N=h.nets.filter(n=>!s.nets.includes(n)||s.nets.length>1);if(h.part>=0&&h.from)N=N.filter(n=>(C.pads[B.nets[n]]||[]).length<=150);h={...h,nets:N,part:h.part===s.part?-1:h.part};if(!N.length&&h.part<0)h=null}
    const key=h?`${h.part}|${h.nets}|${h.from?.kind}`:'';if(key===(this.hkey||''))return;this.hkey=key;this.hov=h;this.S.glow();this.P.glow()}
  glowSheet(g,k,v){const f=this.file,p=this.page,h=this.hov,px=1/k,V=this.S,on=c=>h.nets.includes(p[3][c]);
    if(h.nets.length){const a=new Path2D(),X=[],put=(w,o)=>{poly(a,w,o);const b=none();for(let i=o;i<w.length;i+=2)grow(b,w[i],w[i+1]);X.push(b)};f.wires.forEach(w=>{if(on(w[0]))put(w,3)});for(const s of f.syms)for(const q of s[8])if(on(q[1]))put(q.slice(2,6),0);g.lineWidth=Math.max(.5,px*3);g.stroke(a);
      if(h.part<0){if(X.length)V.mark(g,X,nick(h.nets[0]));else{const L=uniq(h.nets.flatMap(n=>B.where[n].filter(q=>q[1]>0).map(q=>q[0])));if(L.length)this.elsewhere(g,nick(h.nets[0]),L)}}}
    if(h.part>=0){const R=B.copper.parts[h.part][0],X=f.syms.filter((s,j)=>f.refs[j]&&shiftRef(f.refs[j],p[2])===R).map(s=>s.slice(0,4));if(X.length)V.mark(g,X,R,1);else if(B.home.has(R))this.elsewhere(g,R,[B.home.get(R)])}}
  elsewhere(g,t,L){this.S.pill(g,`${t}: лист «${B.book.pages[L[0]][0]}»${L.length>1?` и ещё ${L.length-1}`:''}`,this.S.w/2,this.S.h)}
  glowBoard(g,k){const C=B.copper,h=this.hov;
    for(const n of h.nets)this.metal(g,n,1/k);
    if(h.nets.length&&h.part<0)this.P.mark(g,h.nets.flatMap(n=>[...(C.pads[B.nets[n]]||[]).map(q=>[q[2]-q[4]/2,q[3]-q[5]/2,q[2]+q[4]/2,q[3]+q[5]/2]),...(C.tracks[B.nets[n]]||[]).map(t=>{const b=none();for(let i=0;i<t[3].length;i+=2)grow(b,t[3][i],t[3][i+1]);return b})]),nick(h.nets[0]));
    if(h.part>=0){const p=C.parts[h.part],o=!this.faced(h.part);this.P.mark(g,[p.slice(2,6)],p[0]+(o?`, ${FACE[p[1]]}`:''),1,o)}}
  /* ---- choosing ---- */
  pages(){const M=new Map(),s=this.sel;if(s.part>=0){const k=B.home.get(B.copper.parts[s.part][0]);if(k!==undefined)M.set(k,1)}else for(const n of s.nets)for(const [k,c] of B.where[n])M.set(k,(M.get(k)||0)+(c>0?c+1e4+(B.names[B.nets[n]]&&B.book.pages[k][1]==='power.kicad_sch'?5e3:0):c*1e-3));return [...M].sort((a,b)=>b[1]-a[1]||a[0]-b[0])}
  show(s,o={}){this.light();this.sel={nets:s.nets||[],part:s.part??-1,title:s.title,at:s.at};this.trail=o.trail||new Set();const C=B.copper,{nets,part,at}=this.sel,E=nets.map(n=>B.ends[n]),P=this.pages();this.src=new Set(E.flatMap(e=>e[0].map(refOf)));this.srcPin=new Set(E.flatMap(e=>e[0]));this.from=new Set(E.flatMap(e=>e[0].map(q=>B.pinOn.get(q))));this.to=new Set(E.flatMap(e=>e[1].map(q=>B.pinOn.get(q))));
    const home=o.home&&P.filter(([k,c])=>c>0&&B.book.pages[k][1]===o.home),mine=home&&(home.find(([k])=>B.book.pages[k][0]===o.name)||home[0]),keep=!o.best&&P.some(([k,c])=>k===this.sheet&&c>0),was=this.sheet;
    this.bar(P);this.turn(o.page??(mine?mine[0]:keep?this.sheet:P[0]?.[0]??0),o.glide);
    const b=none();if(part>=0){const p=C.parts[part];grow(b,p[2],p[3],p[4],p[5])}else if(at){const [a,n]=at.split('.');for(const N of nets)for(const p of C.pads[B.nets[N]])if(C.parts[p[0]][0]===a&&p[1]===n)grow(b,p[2]-p[4]/2,p[3]-p[5]/2,p[2]+p[4]/2,p[3]+p[5]/2)}
    else for(const n of nets){const N=B.nets[n];for(const p of C.pads[N]||[])grow(b,p[2]-p[4]/2,p[3]-p[5]/2,p[2]+p[4]/2,p[3]+p[5]/2);for(const t of C.tracks[N]||[])for(let i=0;i<t[3].length;i+=2)grow(b,t[3][i],t[3][i+1]);for(const a of C.areas[N]||[])for(let i=0;i<a[1].length;i+=2)grow(b,a[1][i],a[1][i+1])}
    const v=this.P;v.all=[0,0,C.w,C.h];v.net=b;v.min=at||part>=0?1600:1100;v.phase=9;v.aim(nets.flatMap(n=>(C.tracks[B.nets[n]]||[]).filter(t=>t[2]>=0).map(t=>[t[3],t[2],t[1],nets.indexOf(n)])));v.fit(b,v.min,o.glide);
    this.count();this.flip(this.face());KC?.show(this);this.kick()}
  /* ---- the two faces of the board: one is on the screen, seen from the front as if the board were glass ---- */
  get outer(){return this.side?B.copper.layers.length-1:0}
  faced(i){return B.copper.on[i]&1<<this.side}
  count(){const C=B.copper,P=new Set(this.sel.nets.flatMap(n=>(C.pads[B.nets[n]]||[]).map(p=>p[0]))),N=[0,0];for(const i of P)for(const f of [0,1])if(C.on[i]&1<<f)N[f]++;this.faces.forEach((b,f)=>{b.querySelector('small').textContent=this.sel.part>=0||!P.size?'':N[f]?`${N[f]} дет.`:'нет'})}
  /* the face to open for a choice: that of the part or the contact, for a wire the one with more of its parts */
  face(){const C=B.copper,{nets,part,at}=this.sel,L=C.layers.length-1;if(part>=0)return C.on[part]===3?this.side:C.parts[part][1];const P=nets.flatMap(n=>C.pads[B.nets[n]]||[]);
    if(at){const [a,n]=at.split('.'),p=P.find(p=>C.parts[p[0]][0]===a&&p[1]===n);if(p&&p[8]>=0)return p[8]===L?1:0}
    const w=[0,0];for(const i of new Set(P.map(p=>p[0])))if(C.on[i]!==3)w[C.parts[i][1]]+=this.src.has(C.parts[i][0])?1.5:1;if(w[0]!==w[1])return +(w[1]>w[0]);for(const p of P)if(p[8]>=0)w[p[8]===L?1:0]++;return w[0]===w[1]?this.side:+(w[1]>w[0])}
  flip(f){const C=B.copper,L=C.layers.length-1;this.side=f;this.faces.forEach((b,i)=>b.setAttribute('aria-pressed',i===f));this.P.cv.setAttribute('aria-label',`Плата, ${FACE[f]}, выбранное показано красным`);
    const l=new Set(this.sel.nets.flatMap(n=>(C.tracks[B.nets[n]]||[]).map(t=>t[0]===this.outer?0:t[0]===0||t[0]===L?2:1)));
    this.key.innerHTML=[['','на этой стороне'],['in','внутри'],['bk','на другой стороне']].map(([c,t],i)=>l.has(i)?`<span><i class="${c}"></i>${t}</span>`:'').join('')+(this.src.size?'<span><b>U1</b> откуда</span>':'')+`<span class="nt">${f?'Плата как стеклянная: лево и право те же, что спереди':'Вид спереди'}</span>`;this.light();this.P.paint();this.P.glow()}
  /* tabs: the sheets with this net, first the one it comes from; then a list of all sheets */
  bar(P){const W=k=>B.book.pages[k][0],tag=k=>this.sel.part>=0||P.length<2?'':this.from.has(k)&&!this.to.has(k)?'откуда':this.to.has(k)&&!this.from.has(k)?'куда':'',Q=P.map(p=>p[0]).sort((a,b)=>(tag(b)==='откуда')-(tag(a)==='откуда')||(tag(b)==='куда')-(tag(a)==='куда')),opt=k=>`<option value="${k}">${W(k)}${tag(k)?`, ${tag(k)}`:''}</option>`,all=B.book.pages.map((_,k)=>`<option value="${k}">${W(k)}</option>`).join(''),
      full=`<select aria-label="Лист схемы">${Q.length?`<optgroup label="Здесь есть это">${Q.map(opt).join('')}</optgroup>`:''}<optgroup label="Все листы">${all}</optgroup></select>`;
    if(Q.length&&Q.length<4){this.tabs.innerHTML=Q.map(k=>`<button type="button" data-s="${k}">${W(k)}${tag(k)?`<small>${tag(k)}</small>`:''}</button>`).join('')+`<select class="sm" aria-label="Другой лист"><option value="-1" hidden>…</option>${all}</select>`;if(this.tabs.scrollWidth<=this.tabs.clientWidth+1)return}this.tabs.innerHTML=full}
  turn(k,glide){this.light();const same=this.sheet===k,s=this.sel;this.sheet=k;const f=this.file,v=this.S;this.mark();v.all=[0,0,f.w,f.h];v.net=this.mk.box[0]<1e8?this.focus():v.all;v.min=this.wide||46;v.phase=9;let hit=0;for(const b of this.tabs.querySelectorAll('button')){const on=+b.dataset.s===k;hit|=on;b.setAttribute('aria-pressed',on)}const L=this.tabs.querySelector('select');if(L)L.value=L.classList.contains('sm')&&hit?-1:k;
    v.aim([...f.wires.filter(w=>w[1]>=0&&this.on(w[0])),...f.buses.filter(w=>w[1]>=0&&this.onBus(w[0]))].map(w=>[w.slice(3),w[1],0,s.nets.indexOf(this.page[3][w[0]])]));v.fit(v.net,v.min,glide&&same);this.kick()}
  /* ---- schematic ---- */
  mark(){const f=this.file,p=this.page,s=this.sel,m={syms:new Set(),box:none(),isle:new Map(),pin:new Map(),say:new Map(),ref:new Set(),big:[]},[atR,atN]=s.at?s.at.split('.'):[],add=(i,...b)=>{grow(m.box,...b);let q=m.isle.get(i);if(!q)m.isle.set(i,q=none());grow(q,...b)};let spot;
    f.syms.forEach((q0,j)=>{const R=f.refs[j]&&shiftRef(f.refs[j],p[2]);if(s.part>=0){if(R===B.copper.parts[s.part][0]){m.syms.add(j);grow(m.box,...q0)}}else{const big=q0[2]-q0[0]>30||q0[3]-q0[1]>30;for(const q of q0[8])if(this.on(q[1])){m.syms.add(j);if(R){const id=`${R}.${q[0]}`,t=q0[7].find(i=>{const t=f.texts[i][6];return t.startsWith(f.refs[j])&&t.length<=f.refs[j].length+1});m.pin.set(id,q[6]);if(t!==undefined){m.say.set(id,shiftRef(f.texts[t][6],p[2]));if(this.srcPin.has(id))big?m.big.push([j,t,q]):m.ref.add(t)}}if(R===atR&&q[0]===atN)spot=q;big?add(q[6],q[2]-3,q[3]-3,q[4]+3,q[5]+3):add(q[6],...q0.slice(0,4))}}});
    if(s.part<0){for(const w of f.wires)if(this.on(w[0]))for(let i=3;i<w.length;i+=2)add(w[2],w[i],w[i+1]);if(m.box[0]>1e8)for(const w of f.buses)if(this.onBus(w[0]))for(let i=3;i<w.length;i+=2)add(w[2],w[i],w[i+1]);for(const [c,t,i] of f.tags)if(this.on(c)&&m.isle.has(i))add(i,f.texts[t][1]-6,f.texts[t][2]-2,f.texts[t][1]+6,f.texts[t][2]+1)}
    if(spot){const [,,x,y,u,w]=spot;m.box=grow(none(),Math.min(x,u)-14,Math.min(y,w)-10,Math.max(x,u)+14,Math.max(y,w)+10);m.isle.clear()}
    this.mk=m;m.away=s.part>=0?[]:this.away();return m}
  /* a wire drawn in several places of a sheet: show the place of its source large enough to read, with the neighbours that still fit */
  focus(){const m=this.mk,v=this.S,W=(v.w||480)-60,H=(v.h||560)-60,k=b=>Math.min(W/Math.max(1,b[2]-b[0]),H/Math.max(1,b[3]-b[1])),E=this.sel.nets.map(n=>B.ends[n]);if(this.sel.part>=0||m.isle.size<2||k(m.box)>=4.3)return m.box;
    const S=uniq(E.flatMap(e=>e[0]).map(q=>m.pin.get(q)).filter(i=>i!==undefined)),T=uniq(E.flatMap(e=>e[1]).map(q=>m.pin.get(q)).filter(i=>i!==undefined)),i=S[0]??T[0];if(i===undefined)return m.box;let b=[...m.isle.get(i)];const mid=q=>Math.hypot(q[0]+q[2]-b[0]-b[2],q[1]+q[3]-b[1]-b[3]);
    for(const [L,lim] of [[S,2.7],[T,4.3],[[...m.isle.keys()],4.6]])for(const j of [...L].sort((x,y)=>mid(m.isle.get(x))-mid(m.isle.get(y)))){const c=grow([...b],...m.isle.get(j));if(k(c)>=lim)b=c}return b}
  /* at a written name: where the wire comes from or goes to, if that is not joined here by a drawn line */
  away(){const f=this.file,p=this.page,o=[],bus=new Set(f.tags.filter(t=>this.onBus(t[0])).map(t=>t[2]));for(const [c,t,i,port] of f.tags){const wide=this.onBus(c);if(!wide&&(!this.on(c)||bus.has(i))||port==='t')continue;const N=wide?p[4][c].filter(n=>this.sel.nets.includes(n)):[p[3][c]],S=uniq(N.flatMap(n=>B.ends[n][0])),T=uniq(N.flatMap(n=>B.ends[n][1]));if(!S.length)continue;const q=f.texts[t],b=textBox(q),here=S.some(a=>this.mk.pin.get(a)===i),R=uniq((here?T:S).filter(a=>this.mk.pin.get(a)!==i).map(a=>this.mk.say.get(a)||refOf(a)));if(R.length)o.push([`${here?'в':'из'} ${R[0]}${R.length>1?` и ещё ${R.length-1}`:''}`,...b,here?2:1,q[3]===2])}return o}
  drawSheet(g,k,v,d){const f=this.file,p=this.page,s=this.sel,mk=this.mk,px=1/k,any=s.nets.length||s.part>=0,dim=any?ink.mid:ink.ink,T=f.texts;
    if(!f.base){f.base=new Map();f.shapes.forEach(s=>{const q=s[0]===7?`n${s[1]}`:`${s[2]}|${s[1]}`;let b=f.base.get(q);if(!b)f.base.set(q,b=new Path2D());shape(b,s)});f.wp=new Path2D();f.wires.forEach(w=>poly(f.wp,w,3));f.bp=new Path2D();f.buses.forEach(w=>poly(f.bp,w,3))}
    g.fillStyle=ink.bg;g.fillRect(0,0,f.w,f.h);
    for(const [q,b] of f.base){if(q[0]==='n'){g.strokeStyle=ink.line;g.lineWidth=Math.max(+q.slice(1),px);g.stroke(b);continue}const [full,w]=q.split('|');if(full==='1'){g.fillStyle=ink.pan;g.fill(b)}else if(full==='2'){g.fillStyle=dim;g.fill(b)}g.strokeStyle=dim;g.lineWidth=Math.max(+w,px*.8);g.stroke(b)}
    g.strokeStyle=dim;g.lineWidth=Math.max(.15,px);g.stroke(f.wp);g.lineWidth=Math.max(.4,px*1.6);g.strokeStyle=any?ink.line:ink.lv;g.stroke(f.bp);
    if(this.trail.size){const a=new Path2D();f.wires.forEach(w=>{if(this.trail.has(p[3][w[0]]))poly(a,w,3)});for(const s of f.syms)for(const q of s[8])if(this.trail.has(p[3][q[1]]))poly(a,q.slice(2,6));g.strokeStyle=ink.mut;g.lineWidth=Math.max(.3,px*1.9);g.stroke(a)}
    g.fillStyle=dim;for(const d of f.dots)if(!this.on(d[0])){g.beginPath();g.arc(d[1],d[2],.45,0,7);g.fill()}
    for(const j of mk.syms){const q0=f.syms[j];g.strokeStyle=s.part>=0||q0[4]?ink.red:ink.ink;for(let i=q0[5];i<q0[6];i++){const q=f.shapes[i],b=new Path2D();shape(b,q);if(q[2]){g.fillStyle=q[2]===1?ink.bg:g.strokeStyle;g.fill(b)}g.lineWidth=Math.max(q[1]*1.3,px*1.3);g.stroke(b)}}
    if(s.part<0){g.strokeStyle=g.fillStyle=ink.red;const b=new Path2D();f.buses.forEach(w=>{if(this.onBus(w[0]))poly(b,w,3)});g.globalAlpha=.45;g.lineWidth=Math.max(.7,px*2);g.stroke(b);g.globalAlpha=1;const a=new Path2D();f.wires.forEach(w=>{if(this.on(w[0]))poly(a,w,3)});for(const s of f.syms)for(const q of s[8])if(this.on(q[1]))poly(a,q.slice(2,6));g.lineWidth=Math.max(.4,px*2.4);g.stroke(a);for(const d of f.dots)if(this.on(d[0])){g.beginPath();g.arc(d[1],d[2],Math.max(.65,px*2.6),0,7);g.fill()}}
    for(const b of f.boxes){g.strokeStyle=dim;g.lineWidth=Math.max(.25,px);g.strokeRect(...b.slice(0,4))}
    const far=k<4.6,red=new Set(mk.ref),named=new Set();if(!far)for(const [j,t,q] of mk.big){const b=textBox(T[t]);if(!T[t][4]&&b[0]>v[0]&&b[2]<v[2]&&b[1]>v[1]&&b[3]<v[3]&&Math.hypot(b[0]+b[2]-q[2]-q[4],b[1]+b[3]-q[3]-q[5])*k<340){named.add(j);red.add(t)}}
    const hot=new Set(s.part<0?f.tags.filter(t=>this.on(t[0])||this.onBus(t[0])).map(t=>t[1]):[]),own=new Set([...mk.syms].flatMap(j=>f.syms[j][7]));
    g.save();g.setTransform(d,0,0,d,0,0);
    T.forEach((t,i)=>{const s=t[5]*k,x=(t[1]-v[0])*k,y=(t[2]-v[1])*k;if(s<6.2||any&&k<4.6&&own.has(i)&&!hot.has(i)||x<-400||x>(v[2]-v[0])*k+400||y<-200||y>(v[3]-v[1])*k+200)return;const h=hot.has(i),src=red.has(i)&&!t[4];if(src){g.font=`600 ${s}px Inter,Arial,sans-serif`;const w=g.measureText(f.reft.has(i)?shiftRef(t[6],p[2]):t[6]).width,x0=x-[0,w/2,w][t[3]];g.fillStyle=ink.red;g.fillRect(x0-4,y-s*.92,w+8,s*1.25)}g.fillStyle=src?ink.bg:h?ink.red:own.has(i)?ink.ink:any?ink.fade:t[0]===7||t[0]===2?ink.mut:ink.ink;g.font=`${h||own.has(i)&&t[0]===1?600:400} ${s}px Inter,Arial,sans-serif`;g.textAlign=['left','center','right'][t[3]];const str=f.reft.has(i)?shiftRef(t[6],p[2]):t[6];if(t[4]){g.save();g.translate(x,y);g.rotate(t[4]*Math.PI/180);g.fillText(str,0,0);g.restore()}else g.fillText(str,x,y)});
    g.restore();
    this.S.skip=[];if(!any)return;const seen=new Set(),large=s=>s[2]-s[0]>30||s[3]-s[1]>30,id=j=>shiftRef(f.refs[j],p[2]);this.S.skip=names(g,k,v,d,[...[...mk.syms].filter(j=>f.refs[j]).map(j=>{const s=f.syms[j],P=s[8].filter(q=>this.on(q[1])),q=large(s)?P.find(q=>this.srcPin.has(`${id(j)}.${q[0]}`))||P[0]:0,own=s[7].map(i=>f.texts[i][6]).find(t=>t.startsWith(f.refs[j])&&t.length<=f.refs[j].length+1)||f.refs[j],R=shiftRef(own,p[2]),h=!named.has(j)&&s[8].some(q=>this.srcPin.has(`${id(j)}.${q[0]}`))?1:0;return q?[R,Math.min(q[2],q[4]),Math.min(q[3],q[5]),Math.max(q[2],q[4]),Math.max(q[3],q[5]),h]:[R,s[0],s[1],s[2],s[3],far?h:0]}).filter(q=>(far||q[5])&&!seen.has(q[0])&&seen.add(q[0])),...(k>1.7?mk.away:[])].slice(0,70),[...[...hot,...(far?[]:own)].map(i=>textBox(T[i])),...[...mk.syms].map(j=>f.syms[j]).filter(s=>!large(s)).map(s=>s.slice(0,4))])}
  symAt(x,y){const f=this.file;let best=-1,a=1e9;f.syms.forEach((s,j)=>{if(f.refs[j]&&x>=s[0]&&x<=s[2]&&y>=s[1]&&y<=s[3]&&(s[2]-s[0])*(s[3]-s[1])<a){a=(s[2]-s[0])*(s[3]-s[1]);best=j}});return best<0?-1:B.ref.get(shiftRef(f.refs[best],this.page[2]))??-1}
  pickSheet(x,y,r){const f=this.file,p=this.page;let m=r,c=-1,own=-1;for(const w of f.wires){const d=near(x,y,w,3);if(d<m){m=d;c=w[0]}}let pin='';const at=this.symAt(x,y);f.syms.forEach((s,j)=>{for(const q of s[8]){const d=near(x,y,q,2);if(d<m&&p[3][q[1]]>=0){m=d;c=q[1];own=f.refs[j]?B.ref.get(shiftRef(f.refs[j],p[2]))??-1:-1;pin=f.refs[j]?`${shiftRef(f.refs[j],p[2])}, вывод ${q[0]}: `:''}}});
    if(c>=0&&p[3][c]>=0)return {net:p[3][c],part:-1,own:own>=0?own:at,say:pin+nick(p[3][c])};
    for(const [c2,t] of f.tags){const q=f.texts[t],b=textBox(q);if(!q[4]&&p[3][c2]>=0&&x>b[0]&&x<b[2]&&y<b[3]+.5&&y>b[1])return {net:p[3][c2],part:-1,say:nick(p[3][c2])}}
    if(at>=0){const R=B.copper.parts[at][0];return {part:at,say:`${R}, ${partVal(R)}`}}return null}
  /* ---- board ---- */
  drawBoard(g,k,v,d){const C=B.copper,s=this.sel,f=this.side,O=this.outer,px=1/k,mm=k*100,any=s.nets.length||s.part>=0,b=n=>B.nets[n];
    if(!C.base){const two=()=>[new Path2D(),new Path2D()];C.base=new Path2D();C.edge.forEach(e=>poly(C.base,e,0,1));C.pd=two();for(const q of Object.values(C.pads))for(const p of q)for(const i of [0,1])if(p[8]<0||(p[8]>0?1:0)===i)pad(C.pd[i],p);C.bd=[two(),two()];C.parts.forEach((p,n)=>{for(const i of [0,1])if(C.on[n]&1<<i)C.bd[i][size(n)>90000?0:1].rect(p[2],p[3],p[4]-p[2],p[5]-p[3])});
      const L=C.layers.length-1;C.ct=[new Map(),new Map()];for(const q of Object.values(C.tracks))for(const t of q)if(t[0]===0||t[0]===L){const M=C.ct[t[0]?1:0];let a=M.get(t[1]);if(!a)M.set(t[1],a=new Path2D());poly(a,t[3])}
      C.vd=two();for(const Q of Object.values(C.vias))for(const q of Q)for(const i of [0,1])if(i?q[4]===L:q[3]===0){C.vd[i].moveTo(q[0]+q[2]/2,q[1]);C.vd[i].arc(q[0],q[1],q[2]/2,0,7)}}
    g.fillStyle=ink.bg;g.fill(C.base);g.strokeStyle=ink.mut;g.lineWidth=px*1.2;g.stroke(C.base);
    g.fillStyle=ink.pan;for(const q of C.bd[f])g.fill(q);
    if(mm>7){g.strokeStyle=ink.line;for(const [w,a] of C.ct[f]){g.lineWidth=Math.max(w,px*.6);g.stroke(a)}g.fillStyle=ink.line;g.fill(C.vd[f])}
    g.fillStyle=ink.steel;g.fill(C.pd[f]);g.strokeStyle=ink.mid;g.lineWidth=px;g.stroke(C.bd[f][0]);if(mm>5)g.stroke(C.bd[f][1]);
    const ref=new Set();if(this.trail.size){g.strokeStyle=g.fillStyle=ink.mut;for(const n of this.trail){const p=new Path2D(),N=b(n);for(const t of C.tracks[N]||[]){const q=new Path2D();poly(q,t[3]);g.lineWidth=Math.max(Math.min(t[1],30),px*1.5);g.globalAlpha=t[0]===O?.6:.25;g.stroke(q)}g.globalAlpha=.45;for(const q of (C.pads[N]||[]).filter(q=>q[8]<0||q[8]===O).slice(0,60))pad(p,q);g.fill(p)}g.globalAlpha=1}
    if(s.part<0)for(const n of s.nets){g.fillStyle=g.strokeStyle=ink.red;this.metal(g,n,px,ref)}
    else ref.add(s.part);
    const few=ref.size<=60,off=s.part>=0&&!this.faced(s.part);for(const i of ref){const p=C.parts[i],x=p[2],y=p[3],w=p[4]-x,h=p[5]-y;if(few||w*h*k*k>500){g.strokeStyle=s.part>=0?ink.red:ink.ink;g.lineWidth=px*(s.part>=0?2.4:1.4);g.setLineDash(off?[5*px,3*px]:[]);g.strokeRect(x,y,w,h);g.setLineDash([])}}
    /* the source of the wire may stand on the other face: only its outline and where it is */
    const back=s.part<0&&!s.at&&this.src.size<4?[...this.src].map(r=>B.ref.get(r)).filter(i=>i!==undefined&&!this.faced(i)):[];g.strokeStyle=ink.red;g.lineWidth=1.4*px;g.setLineDash([5*px,3*px]);for(const i of back){const p=C.parts[i];g.strokeRect(p[2],p[3],p[4]-p[2],p[5]-p[3])}g.setLineDash([]);
    const told=this.titles(g,k,v,d,ref,few);
    if(s.at){const [a,n]=s.at.split('.'),q=s.nets.flatMap(i=>C.pads[b(i)]).find(p=>C.parts[p[0]][0]===a&&p[1]===n),e=3*px;g.strokeStyle=ink.ink;g.lineWidth=2.4*px;g.strokeRect(q[2]-q[4]/2-e,q[3]-q[5]/2-e,q[4]+2*e,q[5]+2*e);names(g,k,v,d,[[`контакт ${n}`,q[2]-q[4]/2-e,q[3]-q[5]/2-e,q[2]+q[4]/2+e,q[3]+q[5]/2+e]]);return}
    this.P.skip=[];if(any)this.P.skip=names(g,k,v,d,off?[[`${C.parts[s.part][0]}, ${FACE[C.parts[s.part][1]]}`,...C.parts[s.part].slice(2,6),0]]:[...ref].filter(i=>!told.has(i)).sort((a,c)=>this.src.has(C.parts[c][0])-this.src.has(C.parts[a][0])||size(c)-size(a)).slice(0,few?60:12).map(i=>{const p=C.parts[i],h=s.part<0&&this.src.has(p[0])?1:0;if(h&&size(i)>90000){const q=s.nets.flatMap(n=>C.pads[b(n)]).find(q=>q[0]===i);return [p[0],q[2]-q[4]/2,q[3]-q[5]/2,q[2]+q[4]/2,q[3]+q[5]/2,h]}return [p[0],p[2],p[3],p[4],p[5],h]}).concat(back.map(i=>[`${C.parts[i][0]}, ${FACE[C.parts[i][1]]}`,...C.parts[i].slice(2,6),1])),few?[...ref].filter(i=>size(i)<90000).map(i=>C.parts[i].slice(2,6)):[])}
  /* the number of every part of this face on the part itself, as soon as it fits */
  titles(g,k,v,d,ref,few){const C=B.copper,told=new Set();g.save();g.setTransform(d,0,0,d,0,0);g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';g.strokeStyle=ink.bg;
    C.parts.forEach((p,i)=>{if(!this.faced(i)||p[4]<v[0]||p[2]>v[2]||p[5]<v[1]||p[3]>v[3]||few&&ref.has(i)&&this.src.has(p[0]))return;const own=ref.has(i);const w=(p[4]-p[2])*k,h=(p[5]-p[3])*k,up=h>w*1.15,a=Math.max(w,h),b=Math.min(w,h),s=Math.min(13,b*.72,a*.94/widthOf(p[0]));if(s<7)return;if(own)told.add(i);
      g.save();g.translate(((p[2]+p[4])/2-v[0])*k,((p[3]+p[5])/2-v[1])*k);if(up)g.rotate(-Math.PI/2);g.font=`600 ${s}px Inter,Arial,sans-serif`;g.lineWidth=3;g.globalAlpha=.8;g.strokeText(p[0],0,0);g.globalAlpha=1;g.fillStyle=own?ink.ink:ink.mut;g.fillText(p[0],0,0);g.restore()});g.restore();return told}
  /* the copper of one net in the colour that is set: this face solid, inner layers paler, the other face dashed. `ref` gets its parts on this face */
  metal(g,n,px,ref){const C=B.copper,N=B.nets[n],L=C.layers.length-1,O=this.outer,far=l=>l!==O&&(l===0||l===L),here=q=>q[8]<0||q[8]===O;
      for(const a of C.areas[N]||[]){const p=new Path2D();a.slice(1).forEach(r=>poly(p,r,0,1));g.globalAlpha=a[0]===O?.42:far(a[0])?.12:.22;g.fill(p,'evenodd');g.globalAlpha=1}
      for(const a of C.drops[N]||[])if(!far(a[0])){const p=new Path2D();a.slice(1).forEach(r=>poly(p,r,0,1));g.globalAlpha=a[0]===O?1:.5;g.fill(p,'evenodd')}g.globalAlpha=1;
      const rank=l=>l===O?2:far(l)?0:1;for(const t of [...(C.tracks[N]||[])].sort((x,y)=>rank(x[0])-rank(y[0]))){const p=new Path2D(),o=far(t[0]),w=o?Math.min(t[1],Math.max(12,px*2)):t[1];poly(p,t[3]);g.lineWidth=Math.max(w,px*(o?1.6:2.2));g.globalAlpha=[.75,.5,1][rank(t[0])];g.setLineDash(o?[px*5,px*4+w]:[]);g.stroke(p)}g.setLineDash([]);g.globalAlpha=1;
      const many=(C.pads[N]||[]).length>150;for(const q of C.vias[N]||[]){const on=this.side?q[4]===L:q[3]===0;g.globalAlpha=on?1:.45;g.beginPath();g.arc(q[0],q[1],Math.max(q[2]/2,px*(many?1.2:on?2.4:1.6)),0,7);g.fill()}g.globalAlpha=1;
      const p=new Path2D(),o=new Path2D();for(const q of C.pads[N]||[]){pad(here(q)?p:o,q);if(this.faced(q[0]))ref?.add(q[0])}if(!many){g.lineWidth=px;g.globalAlpha=.55;g.setLineDash([2.5*px,2*px]);g.stroke(o);g.setLineDash([]);g.globalAlpha=1}g.fill(p);g.lineWidth=px*(many?.6:1.6);g.stroke(p)}
  /* only what is drawn can be pointed at: this face, and all the copper of the chosen wires */
  pickBoard(x,y,r){const C=B.copper,sel=this.sel,O=this.outer,L=C.layers.length-1;let m=r,h=null;const put=(d,n,say,bonus=0,own=-1)=>{d-=sel.nets.includes(n)?r*.3:0;d-=bonus;if(d<m){m=d;h={net:n,part:-1,own,say}}};
    B.nets.forEach((N,n)=>{const all=sel.nets.includes(n)||this.trail.has(n);for(const p of C.pads[N]||[]){if(p[8]>=0&&p[8]!==O)continue;const dx=Math.max(0,Math.abs(x-p[2])-p[4]/2),dy=Math.max(0,Math.abs(y-p[3])-p[5]/2),d=Math.hypot(dx,dy);if(d<r)put(d,n,`${C.parts[p[0]][0]}, вывод ${p[1]}: ${nick(n)}`,r*.3,p[0])}
      for(const q of C.vias[N]||[]){if(!all&&(this.side?q[4]!==L:q[3]!==0))continue;const d=Math.max(0,Math.hypot(x-q[0],y-q[1])-q[2]/2);if(d<r)put(d,n,`${nick(n)}, переход между слоями`)}
      for(const t of C.tracks[N]||[]){if(!all&&t[0]!==O)continue;const d=Math.max(0,near(x,y,t[3])-t[1]/2);if(d<r)put(d,n,`${nick(n)}: дорожка ${(t[1]/100).toFixed(2).replace('.',',').replace(/0$/,'')} мм, ${LAY(t[0])}`,t[0]===O?r*.1:0)}});
    let best=-1,a=1e12;C.parts.forEach((p,i)=>{if(this.faced(i)&&x>=p[2]&&x<=p[4]&&y>=p[3]&&y<=p[5]&&size(i)<a){a=size(i);best=i}});if(h){if(h.own<0)h.own=best;return h}return best>=0?{part:best,say:`${C.parts[best][0]}, ${partVal(C.parts[best][0])}`}:null}
}
function beat(t){let on=0;for(const d of desks)on|=d.beat(t);beatOn=on?requestAnimationFrame(beat):0}
function tint(){const p=document.createElement('i');NV.append(p);for(const [k,v] of Object.entries({bg:'bg',pan:'pan',ink:'ink',mut:'mut',mid:'mid',steel:'steel',line:'line',lv:'lv',red:'red',hov:'hov',fade:'lv'})){p.style.color=`var(--${v})`;ink[k]=getComputedStyle(p).color}p.remove();for(const d of desks){d.S.paint();d.P.paint()}}
new MutationObserver(tint).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});matchMedia('(prefers-color-scheme:dark)').addEventListener('change',tint);tint();document.fonts?.ready.then(()=>{spans.clear();for(const d of desks){d.S.paint();d.P.paint()}});

/* the mouse over a wire or a part of a drawing or of a list: the same light in the pictures beside it */
let lit;document.addEventListener('pointerover',e=>{if(e.pointerType!=='mouse')return;const b=e.target.closest?.('.hit,.see,button[data-p],button[data-n]'),w=b?.closest('.walk'),d=b&&(w?[...desks].find(d=>d.root===w):NV.hidden?0:W1);if(lit&&lit!==d)lit.light();lit=d;if(!d)return;
  const q=b.dataset,r=q.part||q.p,N=q.see?q.see.split('|').map(n=>B.at.get(n)):q.n?[+q.n]:[];d.light({nets:r?[]:N.filter(n=>n>=0),part:r?B.ref.get(r)??-1:-1})});

/* ---- words: where a wire comes from, what it carries, where it goes ---- */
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
  return '<ul>'+[...G].map(([k,L])=>L.length===1?`<li>${btn(L[0][0])} ${esc(k)}, ${pinsT(...L[0])}${on&&L[0][1].length===1?next(L[0][0],L[0][1][0]):''}</li>`:`<li>${more(L.map(q=>btn(q[0])),L.length>4?1:4)} ${esc(k)}, ${L.length}\u00a0шт.</li>`).join('')+'</ul>'}
const uniq=L=>[...new Set(L)],pinsOf=n=>(B.copper.pads[B.nets[n]]||[]).map(p=>B.copper.parts[p[0]][0]+'.'+p[1]);
function sides(N){const S=uniq(N.flatMap(n=>B.ends[n][0])),R=uniq(N.flatMap(n=>B.ends[n][1])).filter(q=>!S.includes(q)),H=uniq(N.flatMap(pinsOf)).filter(q=>!S.includes(q)&&!R.includes(q));return [S,R,H]}
/* a step in words: source, what goes there, receivers, small parts at the wire, copper */
function card(N,x){const [S,R,H]=sides(N),gnd=N.length===1&&B.nets[N[0]]==='GND';
  return `<dl class="wd">${S.length?`<dt>Откуда</dt><dd>${who(S)}</dd>`:''}<dt>Что идёт</dt><dd>${x[0]}</dd><dt>Куда</dt><dd><p>${x[1]}</p>${R.length?who(R,1):''}</dd>${H.length&&!gnd?`<dt>Рядом</dt><dd>${who(H,1)}</dd>`:''}${N.length>1?`<dt>Провода</dt><dd class="ws2">${more(N.map(netBtn),6)}</dd>`:''}<dt>На плате</dt><dd>${metal(N)}</dd></dl>`}
const words=n=>{const [w,i,c]=B.steps[n][0],[,,X,px]=B.walks[w][i];return X[parseInt(px[c],16)]};
/* rows with an explanation of every part, for one net */
function rowsOf(i,P){const M=split(P),refs=[...M.keys()].sort((a,b)=>rank(a)-rank(b)||a.length-b.length||(a<b?-1:1)),G=new Map(),pack=refs.length>14;
  for(const r of refs){const p=D.parts[r],k=pack?`${p?.[0]}|${rank(r)}|${partVal(r)}`:r;(G.get(k)||G.set(k,[]).get(k)).push(r)}
  return '<ul>'+[...G.values()].map(R=>{const r=R[0],p=D.parts[r],what=p?D.groups[p[0]][2]:'',q=M.get(r);return `<li>${more(R.map(btn),3)} <em>${esc(role(r))}, ${R.length===1?pinsT(r,q):`${R.length}\u00a0шт.`}</em>${R.length===1&&q.length===1?next(r,q[0]):''}${what?`<small>${esc(what)}</small>`:''}</li>`}).join('')+'</ul>'}
const trips=n=>B.steps[n].map(([w,i,c])=>`<a href="#w-${w}" data-walk="${w}" data-i="${i}" data-c="${c}">${TOUR[w]}, шаг ${i+1}</a>`).join(', ');
function listNets(sel){const N=sel.nets,one=n=>{const [S,R,H]=sides([n]),x=words(n);return `<p>${x[0]}</p>${S.length?`<h5>Откуда</h5>${rowsOf(n,S)}`:''}<h5>Куда</h5><p>${x[1]}</p>${R.length?rowsOf(n,R):''}${H.length?`<h5>${S.length?'Рядом':'Кто подключён'}</h5>${rowsOf(n,H)}`:''}<h5>На плате</h5><p>${metal([n])}</p><p>По шагам: ${trips(n)}.</p>`};
  if(N.length>3){const [S,R]=sides(N),k=uniq(N.map(n=>B.steps[n][0].slice(0,2).join('.')));return `<section>${sel.what?`<p>${sel.what}</p>`:''}<h5>Откуда</h5>${who(S)}<h5>Куда</h5>${who(R,1)}<h5>Провода</h5><p>${N.map(netBtn).join(' ')}</p><h5>На плате</h5><p>${metal(N)}</p><p>По шагам: ${uniq(k.slice(0,4).map(q=>trips(N[k.indexOf(q)]))).join(', ')}.</p></section>`}
  return N.map(i=>`<section>${N.length>1||sel.title?`<h4>${esc(nick(i))}</h4>`:''}${one(i)}</section>`).join('')}
function listPart(sel){const r=B.copper.parts[sel.part][0],p=D.parts[r],G=p&&D.groups[p[0]],M=new Map();for(const q of B.pins[sel.part])(M.get(q[1])||M.set(q[1],[]).get(q[1])).push(q[0]);const side=(n,P)=>B.ends[n][0].some(q=>P.includes(q))?0:B.ends[n][1].some(q=>P.includes(q))?1:2,L=[...M].map(([n,q])=>[n,q,side(n,q.map(x=>r+'.'+x))]).sort((a,b)=>pinsOf(a[0]).length-pinsOf(b[0]).length);
  return `<section>${G?`<p>${esc(G[2])}</p><p>${esc(G[3])} <a href="#${G[0]}">Раздел «${esc(G[1])}»</a></p>`:''}${[[1,'Приходит'],[0,'Уходит'],[2,'Ещё подключено']].map(([k,t])=>{const Q=L.filter(q=>q[2]===k);return Q.length?`<h5>${t}</h5><ul>${Q.map(([n,q])=>`<li>${netBtn(n)} <em>${pinsT(r,q)}</em></li>`).join('')}</ul>`:''}).join('')}</section>`}
const heading=(sel,small)=>{const r=sel.part>=0?B.copper.parts[sel.part][0]:'',t=r||sel.title||nick(sel.nets[0]),one=sel.nets.length===1?B.nets[sel.nets[0]].split('/').pop():'';return [t,r?`${partVal(r)}, ${D.values[D.parts[r]?.[1]]?.[1]||''}`.replace(/\u00a0/g,' '):one&&one!==t?`в KiCad: ${one}`:'']};
/* a button in a list: a part, a net or «ещё» */
function pressed(b){const d=b.dataset;if(d.more){b.outerHTML=d.more;return null}return d.p?{part:B.ref.get(d.p)}:d.n?{nets:[+d.n]}:null}

/* ---- the window ---- */
let W1,hist=[],follow=null,from;
const free=()=>!NV.hidden,sel=()=>W1?.sel;
function go(s,o={}){const d=W1;if(o.how!=='back'&&o.how!=='scroll'&&(d.sel.nets.length||d.sel.part>=0))hist.push([d.sel,d.sheet]);if(o.how===undefined)follow=null;$('nvq').value='';d.show(s,{page:o.page,best:!!o.how||o.best,glide:!o.how||o.how==='back'});d.sel.what=s.what;const [t,m]=heading(d.sel);$('nvt').textContent=t;$('nvm').textContent=m;list();$('nvb').disabled=!hist.length}
function list(){const s=W1.sel;$('nvl').innerHTML=s.part>=0?listPart(s):listNets(s);$('nvl').scrollTop=0}
function seek(){const q=$('nvq').value.trim();if(!q){list();return}const n=q.toUpperCase().replace(/С/g,'C').replace(/Р/g,'R').replace(/К/g,'K').replace(/−/g,'-'),low=q.toLowerCase().replace(/−/g,'-'),P=B.copper.parts.map(p=>p[0]).filter(r=>r.startsWith(n)).sort((a,b)=>a.length-b.length||(a<b?-1:1)).slice(0,24),N=B.nets.map((x,i)=>[i,nick(i).toLowerCase().replace(/−/g,'-'),x]).filter(([,a,x])=>a.includes(low)||x.split('/').pop().toUpperCase().includes(n)).sort((a,b)=>a[1].length-b[1].length).slice(0,30);
  $('nvl').innerHTML=P.length||N.length?`<section>${N.length?`<h5>Цепи</h5><p>${N.map(x=>netBtn(x[0])).join(' ')}</p>`:''}${P.length?`<h5>Детали</h5><p>${P.map(btn).join(' ')}</p>`:''}</section>`:'<p>Ничего не найдено. Введите имя цепи, например LINE8, или номер детали, например FB101.</p>'}
async function open(b){if(KC&&b)await KC.mode('look');const y=b?.getBoundingClientRect().top;NV.hidden=false;document.body.classList.add('nvo');if(b){scrollBy(0,b.getBoundingClientRect().top-y);const s=b.closest('.sig,tr')?.getBoundingClientRect(),r=b.getBoundingClientRect(),low=NV.offsetWidth<innerWidth*.7?innerHeight:innerHeight-NV.offsetHeight;if(r.bottom>low-12)scrollBy({top:s?s.top-74:Math.min(r.bottom-low+60,r.top-90),behavior:calm.matches?'auto':'smooth'})}
  if(!W1){$('nvl').textContent='Загружаю схему и плату…';await load();W1=new Desk(NV,s=>go(s),free)}}
const press=b=>{document.querySelectorAll('.see[aria-pressed=true]').forEach(e=>e.setAttribute('aria-pressed','false'));document.querySelectorAll('.hit.on').forEach(e=>e.classList.remove('on'));if(b?.matches('.hit'))b.classList.add('on');else b?.setAttribute('aria-pressed','true')};
function shut(){const back=NV.contains(document.activeElement);NV.hidden=true;NV.classList.remove('full');$('nvf').textContent='Развернуть';document.body.classList.remove('nvo');press();if(back)from?.focus?.({preventScroll:true})}
async function see(b,how='page'){await open(how==='page'?b:null);press(b);follow=b.closest('.sig');const d=b.dataset;
  if(d.part)go({part:B.ref.get(d.part)},{how});else go({nets:d.see.split('|').map(n=>B.at.get(n)),title:d.t,at:d.at},{how})}
document.addEventListener('click',e=>{const b=e.target.closest('.see,.hit');if(b){see(b);from=b;if(!e.detail)NV.focus()}});
$('nvo').addEventListener('click',()=>{const b=[...document.querySelectorAll('.sig .see')].find(b=>{const q=b.closest('.sig').getBoundingClientRect();return q.top<innerHeight*.6&&q.bottom>innerHeight*.2});if(b)see(b);else if(W1&&(sel().nets.length||sel().part>=0))open();else see(document.querySelector('#s-18 .see'),'open')});
$('nvl').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const s=pressed(b);if(s)go(s,{best:!!$('nvq').value})});
$('nvb').addEventListener('click',()=>{const h=hist.pop();if(h)go(h[0],{how:'back',page:h[1]})});$('nvx').addEventListener('click',shut);$('nvf').addEventListener('click',()=>{const f=NV.classList.toggle('full');$('nvf').textContent=f?'Уменьшить':'Развернуть'});
$('nvq').addEventListener('input',seek);document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!KC&&!NV.hidden&&!document.body.classList.contains('wfull'))shut()});
$('nvv').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;NV.dataset.v=b.dataset.v;for(const x of $('nvv').children)x.setAttribute('aria-pressed',x===b)});
let tick=0;addEventListener('scroll',()=>{if(NV.hidden||!follow||tick||NV.classList.contains('full'))return;tick=setTimeout(()=>{tick=0;if(NV.hidden||!follow)return;const side=NV.offsetWidth<innerWidth*.7,y=(side?innerHeight:innerHeight-NV.offsetHeight)*.45,s=[...document.querySelectorAll('.sig')].find(q=>{const r=q.getBoundingClientRect();return r.top<=y&&r.bottom>y});if(s&&s!==follow){const b=s.querySelector('.see');if(b)see(b,'scroll')}},140)},{passive:true});
