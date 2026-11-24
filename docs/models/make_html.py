"""Build the self-contained MIRA two-row viewer: three.js, OrbitControls, GLTFLoader and the GLB inlined.
usage: make_html.py <model-prefix> <three.min.js> <OrbitControls.js> <GLTFLoader.js> <out.html>"""
import base64, json, sys
prefix, three, orbit, gltf, out = sys.argv[1:6]
info = json.load(open(prefix + '.json', encoding='utf8'))
P, L, CASE = info['params'], info['lines'], info['case']
glb = base64.b64encode(open(prefix + '.glb', 'rb').read()).decode()
lib = lambda p, n: f'<script>/* {n}, MIT, three.js authors */\n' + open(p, encoding='utf8').read().replace('</script', '<\\/script') + '\n</script>'
f = lambda x: ('%.2f' % x).rstrip('0').rstrip('.').replace('.', ',')
labels = [['AFE L2', -P['X_OUT'], 0, 98], ['AFE L1', -P['X_IN'], 0, 98], ['AFE R1', P['X_IN'], 0, 98], ['AFE R2', P['X_OUT'], 0, 98],
          ['Формовка', -P['X_AUX'], 0, 78], ['Питание', P['X_AUX'], 0, 78], ['Crossbar · сокет (пример)', 0, 0, 30],
          ['Вдув · фильтр', 0, P['FAN_Y'] - 14, 96], ['Выдув', 0, P['REAR_Y'], 96], ['Свой Zynq-модуль с радиатором', 0, 0, -24],
          ['Плата индикации · STOP (вариант)', 0, P['FAN_Y'] - 12, 112], ['24 В · USB 3', -96, P['REAR_Y'] + 6, 20], ['Материнская', 70, -70, 2]]
