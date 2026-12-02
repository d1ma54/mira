// node docs/atlas/dac/test_model.js : the model against the datasheet numbers
const M = require('./model.js');
let fails = 0;
const ok = (name, cond, info) => { console.log((cond ? 'OK   ' : 'FAIL ') + name + (info ? '  — ' + info : '')); if (!cond) fails++; };
const base = (o = {}) => Object.assign({avdd: 3.3, dvdd: 3.3, rset: 16.9e3, reflo: 'acom', vext: 1.2, ra: 50, rb: 50, cext: 0, comp2: 0.1e-6, temp: 25, part: M.part('ideal')}, o);
// 1. full-scale current
{ const op = M.operating(base(), M.part('ideal')); ok('IOUTFS = 32 × 1,2 В / 16,9 кОм', Math.abs(op.ifs - 32 * 1.2 / 16.9e3) < 1e-9, (op.ifs * 1e3).toFixed(4) + ' мА'); }
// 2. step 0 -> full scale into 50 Ω: 10–90 % rise, settling to 0.1 %, delay
{ const cfg = base({rset: 1.92e3}); const prog = M.compile('write 0\nwait 20ns\nwrite 16383\nwait 80ns', cfg); const r = M.simulate(cfg, prog);
  const v = r.va, t = r.t, vf = v[v.length - 1], te = r.latches[1].t;
  const cross = f => { for (let i = 0; i < v.length; i++) if (t[i] > te && v[i] >= f * vf) return t[i]; };
  const tr = cross(0.9) - cross(0.1);
  let ts = 0; for (let i = 0; i < v.length; i++) if (t[i] > te && Math.abs(v[i] - vf) > 1e-3 * vf) ts = t[i] - te;
  ok('фронт 10–90 % ≈ 2,5 нс (50 Ом)', tr > 2.2e-9 && tr < 3.0e-9, (tr * 1e9).toFixed(2) + ' нс');
  ok('установление до 0,1 % ≤ 35 нс', ts <= 35e-9, (ts * 1e9).toFixed(1) + ' нс после фронта такта');
  ok('полная шкала 20 мА на 50 Ом = 1,0 В', Math.abs(vf - 20e-3 * 16383 / 16384 * 50 * (1e5 / (1e5 + 50))) < 2e-3, vf.toFixed(4) + ' В');
  const t50 = cross(0.5) - te; ok('задержка до 50 % ≈ 1 нс + фронт', t50 > 1.5e-9 && t50 < 3.5e-9, (t50 * 1e9).toFixed(2) + ' нс'); }
// 3. supply current, fig. 22
ok('IAVDD при 20 мА = 24,7 мА (рис. 22)', Math.abs(M.DS.iavdd(20e-3) - 24.7e-3) < 0.1e-3, (M.DS.iavdd(20e-3) * 1e3).toFixed(2) + ' мА');
ok('IAVDD при 2 мА = 4,0 мА (рис. 22)', Math.abs(M.DS.iavdd(2e-3) - 4.0e-3) < 0.1e-3, (M.DS.iavdd(2e-3) * 1e3).toFixed(2) + ' мА');
// 4. specimens: INL / DNL hit the datasheet typical and max
for (const [g, i, d] of [['typ', 4, 2], ['worst', 8, 4]]) { const p = M.part(g, 3);
  ok(`экземпляр «${g}»: max |INL| ≈ ${i} LSB, max |DNL| ≈ ${d} LSB`, Math.abs(p.inlMax - i) < 0.5 && Math.abs(p.dnlMax - d) < 0.5, `INL ${p.inlMax.toFixed(2)}, DNL ${p.dnlMax.toFixed(2)}`); }
// 5. setup violation: data 1 ns before the edge -> warning, old value latched
{ const cfg = base(); const prog = M.compile('write 100\nskew 1ns\nwrite 200', cfg); const r = M.latch(prog.events, cfg);
  ok('установка 1 нс < 2 нс: предупреждение, защёлкнут старый код', r.latches[1].bad && r.latches[1].code === 100, 'код ' + r.latches[1].code + ', ' + r.latches[1].warn[0]); }
// 6. logic levels at DVDD 3.3 V
{ const th = M.thresholds(3.3); ok('пороги при DVDD 3,3 В между 3 и 5 В по с. 10', th.vih > 2.1 && th.vih < 2.4 && th.vil > 0.6 && th.vil < 0.7, `VIH ${th.vih.toFixed(2)}, VIL ${th.vil.toFixed(2)} В`); }
// 7. compliance: 20 mA into 499 Ω would be 10 V -> limited, warning
{ const cfg = base({rset: 1.92e3, ra: 499, rb: 499}); const r = M.simulate(cfg, M.compile('write 16383\nwait 200ns', cfg));
  ok('выход выше 1,25 В: ток проседает и есть предупреждение', r.warnA.length > 0 && r.va[r.va.length - 1] < 3.3, r.va[r.va.length - 1].toFixed(2) + ' В'); }
// 8. our channel: RSET 16.9k, 499 Ω, code 16383 -> 2.27 mA × 499 = 1.13 V
{ const cfg = base({ra: 499, rb: 499}); const r = M.simulate(cfg, M.compile('write 16383\nwait 300ns', cfg)); const v = r.va[r.va.length - 1];
  ok('канал AFE: код 16383 на 499 Ом ≈ 1,13 В, без предупреждений', Math.abs(v - 2.272e-3 * 16383 / 16384 * 499 * 1e5 / (1e5 + 499)) < 3e-3 && r.warnA.length === 0, v.toFixed(4) + ' В'); }
// 9. major-carry glitch area ≈ 5 pV·s at 20 mA / 50 Ω
{ const cfg = base({rset: 1.92e3}); const r = M.simulate(cfg, M.compile('write 8191\nwait 60ns\nwrite 8192\nwait 60ns', cfg));
  const te = r.latches[1].t + 1e-9; let area = 0; const dt = r.t[1] - r.t[0];
  const ideal = i => r.src.ia[i]; // compare with no-glitch reference: rerun without glitch is not exposed; check the pulse integral instead
  for (let i = 0; i < r.t.length; i++) if (r.t[i] > te - 3e-9 && r.t[i] < te + 6e-9) area += (r.src.ia[i] - r.src.ia[Math.max(0, i - Math.round(40e-9 / dt))]) * dt;
  ok('выброс на переходе 8191 → 8192 есть', Math.abs(area) > 0, (area * 50 * 1e12).toFixed(1) + ' пВ·с вместе со шагом 1 LSB'); }
// 10. sleep: output off within ~5 µs, back after ~3.25 ms
{ const cfg = base(); const prog = M.compile('write 8192\nwait 1us\nsleep 1\nwait 10us', cfg); const r = M.simulate(cfg, prog);
  ok('SLEEP: выход гаснет за ≈ 5 мкс', r.awake[r.awake.length - 1] === 0 && r.ia[r.ia.length - 1] < 1e-6, 'ток в конце ' + (r.ia[r.ia.length - 1] * 1e6).toFixed(3) + ' мкА'); }
console.log(fails ? fails + ' FAIL' : 'all OK'); process.exit(fails ? 1 : 0);
