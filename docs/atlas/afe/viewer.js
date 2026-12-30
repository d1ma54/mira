/* The drawings: a KiCad sheet and the two faces of the board, all with one choice (Desk). The data come from nets.py, packed into #nvd.
   Red is what is open, blue is what is under the mouse or marked by a click. A click never moves a picture. */
const $$=(q,e=document)=>[...e.querySelectorAll(q)],calm=matchMedia('(prefers-reduced-motion:reduce)'),ink={},uniq=L=>[...new Set(L)];
let B,B0,beatOn=0,KC=null; /* KC: the page is a panel of KiCad, see kicad.js */
/* the functions of the card in the order of the signal; every block of the map belongs to one */
const ZONES=[['Слот и линии','slot line'],['Управление','fpga reg eep flash osc jtag led'],['Задаёт напряжение','dac sub'],['Держит линию','amp rng sw'],['Измеряет ток','cur prec'],['Осциллограф','sin sadc'],['Питание','filt pm15 buck ldo']].map(([t,b])=>[t,b.split(' ')]);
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
  d.block=new Map(d.map.blocks.map((b,i)=>[b[0],i]));d.zone=d.map.blocks.map(b=>ZONES.findIndex(z=>z[1].includes(b[0])));
  d.blockOf=C.parts.map(()=>-1);d.map.blocks.forEach((b,i)=>{b[5]=b[4].map(r=>d.ref.get(r));if(b[0]!=='line')for(const p of b[5])d.blockOf[p]=i});
  d.rail=new Map(d.rails.map((r,i)=>[r[0],i]));
  return d;
}
const shiftRef=(r,s)=>s?r.replace(/^([A-Z]+)(\d+)/,(m,a,b)=>a+(+b+s)):r;
const eq=(a,b)=>!!a&&!!b&&a.every((v,i)=>v===b[i]);
const PIN={'+':'вход +','-':'вход −','~':'выход'},nick=i=>{const n=B.nets[i];if(B.names[n])return B.names[n];if(/^Net-/.test(n)&&B.steps[i][0])return (B.nk||=[])[i]||=byWork(i);const c=n.match(/^\/Channels\/CH(\d+)\/(.+)$/);if(c)return `${c[2]}, канал ${c[1]}`;const u=n.match(/^Net-\((.+)-(.+)\)$/);return u?`узел у ${u[1]}, ${PIN[u[2]]||'вывод '+u[2].replace(/^Pad/,'')}`:n.split('/').pop()};
/* a wire without a name in the schematic is called by its work, the title of its step in a walk; several of one step differ by a pin or a part,
   the same wires of the channels by the channel, those common to eight channels by their chip */