html = '''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MIRA: два ряда карт</title>
<style>
:root{--paper:#eef1ee;--panel:#f8faf8;--ink:#17201b;--muted:#55625b;--rule:#c9d2cc;--accent:#b5721c;--stage-top:#2a2f35;--stage-bottom:#111418;--font:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif;--mono:"IBM Plex Mono",ui-monospace,Menlo,monospace}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--paper:#121614;--panel:#181d1a;--ink:#e3e9e5;--muted:#9aa8a0;--rule:#2e3732;--accent:#e0a64f}}
:root[data-theme="dark"]{color-scheme:dark;--paper:#121614;--panel:#181d1a;--ink:#e3e9e5;--muted:#9aa8a0;--rule:#2e3732;--accent:#e0a64f}
*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 var(--font)}
.wrap{max-width:1320px;margin:0 auto;padding:20px 16px 40px}.eyebrow{font:500 12px var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--accent)}
h1{font-size:28px;line-height:1.15;margin:6px 0 8px}.lede{max-width:76ch;color:var(--muted);margin:0 0 16px}
.main{display:grid;grid-template-columns:minmax(0,1fr) 330px;gap:16px}@media(max-width:900px){.main{grid-template-columns:1fr}}
.stage{position:relative;min-height:560px;border:1px solid var(--rule);border-radius:12px;overflow:hidden;background:radial-gradient(ellipse at 50% 30%,var(--stage-top),var(--stage-bottom))}
canvas{display:block;width:100%;height:100%;position:absolute;inset:0}
.labels{position:absolute;inset:0;pointer-events:none}.lbl{position:absolute;transform:translate(-50%,-100%);font:500 11px var(--mono);background:#0d1013cc;border:1px solid #ffffff24;border-radius:6px;padding:2px 6px;white-space:nowrap;color:#e8ecef}
.toolbar{position:absolute;left:10px;right:10px;bottom:10px;display:flex;flex-wrap:wrap;gap:6px}
.toolbar button{font:500 12px var(--font);padding:6px 10px;border-radius:8px;border:1px solid #ffffff2e;background:#0d1013d9;color:#e8ecef;cursor:pointer}.toolbar button[aria-pressed="true"]{border-color:#e0a64f;color:#f3c77d}
.hint{position:absolute;top:10px;right:12px;font:12px var(--mono);color:#aab3ba}.status{position:absolute;top:10px;left:12px;font:12px var(--mono);color:#aab3ba}
aside{display:grid;gap:12px;align-content:start}section{background:var(--panel);border:1px solid var(--rule);border-radius:12px;padding:14px}
h2{font-size:15px;margin:0 0 8px}table{width:100%;border-collapse:collapse;font-size:13px}td{padding:4px 0;border-bottom:1px solid var(--rule);vertical-align:top}td.v{text-align:right;font-family:var(--mono);white-space:nowrap;padding-left:8px}
ul{margin:0;padding-left:18px;font-size:13px}li{margin:4px 0}.muted{color:var(--muted);font-size:12px}
.fallback{position:absolute;inset:0;display:grid;place-items:center;padding:20px;text-align:center;color:#aab3ba}.fallback[hidden]{display:none}
</style></head><body><div class="wrap">
<div class="eyebrow">MIRA · концепция компоновки · 22.11.2026 · v3</div>
<h1>Два ряда карт по обе стороны от кроссбара</h1>
<p class="lede">По две карты AFE слева и справа от сменной платы Crossbar, снаружи — питание и формовка. Вентиляторы на обоих торцах: спереди вдувают через пылевой фильтр, сзади выдувают — воздух идёт вдоль зазоров между картами. Под сокетом свой Zynq-модуль с радиатором, разъёмы — по его краям. За передней панелью плата индикации, сзади вход 24 В и USB 3. Платы чёрные, детали — по составу AFE (ЦАП, ОУ, ключи, FPGA, АЦП, стабилизаторы), но расставлены условно. Размеры — оценка для ТЗ 2.2, 2.5, 2.9, не чертёж.</p>
<div class="main"><div class="stage" id="stage"><canvas id="view" aria-label="3D-модель компоновки MIRA"></canvas><div class="labels" id="labels"></div>
<div class="status" id="status">загрузка модели…</div><div class="hint">тяните — вращать · колесо — масштаб · правая кнопка — сдвиг</div>
<div class="toolbar" role="toolbar" aria-label="Вид модели">
<button id="b-case" aria-pressed="true">Корпус</button><button id="b-lid" aria-pressed="false">Крышка</button><button id="b-flow" aria-pressed="true">Поток воздуха</button><button id="b-shield" aria-pressed="false">Экран над сокетом</button><button id="b-labels" aria-pressed="true">Подписи</button>
<button id="b-iso">Изометрия</button><button id="b-top">Сверху</button><button id="b-front">С торца</button><button id="b-close">Карта AFE</button><button id="b-bottom">Снизу: Zynq</button></div>
<div class="fallback" id="fallback" hidden>3D-вид не запустился. Размеры — в колонке справа.</div></div>
<aside><section><h2>Размеры (оценка)</h2><table>
<tr><td>Шаг слотов в ряду, под поток</td><td class="v">__PITCH__ мм</td></tr>
<tr><td>Внутренние карты от центра</td><td class="v">±__XIN__ мм</td></tr>
<tr><td>Внешние карты от центра</td><td class="v">±__XOUT__ мм</td></tr>
<tr><td>Место под плату Crossbar</td><td class="v">__GAP__ мм</td></tr>
<tr><td>Материнская плата</td><td class="v">__MB__ мм</td></tr>
<tr><td>Под материнской платой (модуль Zynq)</td><td class="v">__STAND__ мм</td></tr><tr><td>Корпус (снаружи)</td><td class="v">__CASE__ мм</td></tr>
<tr><td>Путь до разъёма Crossbar, внутренние</td><td class="v">__LIN__ мм</td></tr>
<tr><td>То же, внешние</td><td class="v">__LOUT__ мм</td></tr></table>
<p class="muted">Корпус слота DDR4, вентиляторы 80 × 80 × 25 мм и корпус прибора — типовые размеры, не по чертежу.</p></section>
<section><h2>Что на карте AFE (условно)</h2><ul><li>Внизу 16 каналов: MS9714, три OPA197, TMUX6112 с обратной стороны, пассивные.</li><li>Над каналами — DG212B и драйверы осциллографа TPH2502.</li><li>Вверху ECP5 (BGA-256), два AD9637, AD7616, flash, генератор, LM317M/LM337 и банк конденсаторов.</li><li>Позолоченный край DIMM-288 с обеих сторон.</li></ul></section>
<section><h2>Что проверить</h2><ul><li>Шаг 15–20 мм хватает для потока — тепловая модель (7.5).</li><li>Поток над сокетом: нужен ли экран.</li><li>Длины линий внешних карт — в бюджете ТЗ 3.8.</li></ul></section></aside></div></div>
__THREE__
__ORBIT__
__GLTF__
<script>
const GLB_B64="__GLB__",LABELS=__LABELS__,P=__P__;
(function(){
 const stage=document.getElementById('stage'),canvas=document.getElementById('view'),labels=document.getElementById('labels'),status=document.getElementById('status');
 if(!window.THREE||!THREE.OrbitControls||!THREE.GLTFLoader){document.getElementById('fallback').hidden=false;status.hidden=true;return;}
 const renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:true});renderer.setPixelRatio(Math.min(2,devicePixelRatio));renderer.outputEncoding=THREE.sRGBEncoding;
 renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;
 const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(32,1,1,6000);
 scene.add(new THREE.HemisphereLight(0xdfe8ff,0x23262b,0.75));
 const key=new THREE.DirectionalLight(0xffffff,1.1);key.position.set(260,420,300);scene.add(key);
 const rim=new THREE.DirectionalLight(0xa8c4ff,0.55);rim.position.set(-300,180,-260);scene.add(rim);
 const fill=new THREE.PointLight(0xffd7a0,0.35,900);fill.position.set(0,140,0);scene.add(fill);const under=new THREE.DirectionalLight(0xe8eeff,0.7);under.position.set(120,-320,180);scene.add(under);
 const controls=new THREE.OrbitControls(camera,canvas);controls.enableDamping=true;controls.target.set(0,35,0);
 const groups={case:[],lid:[],shield:[],flow:[],filter:[]};
 const bin=Uint8Array.from(atob(GLB_B64),c=>c.charCodeAt(0)).buffer;
 new THREE.GLTFLoader().parse(bin,'',g=>{
  const root=g.scene;root.scale.setScalar(1000);
  root.traverse(o=>{if(!o.isMesh)return;const name=[o.name,o.parent?.name,o.geometry?.name].filter(Boolean).join(' ');const grp=(name.match(/^(case|lid|shield|fans|mainboard|crossbar|zynq|slots|filter|indicator|wiring|AFE|Power|Forming)/)||[''])[0];
   const m=o.material;m.flatShading=true;m.needsUpdate=true;
   if(grp==='lid'){m.transparent=true;m.opacity=.2;m.depthWrite=false;groups.lid.push(o);}
   if(grp==='shield'){m.transparent=true;m.opacity=.16;m.depthWrite=false;groups.shield.push(o);}
   if(grp==='case')groups.case.push(o);if(grp==='filter'){groups.filter.push(o);m.transparent=true;m.opacity=.55;}});
  scene.add(root);status.hidden=true;
  groups.lid.forEach(o=>o.visible=false);groups.shield.forEach(o=>o.visible=false);
 },e=>{status.textContent='модель не загрузилась';});
 // airflow: arrows along every gap, from the fans to the far end
 for(const x of [-(P.X_OUT+P.X_AUX)/2,-(P.X_IN+P.X_OUT)/2,0,(P.X_IN+P.X_OUT)/2,(P.X_OUT+P.X_AUX)/2])for(const z of [28,62]){const a=new THREE.ArrowHelper(new THREE.Vector3(0,0,-1),new THREE.Vector3(x,z,-P.FAN_Y-8),(P.REAR_Y-P.FAN_Y)-14,0x4fb6ff,14,7);a.line.material.transparent=true;a.line.material.opacity=.8;scene.add(a);groups.flow.push(a);}
 const tags=LABELS.map(([t,x,y,z])=>({t,pos:new THREE.Vector3(x,z,-y)})),els=tags.map(t=>{const d=document.createElement('div');d.className='lbl';d.textContent=t.t;labels.appendChild(d);return d});
 const views={iso:[[330,340,370],[0,30,0]],top:[[0,520,1],[0,0,0]],front:[[0,80,420],[0,40,0]],close:[[-8,120,-75],[P.X_IN,45,5]],bottom:[[150,-140,170],[0,-18,0]]};
 function view(v){const [c,t]=views[v];camera.position.set(...c);controls.target.set(...t);controls.update();}
 view('iso');
 function size(){const w=stage.clientWidth,h=stage.clientHeight;renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();}
 new ResizeObserver(size).observe(stage);size();
 const toggle=(id,fn)=>{const b=document.getElementById(id);b.onclick=()=>{const on=b.getAttribute('aria-pressed')!=='true';b.setAttribute('aria-pressed',on);fn(on)}};
 toggle('b-case',on=>[...groups.case,...groups.filter].forEach(o=>o.visible=on));toggle('b-lid',on=>groups.lid.forEach(o=>o.visible=on));toggle('b-flow',on=>groups.flow.forEach(o=>o.visible=on));
 toggle('b-shield',on=>groups.shield.forEach(o=>o.visible=on));toggle('b-labels',on=>labels.hidden=!on);
 for(const v of ['iso','top','front','close','bottom'])document.getElementById('b-'+v).onclick=()=>{view(v);if(v==='bottom'){const b=document.getElementById('b-case');if(b.getAttribute('aria-pressed')==='true')b.click();}};
 const tmp=new THREE.Vector3();
 (function loop(){controls.update();renderer.render(scene,camera);const w=stage.clientWidth,h=stage.clientHeight;tags.forEach((t,i)=>{tmp.copy(t.pos).project(camera);const e=els[i];e.style.left=((tmp.x+1)/2*w)+'px';e.style.top=((1-tmp.y)/2*h)+'px';e.style.display=tmp.z<1&&Math.abs(tmp.x)<1.1&&Math.abs(tmp.y)<1.1?'':'none'});requestAnimationFrame(loop)})();
})();
</script></body></html>'''
rep = {'__PITCH__': f(P['PITCH']), '__XIN__': f(P['X_IN']), '__XOUT__': f(P['X_OUT']), '__GAP__': f(P['GAP_BETWEEN_INNER']),
       '__MB__': '%d × %d' % (round(P['MB'][0]), round(P['MB'][1])), '__STAND__': f(P['STANDOFF']), '__CASE__': '%d × %d × %d' % (round(CASE['W']), round(CASE['D']), round(CASE['H'])),
       '__LIN__': '%d–%d' % (round(L['inner'][0]), round(L['inner'][1])), '__LOUT__': '%d–%d' % (round(L['outer'][0]), round(L['outer'][1])),
       '__THREE__': lib(three, 'three.js r128'), '__ORBIT__': lib(orbit, 'OrbitControls r128'), '__GLTF__': lib(gltf, 'GLTFLoader r128'),
       '__GLB__': glb, '__LABELS__': json.dumps(labels, ensure_ascii=False), '__P__': json.dumps(P)}
for k, v in rep.items(): html = html.replace(k, v)
open(out, 'w', encoding='utf8').write(html)
print(len(html))
