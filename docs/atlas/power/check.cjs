/* node check.cjs power.html : the page is used the way a person does it: every page opens, the mouse lights both pictures, a click keeps the light and moves nothing, a double click goes to the place, the search finds.
   Prints what is wrong and ends with 1, or "ok". Needs playwright-core (NODE_PATH or ~/Projects/nova) and Chrome. */
let pw; try { pw = require('playwright-core') } catch { pw = require(require('os').homedir() + '/Projects/nova/node_modules/playwright-core') }
(async () => {
  const bad = [], say = s => bad.push(s), file = 'file://' + require('path').resolve(process.argv[2]), b = await pw.chromium.launch({executablePath: '/usr/bin/google-chrome', headless: true});
  for (const [mode, width, height] of [['kicad', 760, 850], ['page', 1500, 900]]) {
    const p = await b.newPage({viewport: {width, height}}); p.on('pageerror', e => say(`${mode}: error ${e.message}`)); p.on('console', m => m.type() === 'error' && say(`${mode}: console ${m.text()}`));
    await p.goto(file + (mode === 'kicad' ? '?kicad' : '')); await p.evaluate(() => document.fonts.ready);
    for (const q of await p.evaluate(() => X.D.pages.map(q => ({k: q.k, list: q.list})))) {
      await p.evaluate(k => X.open(k), q.k);
      const r = await p.evaluate(() => { const $ = q => document.querySelector(q), pg = $('.pg:not([hidden])'), shown = [...pg.querySelectorAll('figure')].filter(f => f.offsetWidth), box = e => e.getBoundingClientRect();
        return {wide: document.documentElement.scrollWidth - innerWidth, foot: box($('.ft')).bottom - innerHeight, title: pg.querySelector('h1').textContent, lines: Math.round(box(pg.querySelector('h1')).height / parseFloat(getComputedStyle(pg.querySelector('h1')).lineHeight)), pics: shown.map(f => Math.round(box(f).height)), svg: [...pg.querySelectorAll('svg')].length, tab: document.querySelectorAll('.tabs [aria-pressed=true]').length, tabs: [...document.querySelectorAll('.tabs button')].at(-1).getBoundingClientRect().right - box($('.tabs')).right,
          over: [...document.querySelectorAll('.words:not([hidden]),.facts:not([hidden]),.nav')].some(e => e.scrollWidth > e.clientWidth + 1)} });
      if (r.wide > 0) say(`${mode} ${q.k}: wider than the window by ${r.wide}`); if (r.foot > 1) say(`${mode} ${q.k}: the foot is cut off by ${Math.round(r.foot)}`); if (r.lines > 2) say(`${mode} ${q.k}: the title takes ${r.lines} lines`); if (r.tab !== 1) say(`${mode} ${q.k}: no open tab`); if (r.tabs > 1) say(`${mode}: tabs cut off by ${Math.round(r.tabs)}`); if (r.over) say(`${mode} ${q.k}: words run out of their place`);
      if (!q.list && (!r.pics.length || Math.min(...r.pics) < (mode === 'kicad' ? 330 : 380))) say(`${mode} ${q.k}: small picture ${r.pics}`);
    }
    // one page in detail: the mouse, the click, the double click
    for (const [k, part] of [['in1', 'Q101'], ['aon1', 'U103'], ['sup2', 'RN401'], ['arm2', 'U406'], ['tp', 'TP103']]) {
      await p.evaluate(k => { X.open(k); window.kclog = [] }, k); const views = mode === 'kicad' ? ['sch', 'brd'] : ['sch'];
      for (const v of views) {
        await p.evaluate(v => { X.view(v); window.kclog = [] }, v);
        const at = await p.evaluate(r => { const all = [...document.querySelectorAll(`.pg:not([hidden]) [data-r~="${r}"]`)].filter(e => e.getBoundingClientRect().width && e.closest('figure').offsetWidth), e = all.find(e => e.classList.contains('over')) || all[0]; if (!e) return null; const q = (e.querySelector('.hit') || e.querySelector('text') || e).getBoundingClientRect(); return [q.x + q.width / 2, q.y + q.height / 2] }, part);
        if (!at) { if (!(k === 'tp' && v === 'sch')) say(`${mode} ${k} ${v}: ${part} is not on the picture`); continue }
        await p.mouse.move(2, 2); await p.mouse.move(...at); const hot = await p.evaluate(r => ({n: document.querySelectorAll('.pg:not([hidden]) .hot').length, card: document.querySelector('.card h2')?.textContent || '', kc: (window.kclog || []).filter(m => m.t === 'hover' && m.parts[0] === r).length}), part);
        if (!hot.n || !hot.card.startsWith(part)) say(`${mode} ${k} ${v}: the mouse over ${part} lights ${hot.n} things, the card says «${hot.card}»`); if (mode === 'kicad' && !hot.kc) say(`${k} ${v}: KiCad is not told about the mouse over ${part}`);
        const still = await p.evaluate(() => { const q = () => JSON.stringify([...document.querySelectorAll('.pg:not([hidden]) svg')].map(e => { const b = e.getBoundingClientRect(); return [b.x, b.y, b.width, b.height].map(Math.round) })); const lit = q(); X.hover(null); const out = q(); return lit === out }); if (!still) say(`${mode} ${k} ${v}: the picture moves when ${part} lights up`); const before = await p.evaluate(() => X.S.page); await p.mouse.click(...at); await p.waitForTimeout(80); const one = await p.evaluate(() => ({page: X.S.page, sel: document.querySelectorAll('.pg:not([hidden]) .sel').length, go: (window.kclog || []).filter(m => m.t === 'show').map(m => m.go)}));
        if (one.page !== before) say(`${mode} ${k} ${v}: a click left the page`); if (!one.sel) say(`${mode} ${k} ${v}: a click does not keep ${part} lit`); if (one.go.includes('centre')) say(`${k} ${v}: one click already moves the board`);
        await p.mouse.click(...at); await p.waitForTimeout(80); if (await p.evaluate(() => document.querySelectorAll('.pg:not([hidden]) .sel').length)) say(`${mode} ${k} ${v}: the second click does not put the light out`);
        if (mode === 'kicad') { await p.waitForTimeout(500); await p.evaluate(() => { window.kclog = [] }); await p.mouse.dblclick(...at); await p.waitForTimeout(120); const two = await p.evaluate(() => ({go: kclog.filter(m => m.t === 'show').map(m => m.go), sel: document.querySelectorAll('.pg:not([hidden]) .sel').length})); if (!two.go.includes('centre') || !two.sel) say(`${k} ${v}: a double click on ${part} does not go there (${two.go})`); await p.evaluate(() => X.mark(null, 1)) }
      }
    }
    // search and the list
    await p.mouse.move(2, 2); await p.fill('.q input', 'c107'); await p.waitForTimeout(30); if (!await p.evaluate(() => document.querySelector('.q ul button b')?.textContent === 'C107')) say(`${mode}: the search does not find C107`);
    await p.press('.q input', 'Enter'); const f = await p.evaluate(() => ({on: X.D.parts.C107[7].includes(X.D.pages[X.S.page].k), card: document.querySelector('.card h2')?.textContent || ''})); if (!f.on || !f.card.startsWith('C107')) say(`${mode}: the search does not open the page of C107`);
    await p.evaluate(() => X.open('all')); const n = await p.evaluate(() => ({rows: document.querySelectorAll('.tb button').length, parts: Object.keys(X.D.parts).length, lost: Object.keys(X.D.parts).filter(r => !X.D.parts[r][7].length)})); if (n.rows !== n.parts) say(`${mode}: the list has ${n.rows} of ${n.parts} parts`); if (n.lost.length) say(`${mode}: on no page ${n.lost}`);
    await p.click('.tb button[data-part="R101"]'); if (!await p.evaluate(() => X.D.parts.R101[7].includes(X.D.pages[X.S.page].k))) say(`${mode}: the list does not open the page of R101`);
    await p.close();
  }
  await b.close(); console.log(bad.length ? bad.join('\n') : 'ok'); process.exit(bad.length ? 1 : 0);
})().catch(e => { console.log('FAIL', e.message); process.exit(1) });