function byWork(i){const [w,k,c]=B.steps[i][0],[U,pu,,,t]=B.walks[w][k],u=pu[c],each=TOUR[w][2],one=each&&[...pu].filter(x=>x===u).length===1,of=n=>B.nets[n].match(/^Net-\((.+?)[A-Z]?-(.+)\)$/)?.[1],M=uniq(each?U[parseInt(u,16)]:U.flat()).filter(n=>/^Net-/.test(B.nets[n])&&!B.names[B.nets[n]]);
  const chip=n=>(B.copper.pads[B.nets[n]]||[]).find(p=>/^[UJ]/.test(refAt(p[0]))),pin=p=>(p[9]||'вывод '+p[1]).replace(/^P[A-Z]\d+[A-Z]\//,'').replace(/^D\d_/,'').replace(/^VIN([+-]).*$/,'$1').replace(/^(.*?)-$/,'$1−'),both=n=>{const p=chip(n);return p&&`${refAt(p[0])} ${pin(p)}`};
  const by=[n=>chip(n)&&pin(chip(n)),n=>chip(n)&&refAt(chip(n)[0]),both,n=>both(n)||of(n),of].find(f=>M.every(f)&&new Set(M.map(f)).size===M.length)||of,own=M.length>1?by(i):'',at=one?`канал ${c}`:each&&chip(i)?refAt(chip(i)[0]):'';
  return [t.replace(/<[^>]+>/g,''),own,own.includes(at)?'':at].filter(Boolean).join(', ')}
const refAt=i=>B.copper.parts[i][0],chanOf=r=>{const n=+r.match(/\d+/)?.[0];return n>=700?Math.floor(n/100)-7:-1};
/* a choice: some nets, or some parts */
const keyOf=s=>s.parts?.length?'p'+s.parts:'n'+(s.nets||[])+(s.at?'@'+s.at:'');

/* one drawing area: pan, zoom, picking, and small arrows along the chosen wires */
class View{
  constructor(desk,box,kind,face=0){Object.assign(this,{desk,box,kind,face,k:1,x:0,y:0,w:0,h:0,want:null,phase:9,run:[],skip:[]});[this.cv,this.fc,this.hc]=box.querySelectorAll('canvas');this.g=this.cv.getContext('2d');this.f=this.fc.getContext('2d');this.o=this.hc.getContext('2d');const P=new Map(),cv=this.cv;let moved=0;
    new ResizeObserver(()=>this.size()).observe(cv);
    cv.addEventListener('wheel',e=>{e.preventDefault();if(!this.still)this.zoom(Math.exp(-e.deltaY*(e.deltaMode?.05:e.ctrlKey&&Math.abs(e.deltaY)<40?.01:.0016)),e.offsetX,e.offsetY)},{passive:false});
    cv.addEventListener('pointerdown',e=>{cv.setPointerCapture(e.pointerId);P.set(e.pointerId,[e.offsetX,e.offsetY]);if(P.size===1)moved=0});
    cv.addEventListener('pointermove',e=>{const p=P.get(e.pointerId);if(!p){this.hint(e);return}const q=[e.offsetX,e.offsetY];
      if(P.size===2&&!this.still){const o=[...P].find(([i])=>i!==e.pointerId)[1],a=Math.hypot(p[0]-o[0],p[1]-o[1]),b=Math.hypot(q[0]-o[0],q[1]-o[1]);if(a>5)this.zoom(b/a,(q[0]+o[0])/2,(q[1]+o[1])/2);moved=9}
      else{moved+=Math.hypot(q[0]-p[0],q[1]-p[1]);if(moved>4&&!this.still){this.hold();this.x-=(q[0]-p[0])/this.k;this.y-=(q[1]-p[1])/this.k;this.paint();desk.app.over(null)}}P.set(e.pointerId,q)});
    const up=e=>{if(P.delete(e.pointerId)&&e.type==='pointerup'&&moved<=4&&!P.size)desk.app.press(this.pick(e,e.pointerType==='touch'?14:7),e,this)};
    cv.addEventListener('pointerup',up);cv.addEventListener('pointercancel',up);cv.addEventListener('pointerleave',()=>desk.app.over(null));
    cv.addEventListener('keydown',e=>{const s=60/this.k,m={ArrowLeft:[-s,0],ArrowRight:[s,0],ArrowUp:[0,-s],ArrowDown:[0,s]}[e.key];if(this.still)return;if(m){e.preventDefault();this.hold();this.x+=m[0];this.y+=m[1];this.paint()}else if(e.key==='+'||e.key==='=')this.zoom(1.4);else if(e.key==='-')this.zoom(1/1.4)})}
  pick(e,r){if(!this.w)return null;const t=this.tags?.find(q=>e.offsetX>q[0]&&e.offsetX<q[2]&&e.offsetY>q[1]&&e.offsetY<q[3]);if(t)return {nets:[],parts:[],zone:t[4]};this.desk.side=this.face;return this.desk['pick'+this.kind](this.x+e.offsetX/this.k,this.y+e.offsetY/this.k,r/this.k)}
  hint(e){if(e.pointerType!=='mouse')return;const h=this.pick(e,6);this.cv.style.cursor=h?'pointer':this.still?'default':'grab';this.desk.app.over(h,this)}
  size(){const r=this.cv.getBoundingClientRect(),d=devicePixelRatio||1;if(!r.width||!r.height){this.w=0;return}const [w,h]=this.was||[r.width,r.height];this.was=[r.width,r.height];this.w=r.width;this.h=r.height;for(const c of [this.cv,this.fc,this.hc]){c.width=Math.round(r.width*d);c.height=Math.round(r.height*d)}this.d=d;this.now=1;if(this.still&&this.all)this.fit(this.all);else if(this.want)this.fit(...this.want);else{this.x+=(w-r.width)/2/this.k;this.y+=(h-r.height)/2/this.k;this.paint()}this.now=0}
  hold(){this.want=null;cancelAnimationFrame(this.move)}
  near(){return eq(this.want?.[0],this.net)}
  whole(){return eq(this.want?.[0],this.all)}
  /* a picture as it was left. It stood by a box: by the same box again, the window may have another size since */
  back([x,y,k,want]){if(want)this.fit(...want);else{this.hold();this.x=x;this.y=y;this.k=k;this.paint()}}
  sees(b){const m=8/this.k;return !!this.w&&b[0]>this.x+m&&b[1]>this.y+m&&b[2]<this.x+this.w/this.k-m&&b[3]<this.y+this.h/this.k-m}
  /* bring a box to the middle at the same scale; smaller only if it does not fit, larger only if it is hardly seen */
  centre(b){if(!this.w||this.still)return;const s=Math.max(b[2]-b[0],b[3]-b[1]),k=Math.max(this.k,Math.min(this.max,30/Math.max(s,1e-6))),w=Math.max(b[2]-b[0],(this.w-52)/k),h=Math.max(b[3]-b[1],(this.h-52)/k),x=(b[0]+b[2])/2,y=(b[1]+b[3])/2;this.fit([x-w/2,y-h/2,x+w/2,y+h/2],0,1)}
  zoom(f,cx=this.w/2,cy=this.h/2){this.hold();const k=Math.min(this.max,Math.max(this.lo||0,this.k*f));this.x+=cx/this.k-cx/k;this.y+=cy/this.k-cy/k;this.k=k;this.paint()}
  fit(b,min=0,glide=0){if(!b)return;cancelAnimationFrame(this.move);this.want=[b,min];if(!this.w)return;const [x0,y0,x1,y1]=b,w=Math.max(x1-x0,min),h=Math.max(y1-y0,min*.6),p=this.still?7:26,t=this.still?14:0,a=this.all;this.lo=Math.min((this.w-16)/(a[2]-a[0]),(this.h-16)/(a[3]-a[1]))*.8;
    const k=Math.min((this.w-2*p)/w,(this.h-2*p-t)/h,this.max),X=(x0+x1)/2,Y=(y0+y1)/2,put=(q,u,v)=>{this.k=q;this.x=u-this.w/2/q;this.y=v-(this.h+t)/2/q;this.paint()};
    if(!glide||calm.matches||!this.shown){this.shown=1;put(k,X,Y);return}
    const k0=this.k,X0=this.x+this.w/2/k0,Y0=this.y+this.h/2/k0,t0=performance.now(),go=t=>{const u=Math.max(0,Math.min(1,(t-t0)/300)),e=u*u*(3-2*u),q=k0*(k/k0)**e,s=Math.abs(k/k0-1)<.02?e:(1/k0-1/q)/(1/k0-1/k);put(q,X0+(X-X0)*s,Y0+(Y-Y0)*s);if(u<1)this.move=requestAnimationFrame(go)};this.move=requestAnimationFrame(go)}
  /* the other face shows the same place at the same scale */
  link(){const t=this.twin;if(!t||this.still||t.k===this.k&&t.x===this.x&&t.y===this.y||t.w!==this.w)return;t.k=this.k;t.x=this.x;t.y=this.y;t.want=this.want;t.shown=1;t.paint()}
  paint(){this.link();this.desk.app.zoomed(this);if(!this.w||this.kind==='Sheet'&&this.desk.sheet<0)return;if(this.now){cancelAnimationFrame(this.due);this.draw();return}this.due||=requestAnimationFrame(()=>this.draw())}
  draw(){this.due=0;if(!this.w||!this.cv.width)return;const g=this.g,k=this.k*this.d;this.desk.side=this.face;g.setTransform(1,0,0,1,0,0);g.fillStyle=ink.pan;g.fillRect(0,0,this.cv.width,this.cv.height);g.setTransform(k,0,0,k,-this.x*k,-this.y*k);g.lineCap=g.lineJoin='round';this.skip=[];this.desk['draw'+this.kind](g,this.k,[this.x,this.y,this.x+this.w/this.k,this.y+this.h/this.k],this.d,this);this.arrows();this.glow()}
  /* what is under the mouse and what is marked, in blue, on its own layer. An empty layer is hidden: the web view of KiCad keeps showing its last picture */
  glow(){const g=this.o,k=this.k*this.d,D=this.desk,h=D.hov,M=D.marks,on=h||M.length;if(!on&&!this.lit)return;g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,this.hc.width,this.hc.height);this.lit=!!on;this.hc.style.visibility=on?'':'hidden';if(!on||!this.w||this.kind==='Sheet'&&D.sheet<0)return;D.side=this.face;this.said=new Map();this.lit2=[];g.setTransform(k,0,0,k,-this.x*k,-this.y*k);g.lineCap=g.lineJoin='round';g.strokeStyle=g.fillStyle=ink.hov;for(const q of h?[...M,h]:M){D.hov=q;D['glow'+this.kind](g,this.k,[this.x,this.y,this.x+this.w/this.k,this.y+this.h/this.k],this)}D.hov=h;if(this.said.size)names(g,this.k,[this.x,this.y,this.x+this.w/this.k,this.y+this.h/this.k],this.d,[...this.said.values()].reverse(),this.lit2)}
  /* boxes [[x0,y0,x1,y1],...] of one thing: outlined if `line`, named if in view, otherwise a pointer at the edge */
  mark(g,L,name,line,thin){const k=this.k,W=this.w,H=this.h,v=[this.x,this.y,this.x+W/k,this.y+H/k],own=this.desk.hov.from===this;if(!L.length)return;
    if(line)for(const b of L){const e=Math.max(2/k,((this.still?11:15)/k-Math.min(b[2]-b[0],b[3]-b[1]))/2),q=[b[0]-e,b[1]-e,b[2]-b[0]+2*e,b[3]-b[1]+2*e];if(!thin){g.globalAlpha=.26;g.fillRect(...q);g.globalAlpha=1}g.lineWidth=2.4/k;g.strokeRect(...q)}
    const seen=L.filter(b=>b[2]>v[0]&&b[0]<v[2]&&b[3]>v[1]&&b[1]<v[3]);if(seen.length){if(line){this.lit2.push(...seen);if(!own&&!(this.kind==='Sheet'&&this.desk.sup))this.said.set(name,[name,...seen[0].map((c,i)=>c+(i<2?-3:3)/k),3]);else this.said.delete(name)}return}
    if(this.desk.hov.quiet)return;
    const cx=(v[0]+v[2])/2,cy=(v[1]+v[3])/2,D=L.map(b=>[(b[0]+b[2])/2-cx,(b[1]+b[3])/2-cy]).sort((a,b)=>Math.hypot(...a)-Math.hypot(...b))[0],t=Math.min((W/2-12)/Math.max(1e-6,Math.abs(D[0])),(H/2-20)/Math.max(1e-6,Math.abs(D[1])));
    this.pill(g,`${name} ${'→↘↓↙←↖↑↗'[(Math.round(Math.atan2(D[1],D[0])/(Math.PI/4))+8)%8]}`,W/2+D[0]*t,H/2+D[1]*t)}
  pill(g,t,x,y){g.save();g.setTransform(this.d,0,0,this.d,0,0);g.font='600 13px Inter,Arial,sans-serif';g.textAlign='left';const w=g.measureText(t).width+14;x=Math.max(6,Math.min(this.w-w-6,x-w/2));y=Math.max(18,Math.min(this.h-18,y));g.fillStyle=ink.hov;g.fillRect(x,y-12,w,24);g.fillStyle=ink.bg;g.fillText(t,x+7,y+4.5);g.restore()}
  /* run: [points, distance of the start from the source, width]. Small arrowheads look away from the source */
  aim(run){this.lots=new Set(run.map(q=>q[3])).size;this.run=run.map(([p,d,w,i])=>{let l=0;const b=none(),L=[];for(let i=0;i<p.length;i+=2){grow(b,p[i],p[i+1]);if(i){const s=Math.hypot(p[i]-p[i-2],p[i+1]-p[i-1]);L.push(s);l+=s}}return {p,d,w,l,b,L,i}});this.far=Math.max(0,...this.run.map(q=>q.d+q.l))}
  arrows(){const g=this.f,k=this.k,W=this.w,H=this.h;g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,this.fc.width,this.fc.height);const on=this.run.length&&!this.still;this.fc.style.visibility=on?'':'hidden';if(!on)return;g.setTransform(this.d,0,0,this.d,0,0);const S=Math.min(46,Math.max(15,this.far*k/2.3)),thin=new Path2D(),fat=new Path2D(),part=this.lots>4?Math.max(1,Math.ceil(14/(k*(this.kind==='Board'?30:2.54)))):1;let n=0;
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
function names(g,k,v,d,L,full=[],strict){const used=[],badge=[],same=[],at=q=>[(q[0]-v[0])*k,(q[1]-v[1])*k,(q[2]-v[0])*k,(q[3]-v[1])*k],busy=full.map(at),hits=(r,Q)=>Q.some(u=>r[0]<u[2]&&r[2]>u[0]&&r[1]<u[3]&&r[3]>u[1]),fs=12.5,W=(v[2]-v[0])*k,H=(v[3]-v[1])*k;g.save();g.setTransform(d,0,0,d,0,0);g.textAlign='left';g.font=`600 ${fs}px Inter,Arial,sans-serif`;
  for(const [t,x0,y0,x1,y1,hot,left,first] of [...L].sort((a,b)=>(a[5]===1?0:1)-(b[5]===1?0:1))){const w=g.measureText(t).width,b=at([x0,y0,x1,y1]),e=hot?4:0;if(b[2]<0||b[0]>W||b[3]<0||b[1]>H||hot&&/^(в|из) /.test(t)&&same.some(q=>q[0]===t&&Math.abs(q[1]-b[0])<50&&Math.abs(q[2]-b[1])<34))continue;if(hot)same.push([t,b[0],b[1]]);
    const mid=(b[1]+b[3])/2+fs*.35,R=b[2]+5+e,Q=b[0]-w-5-e,over=b[1]-5-e,below=b[3]+fs+1+e,c=(b[0]+b[2]-w)/2,spots=[...(left?[[Q,mid],[R,mid]]:[[R,mid],[Q,mid]]),[c,over],[c,below],[R,over],[R,below],[Q,over],[Q,below],[Math.min(W-w-8,Math.max(8,c)),Math.min(H-8,Math.max(20,(b[1]+b[3])/2))]].sort((p,q)=>first?(q[0]===c&&q[1]===(first>0?below:over))-(p[0]===c&&p[1]===(first>0?below:over))||(q[0]===c)-(p[0]===c):0).map(([x,y])=>[x,y,[x-2-e,y-fs-e/2,x+w+2+e,y+3+e/2]]).filter(([,,r])=>r[0]>=0&&r[2]<=W&&r[1]>=0&&r[3]<=H&&!hits(r,used)),best=spots.find(q=>!hits(q[2],busy))||(strict?null:spots[0]);
    for(const [x,y,r] of best?[best]:[]){used.push(r);
      if(hot){badge.push(r);g.fillStyle=hot===1?ink.red:hot===3?ink.hov:ink.bg;g.fillRect(r[0],r[1],r[2]-r[0],r[3]-r[1]);if(hot===2){g.strokeStyle=ink.ink;g.lineWidth=1;g.strokeRect(r[0],r[1],r[2]-r[0],r[3]-r[1])}g.fillStyle=hot===2?ink.ink:ink.bg}
      else{g.strokeStyle=ink.bg;g.lineWidth=4;g.globalAlpha=.85;g.strokeText(t,x,y);g.globalAlpha=1;g.fillStyle=ink.ink}g.fillText(t,x,y)}}g.restore();return strict?used:badge}

/* the sheet and the two faces of the board with one choice. app: over(h,view), press(h,event,view), zoomed(view) */
class Desk{
  constructor(root,app){Object.assign(this,{root,app,sel:{nets:[],parts:[]},trail:new Set(),src:new Set(),srcPin:new Set(),sheet:-1,side:0,marks:[],hov:null,zones:false,until:0});const q=s=>root.querySelector(s),C=B.copper;
    this.tabs=q('.nvs');this.S=new View(this,q('.p1'),'Sheet');this.F=[0,1].map(f=>new View(this,q('.f'+f),'Board',f));this.S.max=26;this.views=[this.S,...this.F];for(const v of this.F){v.max=1.6;v.twin=this.F[1-v.face];v.all=v.net=[0,0,C.w,C.h];v.want=[v.all,0]}
    const go=k=>{this.app.leave?.();const F=this.foc;if(k===-2)k=F?B.pinOn.get([...F.pins][0]):this.book[0]?.[0]??0;this.turn(k,{go:1});if(F&&!this.sup)this.unit()};this.tabs.addEventListener('click',e=>{const b=e.target.closest('button');if(b)go(+b.dataset.s)});this.tabs.addEventListener('change',e=>go(+e.target.value));let w=0;new ResizeObserver(()=>{if(this.tabs.clientWidth===w)return;w=this.tabs.clientWidth;if(this.sheet>=0){this.bar(this.pages());this.press()}}).observe(this.tabs)}
  get page(){return B.book.pages[this.sheet]}
  get file(){return B.book.files[this.page[1]]}
  get outer(){return this.side?B.copper.layers.length-1:0}
  /* foc: the part chosen on the open step, see focusOf in app.js. Then only its own wires are lit */
  get lit(){const F=this.foc;return F?F.whole?F.own:F.nets:this.sel.nets}
  get sup(){return this.sheet>=0&&this.page[1]==='#supply'}
  on(c){return this.lit.includes(this.page[3][c])}
  onBus(c){const L=this.lit;return (this.page[4][c]||[]).some(n=>L.includes(n))}
  pale(n){return this.trail.has(n)||this.sup&&this.page.up.has(n)||!!this.foc&&this.sel.nets.includes(n)&&!this.lit.includes(n)}
  /* a drawn symbol belongs to one of these parts; on the drawing of a supply one symbol may stand for several */
  holds(j,R){const f=this.file,r=f.refs[j];return !!r&&(R.has(shiftRef(r,this.page[2]))||!!f.many?.get(j)?.some(q=>R.has(q)))}
  /* the pins of a chosen part instead of the whole path, or the whole path again. The pictures stay */
  only(F){if(!F&&!this.foc)return;this.foc=F;if(F&&this.sup&&!this.file.refs.includes(refAt(F.p)))supplyPage(this.sel.nets,[refAt(F.p)],...this.room(),this.sel.only);if(this.sheet>=0)this.mark();this.aims();for(const v of this.views)v.paint()}
  room(){const b=this.S.cv.getBoundingClientRect();return b.width>50&&b.height>50?[b.width,b.height]:[950,380]}
  get route(){return supplyWay(this.file,this.foc.p,this.foc.own)}
  aims(){const f=this.file,F=this.foc,N=this.lit,C=B.copper,last=C.layers.length-1;let L;if(this.sup&&F&&!F.whole){let d=0;L=this.route.segs.map(p=>{const q=[p,d,0,0];for(let i=2;i<p.length;i+=2)d+=Math.hypot(p[i]-p[i-2],p[i+1]-p[i-1]);return q})}
    else L=F?.pow?[]:[...f.wires.filter(w=>w[1]>=0&&this.on(w[0])),...f.buses.filter(w=>w[1]>=0&&this.onBus(w[0]))].map(w=>[w.slice(3),w[1],0,N.indexOf(this.page[3][w[0]])]);this.S.aim(L);
    for(const v of this.F)v.aim(F?.pow?[]:N.flatMap((n,j)=>(C.tracks[B.nets[n]]||[]).filter(t=>t[2]>=0&&(t[0]===(v.face?last:0)||t[0]>0&&t[0]<last)).map(t=>[t[3],t[2],t[1],j])))}
  faced(i){return B.copper.on[i]&1<<this.side}
  /* the arrows run for a moment after a step of a walk, otherwise they stand */
  kick(ms){this.until=performance.now()+ms;if(!beatOn&&!calm.matches){this.last=0;beatOn=requestAnimationFrame(t=>this.beat(t))}}
  beat(t){if(t>this.until){beatOn=0;return}const dt=Math.min(60,t-(this.last||t))*.036;for(const v of this.views)if(v.w&&v.run.length&&!v.still){v.phase+=dt;v.arrows()}this.last=t;beatOn=requestAnimationFrame(t=>this.beat(t))}
  /* ---- under the mouse: the same on every picture. h: nets, parts, zone (a block of the map), from (the view under the mouse) ---- */
  light(h){const s=this.sel,C=B.copper;if(h){let N=(h.nets||[]).filter(n=>h.at||!s.nets.includes(n)||s.nets.length>1),P=h.parts||[];if(P.length&&(h.from||h.board))N=N.filter(n=>(C.pads[B.nets[n]]||[]).length<=150);if(P.length&&String(P)===String(s.parts))P=[];h={zone:-1,...h,nets:N,parts:P};if(!N.length&&!P.length&&h.zone<0)h=null}
    const key=h?`${h.at||''}|${h.parts}|${h.nets}|${h.zone}|${h.from?this.views.indexOf(h.from):''}`:'';if(key===(this.hkey||''))return;this.hkey=key;this.hov=h;for(const v of this.views)v.glow();KC?.hover(this)}
  glowSheet(g,k,v,V){const f=this.file,p=this.page,h=this.hov,px=1/k,on=c=>h.nets.includes(p[3][c]);
    if(h.at){const [a,n]=h.at.split('.'),R=new Set([a]),X=[],stub=f.stub?.get(h.at);if(stub)X.push([Math.min(stub[0],stub[2]),stub[1],Math.max(stub[0],stub[2]),stub[3]]);else f.syms.forEach((s,j)=>{if(this.holds(j,R))for(const q of s[8])if(q[0]===n)X.push([Math.min(q[2],q[4]),Math.min(q[3],q[5]),Math.max(q[2],q[4]),Math.max(q[3],q[5])])});V.mark(g,X,pinName(h.at),1);if(powered(h.nets[0]))return}
    if(h.nets.length){const a=new Path2D(),X=[],put=(w,o)=>{poly(a,w,o);const b=none();for(let i=o;i<w.length;i+=2)grow(b,w[i],w[i+1]);X.push(b)};f.wires.forEach(w=>{if(on(w[0]))put(w,3)});for(const s of f.syms)for(const q of s[8])if(on(q[1]))put(q.slice(2,6),0);g.lineWidth=Math.max(.5,px*3);g.stroke(a);
      if(!h.parts.length&&!h.at){if(X.length)V.mark(g,X,nick(h.nets[0]));else{const L=uniq(h.nets.flatMap(n=>B.where[n].filter(q=>q[1]>0).map(q=>q[0])));if(L.length)this.elsewhere(g,nick(h.nets[0]),L)}}}
    if(h.parts.length){const R=new Set(h.parts.map(refAt)),r=R.values().next().value;let Q=f.syms.map((s,j)=>j).filter(j=>this.holds(j,R));if(R.size===1&&Q.length>1&&this.sel.nets.length){const own=Q.filter(j=>f.syms[j][8].some(q=>this.sel.nets.includes(p[3][q[1]])));if(own.length)Q=own}const X=Q.map(j=>f.syms[j].slice(0,4));if(X.length&&(R.size===1||f.many&&X.length===1))V.mark(g,X,R.size===1?r:`${R.size} шт.`,1,!!this.foc||this.sup);else if(X.length){g.globalAlpha=.22;for(const b of X)g.fillRect(b[0]-1,b[1]-1,b[2]-b[0]+2,b[3]-b[1]+2);g.globalAlpha=1;g.lineWidth=2*px;for(const b of X)g.strokeRect(b[0]-1,b[1]-1,b[2]-b[0]+2,b[3]-b[1]+2)}else if(R.size===1&&B.home.has(r))this.elsewhere(g,r,[B.home.get(r)])}}
  elsewhere(g,t,L){if(!this.hov.quiet)this.S.pill(g,`${t}: лист «${B.book.pages[L[0]][0]}»${L.length>1?` и ещё ${L.length-1}`:''}`,this.S.w/2,this.S.h)}
  glowBoard(g,k,v,V){const C=B.copper,h=this.hov,f=this.side,px=1/k,L=C.layers.length-1,P=h.parts.filter(i=>this.faced(i)),box=(x,y,w,h)=>[x-w/2,y-h/2,x+w/2,y+h/2];
    if(h.zone>=0){const z=this.zoned()[f][h.zone];if(z){g.globalAlpha=.3;g.fill(z[0]);g.globalAlpha=1;g.lineWidth=2.2*px;g.stroke(z[0]);return}}
    if(h.at){const [a,n]=h.at.split('.'),q=B.pins[B.ref.get(a)].find(q=>q[0]===n)?.[3];if(!powered(h.nets[0]))this.metal(g,h.nets[0],px);if(q&&(q[8]<0||q[8]===this.outer))V.mark(g,[box(q[2],q[3],q[4],q[5])],pinName(h.at),1);return}
    if((h.from||h.board)&&h.nets.length&&h.nets.every(isGnd))return;
    for(const n of h.nets)this.metal(g,n,px);
    if(h.nets.length&&!h.parts.length&&!V.still)V.mark(g,h.nets.flatMap(n=>[...(C.pads[B.nets[n]]||[]).filter(q=>q[8]<0||q[8]===this.outer).map(q=>box(q[2],q[3],q[4],q[5])),...(C.tracks[B.nets[n]]||[]).filter(t=>!this.far(t[0])).map(t=>{const b=none();for(let i=0;i<t[3].length;i+=2)grow(b,t[3][i],t[3][i+1]);return b})]),nick(h.nets[0]));
    if(P.length>3){const a=new Path2D(),e=Math.max(20,1.5*px);for(const i of P){const p=C.parts[i];a.rect(p[2]-e,p[3]-e,p[4]-p[2]+2*e,p[5]-p[3]+2*e)}g.globalAlpha=.4;g.fill(a);g.globalAlpha=1;g.lineWidth=1.6*px;g.stroke(a)}
    else for(const i of P){const own=P.length===1&&!this.zones&&this.foc?.p!==i?B.pins[i].filter(q=>this.sel.nets.includes(q[1])&&(q[3][8]<0||q[3][8]===this.outer)):[];if(own.length){const a=new Path2D();for(const q of own)pad(a,q[3]);g.fill(a)}V.mark(g,[C.parts[i].slice(2,6)],refAt(i),1,own.length||this.foc?.p===i)}}
  /* ---- choosing ---- */
  pages(){const M=new Map(),s=this.sel;for(const i of s.parts){const k=B.home.get(refAt(i));if(k!==undefined)M.set(k,(M.get(k)||0)+1)}if(!s.parts.length)for(const n of s.nets)for(const [k,c] of B.where[n])M.set(k,(M.get(k)||0)+(c>0?c+1e4+(B.names[B.nets[n]]&&B.book.pages[k][1]==='power.kicad_sch'?5e3:0):c*1e-3));return [...M].sort((a,b)=>b[1]-a[1]||a[0]-b[0])}
  /* the place of a choice on the board */
  box(s){const C=B.copper,b=none(),[a,n]=s.at?s.at.split('.'):[],put=p=>grow(b,p[2]-p[4]/2,p[3]-p[5]/2,p[2]+p[4]/2,p[3]+p[5]/2);for(const i of s.parts||[])grow(b,...C.parts[i].slice(2,6));
    for(const i of s.nets||[]){const N=B.nets[i];for(const p of C.pads[N]||[])if(!a||refAt(p[0])===a&&p[1]===n)put(p);if(a)continue;for(const t of C.tracks[N]||[])for(let i=0;i<t[3].length;i+=2)grow(b,t[3][i],t[3][i+1]);for(const q of C.areas[N]||[])for(let i=0;i<q[1].length;i+=2)grow(b,q[1][i],q[1][i+1])}
    return b[0]<1e8?b:null}
  /* open: the pictures move only if this cannot be seen. o.go: all of it in the window; o.at: exactly this view */
  show(s,o={}){this.light();this.marks=[];this.foc=null;this.sel={...s,nets:s.nets||[],parts:s.parts||[]};this.trail=o.trail||new Set();const C=B.copper,{nets,parts}=this.sel,E=nets.map(n=>B.ends[n]),P=this.pages(),pin=q=>B.pinOn.get(q);
    this.srcPin=new Set(E.flatMap(e=>e[0]));this.src=new Set([...this.srcPin].map(refOf));this.from=new Set([...this.srcPin].map(pin));this.to=new Set(E.flatMap(e=>e[1].map(pin)));
    const home=o.home&&P.filter(([k,c])=>c>0&&B.book.pages[k][1]===o.home),mine=home?.find(([k])=>B.book.pages[k][0]===o.name)||home?.[0]||P.find(([k])=>B.book.pages[k][0]===o.name),keep=P.some(([k,c])=>k===this.sheet&&c>0);
    const sup=isSup(nets),was=sup&&B.SP!==undefined&&B.book.pages[B.SP].few,SP=sup?supplyPage(nets,[],...this.room(),s.only):-1;this.book=P;this.bar(P);const page=o.page??(sup?SP:keep&&!o.home?this.sheet:(mine||P[0])?.[0]??Math.max(this.sheet,0));this.turn(page,sup&&was!==B.book.pages[SP].few?{...o,fresh:1}:o);
    const b=this.box(this.sel);for(const v of this.F){v.net=b||v.all;v.min=s.at||parts.length?1600:1100;if(v.still)v.fit(v.all);else v.paint()}
    const v=this.F[0];if(!v.still){if(o.board){for(const q of this.F)q.back(o.board)}else if(o.go)v.fit(v.net,v.min,1);else if(b&&!v.sees(b)&&!v.whole())v.fit(v.net,v.min,1)}
    this.app.sides?.()}
  /* how many parts of the choice each face has, and the face to turn to: the one in front of you, if anything is there */
  count(s=this.sel){const C=B.copper,N=[0,0];for(const i of new Set(s.parts?.length?s.parts:(s.nets||[]).flatMap(n=>(C.pads[B.nets[n]]||[]).map(p=>p[0]))))for(const f of [0,1])if(C.on[i]&1<<f)N[f]++;return N}
  facing(now,s=this.sel){const N=this.count(s);if(s.at){const [a,n]=s.at.split('.'),p=B.pins[B.ref.get(a)].find(q=>q[0]===n)?.[3];if(p&&p[8]>=0)return +(p[8]>0)}return N[now]||!N[1-now]?now:1-now}
  /* tabs: the sheets with this choice, first the one it comes from; then a list of all sheets */
  bar(P){const W=k=>B.book.pages[k][0],tag=k=>this.sel.parts.length||P.length<2?'':this.from.has(k)&&!this.to.has(k)?'откуда':this.to.has(k)&&!this.from.has(k)?'куда':'',Q=P.map(p=>p[0]).sort((a,b)=>(tag(b)==='откуда')-(tag(a)==='откуда')||(tag(b)==='куда')-(tag(a)==='куда')),opt=k=>`<option value="${k}">${W(k)}${tag(k)?`, ${tag(k)}`:''}</option>`,all=B.book.pages.map((p,k)=>p[1]==='#supply'?'':`<option value="${k}">${W(k)}</option>`).join('');
    if(isSup(this.sel.nets)){this.tabs.innerHTML=`<button type="button" data-s="${B.SP}">Схема питания</button><button type="button" data-s="-2" title="Настоящий лист схемы с этим питанием">Лист KiCad</button><select class="sm" aria-label="Другой лист"><option value="-1" hidden>…</option>${Q.length?`<optgroup label="Здесь есть это">${Q.map(opt).join('')}</optgroup>`:''}<optgroup label="Все листы">${all}</optgroup></select>`;return}
    if(Q.length&&Q.length<4){this.tabs.innerHTML=Q.map(k=>`<button type="button" data-s="${k}">${W(k)}${tag(k)?`<small>${tag(k)}</small>`:''}</button>`).join('')+`<select class="sm" aria-label="Другой лист"><option value="-1" hidden>…</option>${all}</select>`;if(this.tabs.scrollWidth<=this.tabs.clientWidth+1)return}
    this.tabs.innerHTML=`<select aria-label="Лист схемы">${Q.length?`<optgroup label="Здесь есть это">${Q.map(opt).join('')}</optgroup>`:''}<optgroup label="Все листы">${all}</optgroup></select>`}
  press(){const k=this.sheet;let hit=0;for(const b of this.tabs.querySelectorAll('button')){const on=+b.dataset.s===k||b.dataset.s==='-2'&&!this.sup;hit|=on&&b.dataset.s!=='-2';b.setAttribute('aria-pressed',on)}const L=this.tabs.querySelector('select');if(L)L.value=L.classList.contains('sm')&&hit?-1:k}
  turn(k,o={}){this.light();const same=this.sheet===k&&!o.fresh,v=this.S;if(!same)this.fade();this.sheet=k;const f=this.file;this.mark();v.all=[0,0,f.w,f.h];v.net=this.mk.box[0]<1e8&&!this.sup?this.focus():v.all;v.min=46;v.phase=9;this.press();
    this.aims();
    if(o.at){v.back(o.at);v.shown=1;return}
    const b=v.net,best=Math.min((v.w-52)/Math.max(46,b[2]-b[0]),(v.h-52)/Math.max(28,b[3]-b[1]));if(same&&!o.go&&v.sees(b)&&v.k>=Math.min(3,best*.8)){if(!v.whole())v.hold();v.paint()}else v.fit(b,v.min,same)}
  /* the old sheet melts into the new one */
  fade(){const v=this.S,c=v.cv;if(calm.matches||!v.w||this.sheet<0)return;const o=document.createElement('canvas');o.width=c.width;o.height=c.height;o.className='ghost';o.getContext('2d').drawImage(c,0,0);c.parentNode.append(o);requestAnimationFrame(()=>requestAnimationFrame(()=>o.style.opacity=0));setTimeout(()=>o.remove(),300)}
  /* marked: lit until unmarked, nothing moves */
  tag(L){this.marks=L.map(s=>({zone:-1,...s,nets:s.nets||[],parts:s.parts||[],quiet:L.length>1}));for(const v of this.views)v.glow()}
  /* where a choice is on the open sheet */
  spot(s){if(this.sheet<0)return null;const f=this.file,p=this.page,b=none();if(s.parts?.length){const R=new Set(s.parts.map(refAt));f.syms.forEach((q,j)=>{if(this.holds(j,R)&&(!this.foc||q[8].some(x=>this.on(x[1]))))grow(b,...q.slice(0,4))})}else{const on=c=>s.nets.includes(p[3][c]);for(const w of f.wires)if(on(w[0]))for(let i=3;i<w.length;i+=2)grow(b,w[i],w[i+1]);for(const q of f.syms)for(const x of q[8])if(on(x[1]))grow(b,...x.slice(2,6))}return b[0]<1e8?b:null}
  /* go there: the sheet and the board bring it to the middle */
  reach(s){const F=this.foc;if(F&&!F.whole){const L=this.spot({parts:[F.p]}),b=none(),r=refAt(F.p);if(L&&!(this.sup&&this.S.whole()))this.S.centre(L);if(F.few)grow(b,...B.copper.parts[F.p].slice(2,6));else for(const q of B.pins[F.p])if(F.pins.has(`${r}.${q[0]}`))grow(b,q[3][2]-q[3][4]/2,q[3][3]-q[3][5]/2,q[3][2]+q[3][4]/2,q[3][3]+q[3][5]/2);const v=this.F[0];if(!v.still)v.fit(b,F.few?500:900,1);return}
    let b=this.spot(s);if(!b){const k=s.parts?.length?B.home.get(refAt(s.parts[0])):B.where[s.nets[0]]?.filter(q=>q[1]>0).sort((x,y)=>y[1]-x[1])[0]?.[0];if(k!==undefined){this.turn(k);b=this.spot(s)}}if(b)this.S.centre(b);const c=this.box(s);if(c)this.F[0].centre(c)}
  /* the drawn unit of the chosen part that has the open wires, in the middle */
  unit(){const b=this.spot({parts:[this.foc.p]});if(b){if(this.foc.whole)b[1]-=Math.max(8,(b[3]-b[1])*.2);this.S.fit(b,60,1)}}
  /* ---- schematic ---- */
  mark(){const f=this.file,p=this.page,s=this.sel,F=this.foc,one=F&&refAt(F.p),via=this.sup?F&&!F.whole?this.route.syms:f.main:null,kin=F?.whole?new Set(B.pins[F.p].filter(q=>F.kind?kindOf(q)===F.kind:F.own.includes(q[1])).map(q=>q[0])):null,own=new Set(s.parts.map(refAt)),m={syms:new Set(),box:none(),isle:new Map(),pin:new Map(),say:new Map(),ref:new Set(),big:[]},[atR,atN]=s.at?s.at.split('.'):[],add=(i,...b)=>{grow(m.box,...b);let q=m.isle.get(i);if(!q)m.isle.set(i,q=none());grow(q,...b)};let spot;
    f.syms.forEach((q0,j)=>{const R=f.refs[j]&&shiftRef(f.refs[j],p[2]);if(own.size){if(own.has(R)){m.syms.add(j);grow(m.box,...q0)}}else{if(kin){if(R===one&&q0[8].some(q=>kin.has(q[0])))m.syms.add(j);return}if(via?.has(j))m.syms.add(j);if(F?.pow&&!via?.has(j)&&!this.holds(j,new Set([one])))return;const big=q0[2]-q0[0]>30||q0[3]-q0[1]>30;for(const q of q0[8])if(this.on(q[1])){m.syms.add(j);if(R){const id=`${R}.${q[0]}`,t=q0[7].find(i=>{const t=f.texts[i][6];return t.startsWith(f.refs[j])&&t.length<=f.refs[j].length+1});m.pin.set(id,q[6]);if(t!==undefined){m.say.set(id,shiftRef(f.texts[t][6],p[2]));if(this.srcPin.has(id))big?m.big.push([j,t,q]):m.ref.add(t)}}if(R===atR&&q[0]===atN)spot=q;big?add(q[6],q[2]-3,q[3]-3,q[4]+3,q[5]+3):add(q[6],...q0.slice(0,4))}}});
    if(!own.size){for(const w of f.wires)if(this.on(w[0]))for(let i=3;i<w.length;i+=2)add(w[2],w[i],w[i+1]);if(m.box[0]>1e8)for(const w of f.buses)if(this.onBus(w[0]))for(let i=3;i<w.length;i+=2)add(w[2],w[i],w[i+1]);for(const [c,t,i] of f.tags)if(this.on(c)&&m.isle.has(i))add(i,f.texts[t][1]-6,f.texts[t][2]-2,f.texts[t][1]+6,f.texts[t][2]+1)}
    if(spot){const [,,x,y,u,w]=spot;m.box=grow(none(),Math.min(x,u)-14,Math.min(y,w)-10,Math.max(x,u)+14,Math.max(y,w)+10);m.isle.clear()}
    this.mk=m;m.away=own.size?[]:this.away();return m}
  /* a wire drawn in several places of a sheet: show the place of its source large enough to read, with the neighbours that still fit */
  focus(){const m=this.mk,v=this.S,W=(v.w||480)-60,H=(v.h||560)-60,k=b=>Math.min(W/Math.max(1,b[2]-b[0]),H/Math.max(1,b[3]-b[1])),E=this.sel.nets.map(n=>B.ends[n]);if(this.sel.parts.length||m.isle.size<2||k(m.box)>=4.3)return m.box;
    const S=uniq(E.flatMap(e=>e[0]).map(q=>m.pin.get(q)).filter(i=>i!==undefined)),T=uniq(E.flatMap(e=>e[1]).map(q=>m.pin.get(q)).filter(i=>i!==undefined)),i=S[0]??T[0];if(i===undefined)return m.box;let b=[...m.isle.get(i)];const mid=q=>Math.hypot(q[0]+q[2]-b[0]-b[2],q[1]+q[3]-b[1]-b[3]);
    for(const [L,lim] of [[S,2.7],[T,4.3],[[...m.isle.keys()],4.6]])for(const j of [...L].sort((x,y)=>mid(m.isle.get(x))-mid(m.isle.get(y)))){const c=grow([...b],...m.isle.get(j));if(k(c)>=lim)b=c}return b}
  /* at a written name: where the wire comes from or goes to, if that is not joined here by a drawn line */
  away(){const f=this.file,p=this.page,o=[],bus=new Set(f.tags.filter(t=>this.onBus(t[0])).map(t=>t[2]));for(const [c,t,i,port] of f.tags){const wide=this.onBus(c);if(!wide&&(!this.on(c)||bus.has(i))||port==='t')continue;const N=wide?p[4][c].filter(n=>this.sel.nets.includes(n)):[p[3][c]],S=uniq(N.flatMap(n=>B.ends[n][0])),T=uniq(N.flatMap(n=>B.ends[n][1]));if(!S.length)continue;const q=f.texts[t],b=textBox(q),here=S.some(a=>this.mk.pin.get(a)===i),R=uniq((here?T:S).filter(a=>this.mk.pin.get(a)!==i).map(a=>this.mk.say.get(a)||refOf(a)));if(R.length)o.push([`${here?'в':'из'} ${R[0]}${R.length>1?` и ещё ${R.length-1}`:''}`,...b,here?2:1,q[3]===2])}return o}
  drawSheet(g,k,v,d){const f=this.file,p=this.page,s=this.sel,mk=this.mk,px=1/k,part=s.parts.length>0,any=s.nets.length||part,dim=any?ink.mid:ink.ink,T=f.texts;
    if(!f.base){f.base=new Map();f.shapes.forEach(s=>{const q=s[0]===7?`n${s[1]}`:`${s[2]}|${s[1]}`;let b=f.base.get(q);if(!b)f.base.set(q,b=new Path2D());shape(b,s)});f.wp=new Path2D();f.wires.forEach(w=>poly(f.wp,w,3));f.bp=new Path2D();f.buses.forEach(w=>poly(f.bp,w,3))}
    g.fillStyle=ink.bg;g.fillRect(0,0,f.w,f.h);
    for(const [q,b] of f.base){if(q[0]==='n'){g.strokeStyle=ink.line;g.lineWidth=Math.max(+q.slice(1),px);g.stroke(b);continue}const [full,w]=q.split('|');if(full==='1'){g.fillStyle=ink.pan;g.fill(b)}else if(full==='2'){g.fillStyle=dim;g.fill(b)}g.strokeStyle=dim;g.lineWidth=Math.max(+w,px*.8);g.stroke(b)}
    g.strokeStyle=dim;g.lineWidth=Math.max(.15,px);g.stroke(f.wp);g.lineWidth=Math.max(.4,px*1.6);g.strokeStyle=any?ink.line:ink.lv;g.stroke(f.bp);
    const F=this.foc,soft=F?.pow&&!F.whole;if(this.trail.size||F||this.sup){const a=new Path2D();f.wires.forEach(w=>{if(this.pale(p[3][w[0]]))poly(a,w,3)});for(const s of f.syms)for(const q of s[8])if(this.pale(p[3][q[1]]))poly(a,q.slice(2,6));g.strokeStyle=ink.mut;g.lineWidth=Math.max(.3,px*1.9);g.stroke(a)}
    g.fillStyle=dim;for(const d of f.dots)if(!this.on(d[0])){g.beginPath();g.arc(d[1],d[2],.45,0,7);g.fill()}
    for(const j of mk.syms){const q0=f.syms[j];g.strokeStyle=part||q0[4]?ink.red:ink.ink;for(let i=q0[5];i<q0[6];i++){const q=f.shapes[i],b=new Path2D();shape(b,q);if(q[2]){g.fillStyle=q[2]===1?ink.bg:g.strokeStyle;g.fill(b)}g.lineWidth=Math.max(q[1]*1.3,px*1.3);g.stroke(b)}}
    if(!part){g.strokeStyle=g.fillStyle=soft?ink.pale:ink.red;const b=new Path2D();f.buses.forEach(w=>{if(this.onBus(w[0]))poly(b,w,3)});g.globalAlpha=.45;g.lineWidth=Math.max(.7,px*2);g.stroke(b);g.globalAlpha=1;const a=new Path2D();f.wires.forEach(w=>{if(this.on(w[0]))poly(a,w,3)});for(const s of f.syms)for(const q of s[8])if(this.on(q[1]))poly(a,q.slice(2,6));g.lineWidth=Math.max(.4,px*2.4);g.stroke(a);for(const d of f.dots)if(this.on(d[0])){g.beginPath();g.arc(d[1],d[2],Math.max(.65,px*2.6),0,7);g.fill()}
      /* the pins of the chosen part; on the drawing of a supply also the way to it from the slot */
      if(F){const a=new Path2D(),R=new Set([refAt(F.p)]),c=new Path2D();if(soft&&this.sup){const w=this.route;for(const q of w.segs)poly(a,q);for(const j of w.syms)for(const q of f.syms[j][8])poly(a,q.slice(2,6))}f.syms.forEach((s,j)=>{if(this.holds(j,R))for(const q of s[8]){if(F.pins.has(`${refAt(F.p)}.${q[0]}`)||f.many?.has(j))poly(a,q.slice(2,6));else if(F.kind){const z=B.pins[F.p].find(z=>z[0]===q[0]);if(z&&kindOf(z)===F.kind)poly(c,q.slice(2,6))}}});g.strokeStyle=ink.ink;g.lineWidth=Math.max(.5,px*2.6);g.stroke(c);g.strokeStyle=ink.red;g.stroke(a)}}
    for(const b of f.boxes){g.strokeStyle=dim;g.lineWidth=Math.max(.25,px);g.strokeRect(...b.slice(0,4))}
    const far=k<4.6&&!this.sup,red=new Set(mk.ref),named=new Set();if(!far)for(const [j,t,q] of mk.big){const b=textBox(T[t]);if(!T[t][4]&&b[0]>v[0]&&b[2]<v[2]&&b[1]>v[1]&&b[3]<v[3]&&Math.hypot(b[0]+b[2]-q[2]-q[4],b[1]+b[3]-q[3]-q[5])*k<340){named.add(j);red.add(t)}}
    const hot=new Set(!part?f.tags.filter(t=>this.on(t[0])||this.onBus(t[0])).map(t=>t[1]):[]),own=new Set([...mk.syms].flatMap(j=>f.syms[j][7]));
    const titled=this.sup&&k<4.4?this.tops(k):[],off=new Set(titled.flatMap(q=>q[1]));
    g.save();g.setTransform(d,0,0,d,0,0);
    T.forEach((t,i)=>{if(off.has(i))return;const s=t[5]*k,x=(t[1]-v[0])*k,y=(t[2]-v[1])*k;if(s<6.2||any&&far&&own.has(i)&&!hot.has(i)||x<-400||x>(v[2]-v[0])*k+400||y<-200||y>(v[3]-v[1])*k+200)return;const h=hot.has(i),src=red.has(i)&&!t[4];if(src){g.font=`600 ${s}px Inter,Arial,sans-serif`;const w=g.measureText(f.reft.has(i)?shiftRef(t[6],p[2]):t[6]).width,x0=x-[0,w/2,w][t[3]];g.fillStyle=ink.red;g.fillRect(x0-4,y-s*.92,w+8,s*1.25)}g.fillStyle=src?ink.bg:h?ink.red:own.has(i)||t[0]===9?ink.ink:t[0]===8?ink.mut:any?ink.fade:t[0]===7||t[0]===2?ink.mut:ink.ink;g.font=`${h||own.has(i)&&t[0]===1||t[0]===9?600:400} ${s}px Inter,Arial,sans-serif`;g.textAlign=['left','center','right'][t[3]];const str=f.reft.has(i)?shiftRef(t[6],p[2]):t[6];if(t[4]){g.save();g.translate(x,y);g.rotate(t[4]*Math.PI/180);g.fillText(str,0,0);g.restore()}else g.fillText(str,x,y)});
    g.restore();
    this.S.skip=[];if(this.sup){if(k<4.4)names(g,k,v,d,titled.map(q=>q[0]),[...f.syms.filter((s,j)=>f.refs[j]).map(s=>s.slice(0,4)),...f.wires.filter(w=>!isGnd(p[3][w[0]])).map(w=>{const e=2.5/k;return [Math.min(w[3],w[5])-e,Math.min(w[4],w[6])-e,Math.max(w[3],w[5])+e,Math.max(w[4],w[6])+e]}),...T.filter((t,i)=>!off.has(i)&&t[5]*k>=6.2).map(textBox)]);return}if(!any)return;const seen=new Set(),large=s=>s[2]-s[0]>30||s[3]-s[1]>30,id=j=>shiftRef(f.refs[j],p[2]);this.S.skip=names(g,k,v,d,[...[...mk.syms].filter(j=>f.refs[j]).map(j=>{const s=f.syms[j],P=s[8].filter(q=>this.on(q[1])),q=large(s)?P.find(q=>this.srcPin.has(`${id(j)}.${q[0]}`))||P[0]:0,own=s[7].map(i=>f.texts[i][6]).find(t=>t.startsWith(f.refs[j])&&t.length<=f.refs[j].length+1)||f.refs[j],R=shiftRef(own,p[2]),h=!named.has(j)&&s[8].some(q=>this.srcPin.has(`${id(j)}.${q[0]}`))?1:0;return q?[R,Math.min(q[2],q[4]),Math.min(q[3],q[5]),Math.max(q[2],q[4]),Math.max(q[3],q[5]),h]:[R,s[0],s[1],s[2],s[3],far?h:0]}).filter(q=>(far||q[5])&&!seen.has(q[0])&&seen.add(q[0])),...(k>1.7?mk.away:[])].slice(0,70),[...[...hot,...(far?[]:own)].map(i=>textBox(T[i])),...[...mk.syms].map(j=>f.syms[j]).filter(s=>!large(s)).map(s=>s.slice(0,4))])}
  /* the whole drawing of a supply in a small window: the names of the chips, beads and coils stay readable */
  tops(k){const f=this.file,seen=new Set(),L=[];f.syms.forEach((s,j)=>{const r=f.refs[j];if(!r||seen.has(r)||small(r)&&!f.main.has(j)&&!/^(FB|L)/.test(r)||/^D/.test(r))return;seen.add(r);const T=s[7].filter(i=>f.texts[i][5]>2&&!f.texts[i][4]),t=f.texts[T.find(i=>f.texts[i][6].startsWith(r))],pins=s[7].filter(i=>!T.includes(i)),big=pins.length&&(s[2]-s[0]-5)*k>widthOf(r)*12.5+10&&(s[3]-s[1])*k>30&&(s[2]-s[0]>30||pins.every(i=>f.texts[i][5]*k<6.2)),x=(s[0]+s[2])/2-(widthOf(r)*12.5/2+5)/k,y=(s[1]+s[3])/2;if(t&&t[5]*k<8)L.push([[r,...(big?[x,y,x,y]:s.slice(0,4)),0,0,big?0:/^(FB|L)/.test(r)?-1:1],T,(f.main.has(j)?0:10)+rank(r)])});return L.sort((a,b)=>a[2]-b[2]).slice(0,80)}
  symAt(x,y){const f=this.file;let best=-1,a=1e9;f.syms.forEach((s,j)=>{if(f.refs[j]&&x>=s[0]&&x<=s[2]&&y>=s[1]&&y<=s[3]&&(s[2]-s[0])*(s[3]-s[1])<a){a=(s[2]-s[0])*(s[3]-s[1]);best=j}});this.at=best;return best<0?-1:B.ref.get(shiftRef(f.refs[best],this.page[2]))??-1}
  /* inside a part its body wins over its pins and the wires beside it */
  pickSheet(x,y,r){const f=this.file,p=this.page,at=this.symAt(x,y),lot=f.many?.get(this.at);if(lot)return {nets:[],parts:lot.map(r=>B.ref.get(r)),own:-1};let m=r,c=-1,own=-1,pin='',foot;
    if(at>=0){const s=f.syms.find((s,j)=>f.refs[j]&&x>=s[0]&&x<=s[2]&&y>=s[1]&&y<=s[3]&&B.ref.get(shiftRef(f.refs[j],p[2]))===at),cx=(s[0]+s[2])/2,cy=(s[1]+s[3])/2;if(s[8].every(q=>{const a=Math.hypot(q[2]-cx,q[3]-cy)>Math.hypot(q[4]-cx,q[5]-cy)?0:2;return Math.hypot(x-q[2+a],y-q[3+a])>Math.hypot(q[4]-q[2],q[5]-q[3])*.5}))return {nets:[],parts:[at],own:at}}
    for(const w of f.wires){const d=near(x,y,w,3);if(d<m){m=d;c=w[0]}}f.syms.forEach((s,j)=>{for(const q of s[8]){const d=near(x,y,q,2);if(d<m&&p[3][q[1]]>=0){m=d;c=q[1];own=f.refs[j]?B.ref.get(shiftRef(f.refs[j],p[2]))??-1:-1;pin=f.refs[j]?`${shiftRef(f.refs[j],p[2])}, вывод ${q[0]}`:'';foot=f.refs[j]?`${shiftRef(f.refs[j],p[2])}.${q[0]}`:undefined}}});
    if(c>=0&&p[3][c]>=0)return {nets:[p[3][c]],parts:[],own:own>=0?own:at,pin,foot};
    for(const [c2,t] of f.tags){const q=f.texts[t],b=textBox(q);if(!q[4]&&p[3][c2]>=0&&x>b[0]&&x<b[2]&&y<b[3]+.5&&y>b[1])return {nets:[p[3][c2]],parts:[],own:-1}}
    return at>=0?{nets:[],parts:[at],own:at}:null}
  /* ---- board: one face, its own copper and the copper inside, never the copper of the other face ---- */
  far(l){return l!==this.outer&&(l===0||l===B.copper.layers.length-1)}
  drawBoard(g,k,v,d,V){const C=B.copper,s=this.sel,f=this.side,O=this.outer,px=1/k,mm=k*100,P=s.parts,any=s.nets.length||P.length,b=n=>B.nets[n];
    if(!C.base){const two=()=>[new Path2D(),new Path2D()];C.base=new Path2D();C.edge.forEach(e=>poly(C.base,e,0,1));C.pd=two();for(const q of Object.values(C.pads))for(const p of q)for(const i of [0,1])if(p[8]<0||(p[8]>0?1:0)===i)pad(C.pd[i],p);C.bd=[two(),two()];C.parts.forEach((p,n)=>{for(const i of [0,1])if(C.on[n]&1<<i)C.bd[i][size(n)>90000?0:1].rect(p[2],p[3],p[4]-p[2],p[5]-p[3])});
      const L=C.layers.length-1;C.ct=[new Map(),new Map()];for(const q of Object.values(C.tracks))for(const t of q)if(t[0]===0||t[0]===L){const M=C.ct[t[0]?1:0];let a=M.get(t[1]);if(!a)M.set(t[1],a=new Path2D());poly(a,t[3])}
      C.vd=two();for(const Q of Object.values(C.vias))for(const q of Q)for(const i of [0,1])if(i?q[4]===L:q[3]===0){C.vd[i].moveTo(q[0]+q[2]/2,q[1]);C.vd[i].arc(q[0],q[1],q[2]/2,0,7)}}
    g.fillStyle=ink.bg;g.fill(C.base);g.strokeStyle=ink.mut;g.lineWidth=px*1.2;g.stroke(C.base);
    if(this.zones)this.drawZones(g,k);else{g.fillStyle=ink.pan;for(const q of C.bd[f])g.fill(q)}
    if(mm>7){g.strokeStyle=ink.line;for(const [w,a] of C.ct[f]){g.lineWidth=Math.max(w,px*.6);g.stroke(a)}g.fillStyle=ink.line;g.fill(C.vd[f])}
    g.globalAlpha=this.zones?.55:1;g.fillStyle=ink.steel;g.fill(C.pd[f]);g.strokeStyle=ink.mid;g.lineWidth=px*(mm>4?1:.6);g.stroke(C.bd[f][0]);if(mm>5)g.stroke(C.bd[f][1]);g.globalAlpha=1;
    const ref=new Set();if(this.trail.size){g.strokeStyle=g.fillStyle=ink.mut;for(const n of this.trail){const p=new Path2D(),N=b(n);for(const t of C.tracks[N]||[]){if(this.far(t[0]))continue;const q=new Path2D();poly(q,t[3]);g.lineWidth=Math.max(Math.min(t[1],30),px*1.5);g.globalAlpha=t[0]===O?.6:.25;g.stroke(q)}g.globalAlpha=.45;for(const q of (C.pads[N]||[]).filter(q=>q[8]<0||q[8]===O).slice(0,60))pad(p,q);g.fill(p)}g.globalAlpha=1}
    const F=this.foc;if(F){for(const n of [...s.nets,...F.nets]){const hot=!F.pow&&!F.whole&&F.nets.includes(n);if(n!==undefined&&!hot){g.fillStyle=g.strokeStyle=ink.pale;this.metal(g,n,px)}}if(!F.pow&&!F.whole)for(const n of F.nets){g.fillStyle=g.strokeStyle=ink.red;this.metal(g,n,px,ref)}if(this.faced(F.p))ref.add(F.p)}
    else if(!P.length)for(const n of s.nets){g.fillStyle=g.strokeStyle=ink.red;this.metal(g,n,px,ref)}
    else for(const i of P)if(this.faced(i))ref.add(i);
    const few=ref.size<=(V.still?6:60),part=P.length>0;
    if(part&&!(this.zones&&s.block>=0)){const a=new Path2D();for(const i of ref){const p=C.parts[i],e=Math.max(0,((V.still?9:0)/k-Math.min(p[4]-p[2],p[5]-p[3]))/2);a.rect(p[2]-e,p[3]-e,p[4]-p[2]+2*e,p[5]-p[3]+2*e)}g.strokeStyle=g.fillStyle=ink.red;g.globalAlpha=.2;g.fill(a);g.globalAlpha=1;g.lineWidth=px*(ref.size>8?1.4:2.2);g.stroke(a)}
    else if(!part)for(const i of ref){const p=C.parts[i],x=p[2],y=p[3],w=p[4]-x,h=p[5]-y;if(few&&mm>4||w*h*k*k>500){g.strokeStyle=ink.ink;g.lineWidth=px*1.4;g.strokeRect(x,y,w,h)}}
    const told=this.titles(g,k,v,d,ref,few,F?null:s.only);if(F)told.delete(F.p);
    if(s.at&&!F){const [a,n]=s.at.split('.'),q=s.nets.flatMap(i=>C.pads[b(i)]).find(p=>refAt(p[0])===a&&p[1]===n),e=3*px;if(q[8]<0||q[8]===O){g.strokeStyle=ink.ink;g.lineWidth=2.4*px;g.strokeRect(q[2]-q[4]/2-e,q[3]-q[5]/2-e,q[4]+2*e,q[5]+2*e);names(g,k,v,d,[[`контакт ${n}`,q[2]-q[4]/2-e,q[3]-q[5]/2-e,q[2]+q[4]/2+e,q[3]+q[5]/2+e]])}V.tags=[];return}
    if(any&&!(this.zones&&s.block>=0)&&(few||!V.still))V.skip=names(g,k,v,d,[...ref].filter(i=>!told.has(i)&&(!s.only||this.src.has(refAt(i)))&&(!V.still||part||this.src.has(refAt(i)))).sort((a,c)=>this.src.has(refAt(c))-this.src.has(refAt(a))||size(c)-size(a)).slice(0,few?60:12).map(i=>{const p=C.parts[i],h=!part&&this.src.has(p[0])?1:0;if(h&&size(i)>90000){const q=s.nets.flatMap(n=>C.pads[b(n)]).find(q=>q[0]===i&&(q[8]<0||q[8]===O))||p.slice(0,2).concat(p[2],p[3],0,0);return [p[0],q[2]-q[4]/2,q[3]-q[5]/2,q[2]+q[4]/2,q[3]+q[5]/2,h]}return [p[0],p[2],p[3],p[4],p[5],h]}),few?[...ref].filter(i=>size(i)<90000).map(i=>C.parts[i].slice(2,6)):[]);if(F)this.pins(g,k,v,d,V,F);
    V.tags=[];if(this.zones)this.callouts(g,k,v,d,V)}
  /* the pins of the chosen part: bright dots from afar, their numbers as soon as they fit, the signals beside them where there is room */
  pins(g,k,v,d,V,F){const r=refAt(F.p),px=1/k,Q=B.pins[F.p].filter(q=>q[3][8]<0||q[3][8]===this.outer),hot=Q.filter(q=>F.pins.has(`${r}.${q[0]}`)),rest=F.whole?Q.filter(q=>!hot.includes(q)&&(!F.kind||kindOf(q)===F.kind)):F.few?Q.filter(q=>!hot.includes(q)):[];if(!Q.length)return;
    const put=(L,ink1,min)=>{const a=new Path2D();for(const q of L){const p=q[3];if(Math.max(p[4],p[5])*k<min){a.moveTo(p[2]+min/2*px,p[3]);a.arc(p[2],p[3],min/2*px,0,7)}else pad(a,p)}g.fillStyle=ink1;g.strokeStyle=ink.bg;g.lineWidth=1.2*px;g.stroke(a);g.fill(a)};
    if(F.whole&&F.kind)put(Q.filter(q=>!hot.includes(q)&&!rest.includes(q)),ink.mid,2);put(rest,ink.ink,F.whole?3:4);put(hot,ink.red,V.still?4.5:7);if(V.still)return;
    const S=[...hot,...rest],set=new Set(hot),said=new Set();g.save();g.setTransform(d,0,0,d,0,0);g.textAlign='center';g.textBaseline='middle';g.fillStyle=ink.bg;
    for(const q of S){const [,,x,y,w,h]=q[3],X=(x-v[0])*k,Y=(y-v[1])*k,up=h>w*1.15,a=Math.max(w,h)*k,b=Math.min(w,h)*k,s=Math.min(14,b*.78,a*.86/widthOf(q[0]));if(s<7||X<0||Y<0||X>V.w||Y>V.h)continue;said.add(q);g.save();g.translate(X,Y);if(up)g.rotate(-Math.PI/2);g.font=`600 ${s}px Inter,Arial,sans-serif`;g.fillText(q[0],0,.5);g.restore()}g.restore();
    let gap=1e9;for(let i=1;i<S.length;i++)gap=Math.min(gap,Math.hypot(S[i][3][2]-S[i-1][3][2],S[i][3][3]-S[i-1][3][3])*k);
    const sig=q=>isGnd(q[1])?'земля':B.rail.has(q[1])?B.rails[B.rail.get(q[1])][2]:short(q[1]).replace(/^узел у .*, /,''),T=S.map(q=>{const w=F.few?sig(q):F.whole?set.has(q)||F.kind&&F.kind!=='земля'&&F.kind!=='питание'?sig(q):'':F.pow?'':sig(q);return [F.whole&&!w?'':[said.has(q)?'':q[0],w].filter(Boolean).join(' '),q]}).filter(([t])=>t);
    for(const q of said){const p=q[3];V.skip.push([(p[2]-p[4]/2-v[0])*k,(p[3]-p[5]/2-v[1])*k,(p[2]+p[4]/2-v[0])*k,(p[3]+p[5]/2-v[1])*k])}
    if(gap>15||F.few)V.skip.push(...names(g,k,v,d,T.map(([t,q])=>[t,q[3][2]-q[3][4]/2,q[3][3]-q[3][5]/2,q[3][2]+q[3][4]/2,q[3][3]+q[3][5]/2,0]),Q.map(q=>[q[3][2]-q[3][4]/2,q[3][3]-q[3][5]/2,q[3][2]+q[3][4]/2,q[3][3]+q[3][5]/2]),1))}
  /* the map of functions: the parts of every block with the ground around them, in the colour of their function */
  zoned(){const C=B.copper;return C.zn||=[0,1].map(f=>B.map.blocks.map((b,i)=>{const p=new Path2D(),s=new Path2D();let n=0;for(const q of b[5])if(B.blockOf[q]===i&&C.on[q]&1<<f){const [,,x,y,u,w]=C.parts[q];p.roundRect(x-55,y-55,u-x+110,w-y+110,50);s.rect(x,y,u-x,w-y);n++}return n?[p,s]:null}))}
  drawZones(g,k){const Z=this.zoned()[this.side],open=this.sel.block??-1;Z.forEach((z,i)=>{if(!z)return;const own=open<0||open===i;g.fillStyle=ink['z'+B.zone[i]];g.globalAlpha=own?.3:.1;g.fill(z[0]);g.globalAlpha=own?.95:.22;g.fill(z[1])});g.globalAlpha=1;if(open>=0&&Z[open]){g.strokeStyle=ink.red;g.lineWidth=1.6/k;g.stroke(Z[open][0])}}
  /* the names of the blocks beside the face, each with a line to its place. A block of all channels has a place in every one: the nearest is taken */
  spots(){const C=B.copper;return C.sp||=[0,1].map(f=>B.map.blocks.map((b,i)=>{const P=b[5].filter(q=>B.blockOf[q]===i&&C.on[q]&1<<f).map(q=>C.parts[q]),L=[];for(const p of P.sort((a,b)=>(b[4]-b[2])*(b[5]-b[3])-(a[4]-a[2])*(a[5]-a[3]))){const x=(p[2]+p[4])/2,y=(p[3]+p[5])/2,g=L.find(q=>Math.hypot(q[0]-x,q[1]-y)<900);if(g)g[2]++;else L.push([x,y,1,...p.slice(2,6)])}return L.filter(q=>q[2]*3>=L[0][2]||q[2]>5)}))}
  callouts(g,k,v,d,V){const C=B.copper,f=this.side,open=this.sel.block??-1,W=V.w,H=V.h,X0=-V.x*k,X1=(C.w-V.x)*k,Y0=-V.y*k,Y1=(C.h-V.y)*k,room=[X0,W-X1],fs=12.5,hov=this.hov?.zone??-1;V.tags=[];if(Math.min(...room)<96)return;
    const S=this.spots()[f].map((L,i)=>[i,L]).filter(q=>q[1].length).map(([i,L])=>{const at=L.map(q=>[(q[0]-v[0])*k,(q[1]-v[1])*k,q]);const n=at.length;return {i,at,y:n<4?at[0][1]:at.reduce((s,q)=>s+q[1],0)/n,x:at[0][0],n}});
    /* a single place goes to its own side, the rows of the channels fill up the shorter side */
    const side=[[],[]],mid=(X0+X1)/2;for(const s of S.filter(s=>s.n<4))side[s.x<mid?0:1].push(s);for(const s of S.filter(s=>s.n>=4).sort((a,b)=>a.y-b.y))side[side[0].length<=side[1].length?0:1].push(s);
    g.save();g.setTransform(d,0,0,d,0,0);g.font=`600 ${fs}px Inter,Arial,sans-serif`;g.textBaseline='middle';
    if(Math.max(...S.map(s=>g.measureText(B.map.blocks[s.i][1]).width))+38>Math.min(...room)){g.restore();return}
    side.forEach((L,r)=>{const h=Math.min(18,(H-8)/Math.max(1,L.length)),G=[];L.sort((a,b)=>a.y-b.y);
      /* as near to their places as they can stand without touching */
      L.forEach((s,i)=>{G.push([s.y-i*h,1]);while(G.length>1&&G.at(-2)[0]>G.at(-1)[0]){const [b,m]=G.pop(),[a,n]=G.pop();G.push([(a*n+b*m)/(n+m),n+m])}});const lo=4+h/2,hi=H-4+h/2-L.length*h,Y=G.flatMap(([z,n])=>Array(n).fill(Math.max(lo,Math.min(hi,z)))).map((z,i)=>z+i*h);
      L.forEach((s,i)=>{const t=B.map.blocks[s.i][1],w=g.measureText(t).width,a=s.n<4?s.at[0]:[...s.at].sort((p,q)=>r?q[0]-p[0]:p[0]-q[0])[0],e=r?X1+16:X0-16,x=r?Math.min(e+6,W-w-20):Math.max(e-6-w-14,6),q=a[2],edge=r?Math.min((q[5]-v[0])*k,a[0]+9):Math.max((q[3]-v[0])*k,a[0]-9);
        g.globalAlpha=open<0||open===s.i?1:.35;g.strokeStyle=ink['z'+B.zone[s.i]];g.lineWidth=1.3;g.beginPath();g.moveTo(r?x-3:x+w+17,Y[i]);g.lineTo(e,Y[i]);g.lineTo(edge,a[1]);g.stroke();g.fillStyle=g.strokeStyle;g.beginPath();g.arc(edge,a[1],2.6,0,7);g.fill();
        g.fillRect(r?x:x+w+4,Y[i]-5,10,10);g.globalAlpha=1;g.fillStyle=open===s.i?ink.red:open<0?ink.ink:ink.mut;g.fillText(t,r?x+14:x,Y[i]+.5);V.tags.push([x-4,Y[i]-h/2,x+w+20,Y[i]+h/2,s.i])})});g.restore()}
  /* the number of every part of this face on the part itself, as soon as it fits */
  titles(g,k,v,d,ref,few,only){const C=B.copper,told=new Set();if(k*100<5&&this.zones)return told;g.save();g.setTransform(d,0,0,d,0,0);g.textAlign='center';g.textBaseline='middle';g.lineJoin='round';g.strokeStyle=ink.bg;
    C.parts.forEach((p,i)=>{if(!this.faced(i)||p[4]<v[0]||p[2]>v[2]||p[5]<v[1]||p[3]>v[3]||few&&ref.has(i)&&this.src.has(p[0])||this.foc?.p===i||only?.includes(p[0]))return;const own=ref.has(i);const w=(p[4]-p[2])*k,h=(p[5]-p[3])*k,up=h>w*1.15,a=Math.max(w,h),b=Math.min(w,h),s=Math.min(13,b*.72,a*.94/widthOf(p[0]));if(s<7)return;if(own)told.add(i);
      g.save();g.translate(((p[2]+p[4])/2-v[0])*k,((p[3]+p[5])/2-v[1])*k);if(up)g.rotate(-Math.PI/2);g.font=`600 ${s}px Inter,Arial,sans-serif`;g.lineWidth=3;g.globalAlpha=.8;g.strokeText(p[0],0,0);g.globalAlpha=1;g.fillStyle=own?ink.ink:ink.mut;g.fillText(p[0],0,0);g.restore()});g.restore();return told}
  /* the copper of one net in the colour that is set: this face solid, inner layers paler. `ref` gets its parts on this face */
  metal(g,n,px,ref){const C=B.copper,N=B.nets[n],L=C.layers.length-1,O=this.outer,here=q=>q[8]<0||q[8]===O;
    for(const [list,a0] of [[C.areas[N]||[],.42],[C.drops[N]||[],1]])for(const a of list){if(this.far(a[0]))continue;const p=new Path2D();a.slice(1).forEach(r=>poly(p,r,0,1));g.globalAlpha=a[0]===O?a0:a0*.5;g.fill(p,'evenodd')}
    for(const t of [...(C.tracks[N]||[])].sort((x,y)=>(x[0]===O)-(y[0]===O))){if(this.far(t[0]))continue;const p=new Path2D();poly(p,t[3]);g.lineWidth=Math.max(t[1],px*2.2);g.globalAlpha=t[0]===O?1:.5;g.stroke(p)}
    const pads=C.pads[N]||[],many=pads.length>150;for(const q of C.vias[N]||[]){const on=this.side?q[4]===L:q[3]===0;g.globalAlpha=on?1:.45;g.beginPath();g.arc(q[0],q[1],Math.max(q[2]/2,px*(many?1.2:on?2.2:1.6)),0,7);g.fill()}g.globalAlpha=1;
    const p=new Path2D();for(const q of pads)if(here(q)){pad(p,q);ref?.add(q[0])}g.fill(p);g.lineWidth=px*(many?.6:1.6);g.stroke(p)}
  /* only what is drawn can be pointed at */
  pickBoard(x,y,r,still=this.F[0].still,flat=this.zones){const C=B.copper,sel=this.sel,O=this.outer,L=C.layers.length-1;let m=r,h=null;const put=(d,n,pin,bonus=0,own=-1,foot)=>{d-=sel.nets.includes(n)?r*.3:0;d-=bonus;if(d<m){m=d;h={nets:[n],parts:[],own,pin,foot}}};
    let best=-1,a=1e12;C.parts.forEach((p,i)=>{const e=still?r*.7:0;if(this.faced(i)&&x>=p[2]-e&&x<=p[4]+e&&y>=p[3]-e&&y<=p[5]+e){const q=size(i)+1e6*Math.max(0,p[2]-x,x-p[4],p[3]-y,y-p[5]);if(q<a){a=q;best=i}}});
    if(!flat)B.nets.forEach((N,n)=>{const all=sel.nets.includes(n)||this.trail.has(n);if(still&&!all)return;for(const p of C.pads[N]||[]){if(p[8]>=0&&p[8]!==O)continue;const dx=Math.max(0,Math.abs(x-p[2])-p[4]/2),dy=Math.max(0,Math.abs(y-p[3])-p[5]/2),d=Math.hypot(dx,dy);if(d<r)put(d,n,`${refAt(p[0])}, вывод ${p[1]}`,r*.3,p[0],`${refAt(p[0])}.${p[1]}`)}
      for(const q of C.vias[N]||[]){if(this.side?q[4]!==L&&!all:q[3]!==0&&!all)continue;const d=Math.max(0,Math.hypot(x-q[0],y-q[1])-q[2]/2);if(d<r)put(d,n,'переход между слоями')}
      for(const t of C.tracks[N]||[]){if(t[0]!==O&&(!all||this.far(t[0])))continue;const d=Math.max(0,near(x,y,t[3])-t[1]/2);if(d<r)put(d,n,`дорожка ${(t[1]/100).toFixed(2).replace('.',',').replace(/0$/,'')} мм, ${LAY(t[0])}`,t[0]===O?r*.1:0)}});
    if(h&&!(still&&best>=0)){if(h.own<0)h.own=best;const p=h.own;if(p>=0&&byPart(p,h.nets[0]))return {nets:[],parts:[p],own:p,pin:h.pin,foot:h.foot};if(p>=0&&B.pins[p].length>8)h.own=-1;return h}return best>=0?{nets:[],parts:[best],own:best}:null}
}
/* a pad stands for its part when the part is a small one or the pad is the ground; otherwise it stands for its wire */
const byPart=(p,n)=>B.pins[p].length<3||isGnd(n),powered=n=>isGnd(n)||B.rail.has(n),pinName=a=>`${refOf(a)}, ${/^J101\./.test(a)?'контакт':'вывод'} ${a.slice(refOf(a).length+1)}`;
/* what a pin is for, by the name of its wire and its own */
const kindOf=q=>{const n=B.nets[q[1]].split('/').pop(),f=q[2]||'';if(isGnd(q[1]))return 'земля';if(B.rail.has(q[1])||/^(REGCAP|REFCAP|REFIN|REFIO|VREF|VCM$)/.test(f))return 'питание';if(/_?CLK|SCK|SCLK|DCO|FCO|RCK|TCK|CONVST|^CLOCK/.test(n)||/^(CLK|TCK|SHCP|STCP|CLOCK)/.test(f))return 'такты';if(/^(S[AB]_D[PN]|DAC_[AB]\d|[RT]X\d|P[AB]_SD|S[AB]_SDIO|I2C_SDA|SR[LR]_SER|I_SLOW|FAST|I[AB]$)/.test(n)||/^(VIN|TDI|TDO|D[S0-7]$|Q7S|V\d$|IOUT)/.test(f)||/MOSI|MISO/.test(n+f))return 'данные';return 'управление'};
function tint(){const p=document.createElement('i');document.body.append(p);for(const k of ['bg','pan','ink','mut','mid','steel','line','lv','red','hov','z0','z1','z2','z3','z4','z5','z6']){p.style.color=`var(--${k})`;ink[k]=getComputedStyle(p).color}ink.fade=ink.lv;p.style.color='color-mix(in srgb,var(--red) 36%,var(--bg))';ink.pale=getComputedStyle(p).color;p.remove()}
tint();
