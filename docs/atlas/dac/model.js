// MS9714 (Ruimeng): 14-bit, 125 MSPS current-output DAC. Behavioural model from the datasheet V1.4 (2026-03-03).
// Every number below cites the datasheet page («с. N»). Where the datasheet gives no number, the assumption is
// marked ASSUMED and shown on the page.
// Works in the browser (global MS9714) and in node (module.exports) for the tests.
"use strict";
const MS9714 = (() => {
  const DS = {
    bits: 14, fclkMax: 125e6,                                // с. 1, 9
    vref: {typ: 1.20, min: 1.08, max: 1.32, tc: 50e-6},       // с. 7–8, ppm/°C
    ifs: {min: 2e-3, max: 20e-3}, k: 32,                      // IOUTFS = 32 × IREF, с. 8, 23
    compliance: {min: -1.0, max: 1.25},                        // output voltage range, с. 7
    rout: 100e3, cout: 5e-12,                                  // с. 7
    inl: {typ: 4, max: 8}, dnl: {typ: 2, max: 4},              // LSB, с. 7
    offset: 0.025e-2,                                          // % FSR, с. 7
    gain: {intTyp: 1e-2, intMax: 5e-2, extTyp: 2e-2},          // с. 7
    gainTc: 100e-6,                                            // internal reference, с. 8
    tpd: 1e-9, trise: 2.5e-9, tst: 35e-9,                      // с. 9
    glitch: 5e-12 / 50,                                        // 5 pV·s on 50 Ω -> A·s at IOUTFS = 20 mA, с. 9
    noise: {at2mA: 30e-12, at20mA: 50e-12},                    // A/√Hz, с. 9
    ts: 2e-9, th: 1.5e-9, tlpw: 3.5e-9,                        // setup, hold, latch pulse width, с. 10
    logic: [[1.8, 1.5, 0.4], [3.0, 2.1, 0.6], [5.0, 3.5, 0.8]],  // DVDD, VIH min, VIL max, с. 10
    inLeak: 10e-6, cin: 5e-12,                                 // digital input current max, capacitance, с. 10
    avdd: {min: 2.7, max: 5.5}, dvdd: {min: 1.8, max: 5.5},    // с. 8
    iavdd: (ifs) => 1.7e-3 + 1.15 * ifs,                       // fit of fig. 22 (4.0 mA @ 2 mA … 24.7 mA @ 20 mA), с. 21
    isleepMax: 8.5e-3,                                         // с. 8 (max, no typical given)
    sleepOff: 5e-6, sleepOn: 3.25e-3, comp2Ref: 0.1e-6,        // with 0.1 µF on COMP2, с. 26
    refioLoadMax: 100e-9, refioRin: 1e6, refBw: 0.4e6,         // с. 7, 24
    lowAvddIfs: 12e-3,                                         // AVDD < 3 V: keep IOUTFS ≤ 12 mA, с. 8 note 5
  };
  const ASSUMED = [
    'Разбиение источников тока: 5 старших разрядов — 31 одинаковый источник, 9 младших — двоичные (как у аналога AD9744; в даташите MS9714 сказано только «сегментированная структура»).',
    'Форма переходного процесса: фронт второго порядка с 10–90 % за 2,5 нс плюс провал 6 % через 10 нс, снято с рис. 21 (с. 21).',
    'Выброс 5 пВ·с относится к переходам, где переключаются двоичные разряды; на переходе 8191 → 8192 он полный, пропорционально меньше на других.',
    'Ток DVDD — по рис. 24 (DVDD 3 В): ≈ (0,4 + 5,6 × активность данных) мА при 125 МГц, пропорционально частоте.',
    'Выше 1,25 В на выходе ток плавно проседает к нулю у AVDD − 0,2 В (даташит даёт только допустимый диапазон −1…+1,25 В).',
    'Ток в режиме сна показан по максимуму даташита (8,5 мА), типового значения в даташите нет.',
  ];
  // ---------- one specimen of the part ----------
  function rng(seed) { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; }; }
  function gauss(r) { let u = 0, v = 0; while (u === 0) u = r(); v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  const NU = 31, WU = 512, NB = 9;                              // ASSUMED segmentation
  function levels(eu, eb, grad, su, sb) {
    const L = new Float64Array(16384);
    const cu = new Float64Array(NU + 1); for (let i = 0; i < NU; i++) cu[i + 1] = cu[i] + WU + su * eu[i] + grad * (i - 15);
    for (let c = 0; c < 16384; c++) {
      let x = cu[c >> 9]; const lo = c & 511;
      for (let k = 0; k < NB; k++) if (lo >> k & 1) x += (1 << k) + sb * eb[k] * Math.sqrt(1 << k);
      L[c] = x;
    }
    return L;
  }
  function linearity(L) {                                        // endpoint INL and DNL in LSB
    const lsb = (L[16383] - L[0]) / 16383, inl = new Float64Array(16384), dnl = new Float64Array(16384);
    let mi = 0, md = 0;
    for (let c = 0; c < 16384; c++) { inl[c] = (L[c] - L[0]) / lsb - c; mi = Math.max(mi, Math.abs(inl[c])); if (c) { dnl[c] = (L[c] - L[c - 1]) / lsb - 1; md = Math.max(md, Math.abs(dnl[c])); } }
    return {inl, dnl, inlMax: mi, dnlMax: md};
  }
  function part(grade = 'typ', seed = 1) {
    if (grade === 'ideal') {
      const L = new Float64Array(16384); for (let c = 0; c < 16384; c++) L[c] = c;
      return {grade, seed, L, vrefErr: 0, gainErr: 0, offset: 0, ...linearity(L)};
    }
    const r = rng(seed), eu = Array.from({length: NU}, () => gauss(r)), eb = Array.from({length: NB}, () => gauss(r));
    const grad = gauss(r) >= 0 ? 1 : -1;
    const tI = grade === 'worst' ? DS.inl.max : DS.inl.typ, tD = grade === 'worst' ? DS.dnl.max : DS.dnl.typ;
    // scale mismatch so that max |INL| and max |DNL| equal the datasheet value for this grade
    let su = 1, sb = 1, g = 0.05;
    for (let it = 0; it < 12; it++) {
      const s = linearity(levels(eu, eb, grad * g, su, sb));
      g *= Math.pow(tI / Math.max(s.inlMax, 1e-6), 0.7); su *= Math.pow(tI / Math.max(s.inlMax, 1e-6), 0.3); sb *= Math.pow(tD / Math.max(s.dnlMax, 1e-6), 0.9);
    }
    const L = levels(eu, eb, grad * g, su, sb), lin = linearity(L);
    const k = grade === 'worst' ? 1 : 0.35;
    const vrefErr = grade === 'worst' ? -0.03 : 0.006 * gauss(r);                 // part of the gain error with the internal reference
    const gainErr = grade === 'worst' ? -DS.gain.intMax - vrefErr : DS.gain.intTyp * 0.6 * gauss(r);
    const offset = (grade === 'worst' ? 1 : 0.3 * gauss(r)) * DS.offset;
    return {grade, seed, L, vrefErr, gainErr, offset, ...lin, k};
  }
  // ---------- logic levels ----------
  function thresholds(dvdd) {
    const t = DS.logic; let i = 0; while (i < t.length - 2 && dvdd > t[i + 1][0]) i++;
    const [a, b] = [t[i], t[i + 1]], f = Math.max(0, Math.min(1, (dvdd - a[0]) / (b[0] - a[0])));
    return {vih: a[1] + (b[1] - a[1]) * f, vil: a[2] + (b[2] - a[2]) * f};
  }
  // ---------- static operating point ----------
  function operating(cfg, sp) {
    const T = (cfg.temp ?? 25) - 25, ext = cfg.reflo === 'avdd';
    const vref = ext ? cfg.vext : DS.vref.typ * (1 + sp.vrefErr) * (1 + (sp.grade === 'ideal' ? 0 : DS.vref.tc * T * (sp.k ?? 0.35)));
    const iref = vref / cfg.rset;
    const gain = 1 + sp.gainErr + (ext || sp.grade === 'ideal' ? 0 : DS.gainTc * T * (sp.k ?? 0.35) * 0.5);
    const ifs = DS.k * iref * gain;
    const warn = [];
    if (ext && (cfg.vext < 0.1 || cfg.vext > 1.25)) warn.push(`Внешняя опора ${cfg.vext} В вне 0,1…1,25 В (с. 7)`);
    if (ifs < DS.ifs.min * 0.999 || ifs > DS.ifs.max * 1.001) warn.push(`IOUTFS = ${(ifs * 1e3).toFixed(2)} мА вне 2…20 мА (с. 8): меняйте RSET`);
    if (cfg.avdd < 3 && ifs > DS.lowAvddIfs) warn.push('AVDD ниже 3 В: даташит советует IOUTFS ≤ 12 мА (с. 8, прим. 5)');
    if (cfg.avdd < DS.avdd.min || cfg.avdd > DS.avdd.max) warn.push(`AVDD ${cfg.avdd} В вне 2,7…5,5 В (с. 8)`);
    if (cfg.dvdd < DS.dvdd.min || cfg.dvdd > DS.dvdd.max) warn.push(`DVDD ${cfg.dvdd} В вне 1,8…5,5 В (с. 8)`);
    return {vref, iref, ifs, warn, ext};
  }
  // ---------- program: commands -> pin events ----------
  // Commands (one per line, # comments): code N | bit K 0/1 | level V | edge | write N | wait T | clock F | clock off |
  // skew T | ramp A B STEP | sine F AMP MID DUR | sleep 0/1 | mark TEXT
  function parseT(s) { const m = String(s).trim().match(/^([-+0-9.e]+)\s*(ps|ns|us|мкс|µs|ms|мс|s|с)?$/i); if (!m) throw new Error('время: ' + s);
    return +m[1] * ({ps: 1e-12, ns: 1e-9, us: 1e-6, 'мкс': 1e-6, 'µs': 1e-6, ms: 1e-3, 'мс': 1e-3, s: 1, 'с': 1}[(m[2] || 'ns').toLowerCase()]); }
  function parseF(s) { const m = String(s).trim().match(/^([0-9.e]+)\s*(hz|khz|mhz|гц|кгц|мгц)?$/i); if (!m) throw new Error('частота: ' + s);
    return +m[1] * ({hz: 1, khz: 1e3, mhz: 1e6, 'гц': 1, 'кгц': 1e3, 'мгц': 1e6}[(m[2] || 'mhz').toLowerCase()]); }
  function parseN(s) { s = String(s).trim().replace(/_/g, ''); const v = /^0x/i.test(s) ? parseInt(s, 16) : /^0b/i.test(s) ? parseInt(s.slice(2), 2) : Math.round(+s);
    if (!Number.isFinite(v) || v < 0 || v > 16383) throw new Error('код 0…16383: ' + s); return v; }
  function compile(text, cfg) {
    const ev = [], marks = []; let clocked = 0, t = 20e-9, vhi = cfg.dvdd, skew = 4e-9, clk = null, data = 0, sleep = 0;
    const bits = new Array(14).fill(0);
    const setBit = (k, b, tt) => { if (bits[k] !== b) { bits[k] = b; ev.push({t: tt, pin: 'DB' + k, v: b ? vhi : 0}); } };
    const setCode = (c, tt) => { data = c; for (let k = 0; k < 14; k++) setBit(k, c >> k & 1, tt); };
    const pulse = (tt, w = 5e-9) => { ev.push({t: tt, pin: 'CLOCK', v: vhi}); ev.push({t: tt + w, pin: 'CLOCK', v: 0}); };
    const runClock = (until) => { // continuous clock between clk.t and until
      if (!clk) return; const P = 1 / clk.f; let tt = clk.next; while (tt < until) { pulse(tt, P / 2); tt += P; } clk.next = tt; };
    for (let k = 0; k < 14; k++) ev.push({t: 0, pin: 'DB' + k, v: 0});
    ev.push({t: 0, pin: 'CLOCK', v: 0}); ev.push({t: 0, pin: 'SLEEP', v: 0});
    const lines = text.split('\n');
    lines.forEach((raw, li) => {
      const line = raw.replace(/#.*/, '').trim(); if (!line) return;
      const [cmd, ...a] = line.split(/\s+/); const c = cmd.toLowerCase();
      try {
        if (c === 'code') { setCode(parseN(a[0]), t); }
        else if (c === 'bit') { const k = +a[0]; if (!(k >= 0 && k <= 13)) throw new Error('разряд 0…13'); setBit(k, +a[1] ? 1 : 0, t); }
        else if (c === 'level') { vhi = +a[0]; }
        else if (c === 'skew') { skew = parseT(a[0]); }
        else if (c === 'edge') { if (clk) throw new Error('edge при постоянном такте не нужен'); pulse(t); t += 12e-9; }
        else if (c === 'write') {
          const v = parseN(a[0]);
          if (clk) { // data change on the falling edge before the next rising edge
            const P = 1 / clk.f; const nextRise = Math.max(clk.next, t); runClock(nextRise); setCode(v, nextRise - Math.min(skew, P / 2)); t = nextRise; runClock(t + P * 0.999); t = clk.next;
          } else { setCode(v, t); pulse(t + skew); t += skew + 40e-9; }
          marks.push({t, text: String(v)});
        }
        else if (c === 'wait') { const d = parseT(a[0]); runClock(t + d); t += d; }
        else if (c === 'clock') {
          if (/off/i.test(a[0])) { clk = null; }
          else { const f = parseF(a[0]); clk = {f, next: t + 2e-9}; clocked = f; }
        }
        else if (c === 'sleep') { sleep = +a[0] ? 1 : 0; ev.push({t, pin: 'SLEEP', v: sleep ? vhi : 0}); }
        else if (c === 'ramp') {
          const A = parseN(a[0]), B = parseN(a[1]), S = Math.max(1, parseN(a[2] || '1024')); const dir = B >= A ? 1 : -1;
          for (let v = A; dir > 0 ? v <= B : v >= B; v += dir * S) lines_write(v);
        }
        else if (c === 'sine') {
          if (!clk) throw new Error('sine нужен постоянный такт: clock 50MHz');
          const f = parseF(a[0]), amp = +a[1], mid = +a[2], dur = parseT(a[3] || '2us'); const P = 1 / clk.f, n = Math.round(dur / P);
          for (let i = 0; i < n; i++) lines_write(Math.max(0, Math.min(16383, Math.round(mid + amp * Math.sin(2 * Math.PI * f * i * P)))));
        }
        else if (c === 'mark') { marks.push({t, text: a.join(' ')}); }
        else throw new Error('неизвестная команда ' + cmd);
      } catch (e) { throw new Error(`строка ${li + 1}: ${e.message}`); }
    });
    function lines_write(v) {
      if (clk) { const P = 1 / clk.f; const nr = Math.max(clk.next, t); runClock(nr); setCode(v, nr - Math.min(skew, P / 2)); t = nr; runClock(t + P * 0.999); t = clk.next; }
      else { setCode(v, t); pulse(t + skew); t += skew + 40e-9; }
    }
    t += 60e-9; runClock(t);
    ev.sort((x, y) => x.t - y.t);
    return {events: ev, tEnd: t, marks, clocked};
  }
  // ---------- latch: what the part actually captures ----------
  function latch(events, cfg) {
    const {vih, vil} = thresholds(cfg.dvdd);
    const pins = {}; for (const e of events) (pins[e.pin] = pins[e.pin] || []).push(e);
    const lvl = v => v >= vih ? 1 : v <= vil ? 0 : null;
    const valueAt = (list, t) => { let v = list[0].v, tc = -1, k = 0; for (; k < list.length && list[k].t <= t; k++) { if (list[k].v !== v || k === 0) tc = list[k].t; v = list[k].v; } return {v, tc, next: k < list.length ? list[k].t : Infinity}; };
    const clk = pins.CLOCK || [], out = [], warn = [];
    let prevCode = 0, lastRise = -1, prev = 0, highSince = null;
    for (const e of clk) {
      const now = lvl(e.v);
      if (now === null) warn.push({t: e.t, text: `CLOCK ${e.v.toFixed(2)} В — между порогами ${vil.toFixed(2)} и ${vih.toFixed(2)} В (с. 10)`});
      if (prev === 0 && now === 1) {
        const te = e.t, w = [];
        if (lastRise >= 0 && te - lastRise < 1 / DS.fclkMax * 0.999) w.push(`такт ${(1e-6 / (te - lastRise)).toFixed(0)} МГц выше 125 МГц`);
        let code = 0, bad = false;
        for (let k = 0; k < 14; k++) {
          const L = pins['DB' + k]; const {v, tc, next} = valueAt(L, te);
          let b = lvl(v);
          const prevBit = prevCode >> k & 1;
          if (b === null) { w.push(`DB${k}: ${v.toFixed(2)} В между порогами`); b = prevBit; bad = true; }
          if (te - tc < DS.ts && tc > 0) { w.push(`DB${k}: установка ${((te - tc) * 1e9).toFixed(2)} нс < 2 нс`); b = (valueAt(L, tc - 1e-15).v >= vih) ? 1 : 0; bad = true; }
          if (next - te < DS.th) { w.push(`DB${k}: удержание ${((next - te) * 1e9).toFixed(2)} нс < 1,5 нс`); bad = true; }
          code |= b << k;
        }
        out.push({t: te, code, prev: prevCode, warn: w, bad});
        prevCode = code; lastRise = te; highSince = te;
      }
      if (prev === 1 && now === 0 && highSince !== null && e.t - highSince < DS.tlpw) warn.push({t: e.t, text: `импульс такта ${((e.t - highSince) * 1e9).toFixed(1)} нс < 3,5 нс (с. 10)`});
      prev = now === null ? prev : now;
    }
    return {latches: out, warn};
  }
  // ---------- analog waveform ----------
  function simulate(cfg, prog, opts = {}) {
    const sp = cfg.part, op = operating(cfg, sp), {latches, warn} = latch(prog.events, cfg);
    const T = opts.tEnd || prog.tEnd, N = Math.min(opts.maxPoints || 60000, Math.max(2000, Math.ceil(T / 0.05e-9)));
    const dt = T / N, t = new Float64Array(N + 1); for (let i = 0; i <= N; i++) t[i] = i * dt;
    const LS = sp.L, Ltot = LS[16383];
    const ia = new Float64Array(N + 1), ib = new Float64Array(N + 1);
    // target currents as steps after tPD, shaped by the 2nd-order rise and the fig. 21 dip
    const w = 3.36 / DS.trise;                                // critically damped: 10–90 % = 3.36 / ω
    const ofs = sp.offset * op.ifs;
    const lev = c => op.ifs * LS[c] / 16384;
    let cur = 0; const steps = [];
    for (const l of latches) { if (l.code !== cur) { steps.push({t: l.t + DS.tpd, a0: lev(cur), a1: lev(l.code), c0: cur, c1: l.code}); cur = l.code; } }
    const s2 = x => x <= 0 ? 0 : 1 - (1 + w * x) * Math.exp(-w * x);
    const dip = x => -0.06 * Math.exp(-Math.pow((x - 10e-9) / 2.5e-9, 2));      // fig. 21
    // power state from SLEEP and COMP2: 1 = awake
    const sl = (prog.events.filter(e => e.pin === 'SLEEP'));
    const tOff = DS.sleepOff * (cfg.comp2 / DS.comp2Ref), tOn = DS.sleepOn * (cfg.comp2 / DS.comp2Ref);
    const {vih} = thresholds(cfg.dvdd);
    const awake = new Float64Array(N + 1);
    { let a = 1, k = 0, state = 0; for (let i = 0; i <= N; i++) { while (k < sl.length && sl[k].t <= t[i]) { state = sl[k].v >= vih ? 1 : 0; k++; }
        a += state ? -dt / tOff : dt / tOn * 1.0; a = Math.max(0, Math.min(1, a)); awake[i] = a; } }
    // steps older than 60 ns have settled (to < 1e-9 of the step): fold them into a running base
    let base = lev(0), si = 0;
    for (let i = 0; i <= N; i++) {
      while (si < steps.length && t[i] - steps[si].t > 60e-9) { base += steps[si].a1 - steps[si].a0; si++; }
      let a = base;
      for (let s = si; s < steps.length && steps[s].t <= t[i]; s++) { const x = t[i] - steps[s].t, d = steps[s].a1 - steps[s].a0; a += d * (s2(x) + (x < 40e-9 ? dip(x) : 0)); }
      ia[i] = a; ib[i] = op.ifs * Ltot / 16384 - a;
    }
    // glitch impulse: binary bits that toggle (full 5 pV·s at the major carry), scaled with IOUTFS
    const q0 = DS.glitch * op.ifs / 20e-3, sg = 0.8e-9;
    for (const s of steps) {
      const tog = (s.c0 ^ s.c1) & 511; let m = 0; for (let k = 0; k < 9; k++) if (tog >> k & 1) m += (1 << k) / 511;
      if ((s.c0 >> 9) !== (s.c1 >> 9) && tog) m = Math.max(m, 1);
      const q = q0 * m * Math.sign(s.c1 - s.c0); if (!q) continue;
      const i0 = Math.max(0, Math.floor((s.t + 0.5e-9 - 4 * sg) / dt)), i1 = Math.min(N, Math.ceil((s.t + 0.5e-9 + 4 * sg) / dt));
      for (let i = i0; i <= i1; i++) { const g = q / (sg * Math.sqrt(2 * Math.PI)) * Math.exp(-0.5 * Math.pow((t[i] - s.t - 0.5e-9) / sg, 2)); ia[i] += g; ib[i] -= g; }
    }
    // noise (optional): white current noise, density from the datasheet
    if (opts.noise) { const r = rng(7), en = DS.noise.at2mA + (DS.noise.at20mA - DS.noise.at2mA) * (op.ifs - 2e-3) / 18e-3, s = en * Math.sqrt(1 / (2 * dt));
      for (let i = 0; i <= N; i++) { ia[i] += s * gauss(r); ib[i] += s * gauss(r); } }
    for (let i = 0; i <= N; i++) { ia[i] = (ia[i] + ofs) * awake[i]; ib[i] = ib[i] * awake[i]; }
    // output nodes: source with 100 kΩ, 5 pF + external C, load R to ground; compliance above +1.25 V
    function node(I, R, Cx) {
      const V = new Float64Array(N + 1), Iout = new Float64Array(N + 1), C = DS.cout + Cx, G = 1 / R + 1 / DS.rout; let v = 0;
      const head = Math.max(0.3, cfg.avdd - 0.2 - DS.compliance.max);
      for (let i = 0; i <= N; i++) {
        const h = v <= DS.compliance.max ? 1 : Math.max(0, 1 - Math.pow((v - DS.compliance.max) / head, 2));
        // implicit Euler on C dv/dt = I·h - v·G
        v = (v * C / dt + I[i] * h) / (C / dt + G); V[i] = v; Iout[i] = v / R;
      }
      return {V, I: Iout};
    }
    const A = node(ia, cfg.ra, cfg.cext), B = node(ib, cfg.rb, cfg.cext);
    const W = [];
    const vmax = Math.max(...A.V.slice(0, N + 1).filter((_, i) => i % 7 === 0)), vmaxB = Math.max(...B.V.slice(0, N + 1).filter((_, i) => i % 7 === 0));
    if (Math.max(vmax, vmaxB) > DS.compliance.max) W.push(`Напряжение на выходе до ${Math.max(vmax, vmaxB).toFixed(2)} В, выше допустимых 1,25 В (с. 7): ток проседает, уменьшите RLOAD или IOUTFS`);
    // supplies
    const acts = latches.map((l, i) => { let x = l.code ^ l.prev, n = 0; while (x) { n += x & 1; x >>= 1; } return n / 14; });
    const fclk = latches.length > 1 ? (latches.length - 1) / (latches[latches.length - 1].t - latches[0].t) : 0;
    const act = acts.length ? acts.reduce((s, x) => s + x, 0) / acts.length : 0;
    const idvdd = (cfg.dvdd / 3) * (fclk / 125e6) * (0.4e-3 + 5.6e-3 * act);   // ASSUMED from fig. 24
    const iav = DS.iavdd(op.ifs);
    return {t, ia: A.I, ib: B.I, va: A.V, vb: B.V, src: {ia, ib}, awake, op, latches, warn: warn.concat(), warnA: W, steps,
            supply: {iavdd: iav, isleep: DS.isleepMax, idvdd, fclk, act}};
  }
  return {DS, ASSUMED, part, thresholds, operating, compile, latch, simulate, parseN, parseT};
})();
if (typeof module !== 'undefined') module.exports = MS9714;
