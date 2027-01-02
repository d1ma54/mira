/* The page of the Power atlas. One page = one whole drawing of the schematic, the same place on the board, a few words. What the mouse is over lights up on
   both pictures and in KiCad, a click keeps it lit, a double click goes there on the board. Nothing else moves the pictures.
   D = {pages: [{k, tab, name, title, lead, how, facts, refs, nets}], tabs: [[key, name]], parts: {ref: [value, package, work, why, face, x, y, pages]}, nets: {net: [name, volts, where to measure, layers, main layer, area]}} */
const $ = (q, e = document) => e.querySelector(q), $$ = (q, e = document) => [...e.querySelectorAll(q)], KC = new URLSearchParams(location.search).has('kicad');
const esc = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`), mem = {get: k => { try { return localStorage.getItem('pw.' + k) } catch { return null } }, set: (k, v) => { try { localStorage.setItem('pw.' + k, v) } catch {} }};
const S = {page: -1, view: 'sch', mark: null, hov: null};
document.documentElement.classList.toggle('kc', KC);

/* ---- the pages ---- */
const keyOf = h => h ? (h.r ? 'r' + h.r : 'n' + h.n) : '';
function open(i, o = {}) {
  if (typeof i === 'string') i = D.pages.findIndex(p => p.k === i);
  if (i < 0 || i >= D.pages.length) return;
  const p = D.pages[i], fresh = i !== S.page; S.page = i;
  for (const e of $$('.pg,.pw')) e.hidden = e.dataset.k !== p.k;
  for (const b of $$('.tabs button')) b.setAttribute('aria-pressed', b.dataset.t === p.tab);
  const own = D.pages.filter(q => q.tab === p.tab), nav = $('.subs');
  nav.innerHTML = own.length > 1 ? own.map(q => `<button type="button" data-k="${q.k}" aria-pressed="${q.k === p.k}">${esc(q.name)}</button>`).join('') : '';
  $('.prev').disabled = i === 0; $('.next').disabled = i === D.pages.length - 1;
  $('.next').textContent = D.pages[i + 1] ? 'Дальше: ' + D.pages[i + 1].next : 'Это последняя страница'; $('.place').textContent = `${i + 1} из ${D.pages.length}`;
  document.body.classList.toggle('list', !!p.list); document.body.classList.toggle('many', own.length > 11); $('.q input').placeholder = own.length > 11 && innerWidth < 1100 ? 'Найти' : 'Найти: C107'; mem.set('page', p.k);
  if (fresh) { mark(o.mark || null, 1); scrollTo(0, 0) }
  view(); fit(); board('look'); if (p.list) setTimeout(whole);
}
/* the words of a page always stand there whole: first a little smaller, then their place grows; the same for both views, so nothing jumps */
function fit() {
  const box = $('.ft>.say'), w = $('.words.pw:not([hidden])'); box.style.height = ''; if (!w) return;
  document.body.classList.add('fit'); const H = box.clientHeight; let done = false;
  for (const [more, low] of [[0, .95], [22, .93], [44, .9], [66, .86]]) {
    box.style.height = H + more + 'px';
    for (let z = 1; z > low - .001 && !done; z -= .01) { w.style.setProperty('--z', z.toFixed(2)); done = box.scrollHeight <= box.clientHeight }
    if (done) break;
  }
  document.body.classList.remove('fit');
}
function view(v) {
  if (v) { S.view = v; mem.set('view', v) }
  document.body.dataset.view = S.view;
  for (const b of $$('.sw button')) b.setAttribute('aria-pressed', b.dataset.v === S.view);
}
const now = () => $(`.pg[data-k="${D.pages[S.page].k}"]`);

/* ---- light ---- */
function paint(cls, h) {
  for (const e of $$('.' + cls)) e.classList.remove(cls);
  if (!h) return;
  const q = h.r ? `[data-r~="${CSS.escape(h.r)}"]` : `[data-n="${CSS.escape(h.n)}"]`;
  for (const e of $$(q, now())) e.classList.add(cls);
}
function hover(h, from) {
  if (keyOf(h) === keyOf(S.hov)) return;
  S.hov = h; paint('hot', h); card(h || S.mark);
  if (from !== 'board') send({t: 'hover', parts: h?.r ? [h.r] : [], nets: h?.n ? [h.n] : [], pins: []});
}
function mark(h, quiet) {
  if (!quiet && keyOf(h) === keyOf(S.mark)) h = null;
  S.mark = h; const pg = now(); paint('sel', h); pg.classList.toggle('chosen', !!h && !!$('.sel', pg));
  if (h?.r) for (const n of pinsOf(h.r)) for (const e of $$(`.net[data-n="${CSS.escape(n)}"]`, pg)) e.classList.add('near');
  else for (const e of $$('.near')) e.classList.remove('near');
  if (!h) for (const e of $$('.near')) e.classList.remove('near');
  card(h); if (!quiet) board('');
}
const pinsOf = r => (D.pins[r] || []).map(i => D.names[i]).filter(n => n !== 'GND');

/* ---- words under the picture: of the page, or of what is lit ---- */
function card(h) {
  const box = $('.card'), p = D.pages[S.page]; document.body.classList.toggle('told', !!h);
  if (!h) { box.innerHTML = ''; return }
  if (h.r) {
    const [v, pack, what, why, face, , , on] = D.parts[h.r], more = on.filter(k => k !== p.k).map(k => D.pages.find(q => q.k === k)).filter(Boolean);
    box.innerHTML = `<h2>${esc(h.r)} <small>${esc([v, pack, face ? 'обратная сторона' : 'лицевая сторона'].filter(Boolean).join(' · '))}</small></h2><p>${esc(what)}</p>${why ? `<p class="why"><b>Почему такая:</b> ${esc(why)}</p>` : ''}${more.length ? `<p class="also">Ещё здесь: ${more.map(q => `<button type="button" data-k="${q.k}">${esc($(`.tabs [data-t="${q.tab}"]`).textContent)}, ${esc(q.name[0].toLowerCase() + q.name.slice(1))}</button>`).join('; ')}</p>` : ''}`;
  } else {
    const [name, volt, at, say] = D.nets[h.n] || [h.n]; box.innerHTML = `<h2>${esc(name)} <small>${esc([volt, h.n === name ? '' : 'в KiCad ' + h.n].filter(Boolean).join(' · '))}</small></h2>${say ? `<p>${esc(say)}</p>` : ''}${at ? `<p class="why"><b>Где измерить:</b> ${esc(at)}</p>` : ''}`;
  }
}

/* ---- the mouse ---- */
const over = e => { const g = e.target.closest?.('[data-r],[data-n]'); return !g || !g.closest('.pg') ? null : g.dataset.r ? {r: g.dataset.r.split(' ')[0]} : {n: g.dataset.n} };
document.addEventListener('pointerover', e => { if (e.pointerType === 'mouse' && e.target.closest('.pics')) hover(over(e)) });
document.addEventListener('pointerout', e => { if (!e.relatedTarget?.closest?.('.pics')) hover(null) });
document.addEventListener('click', e => {
  const b = e.target.closest('button'), g = e.target.closest('.pics'), to = e.target.closest('[data-to]');
  if (b) {
    if (b.dataset.t) { const k = D.pages.findIndex(p => p.tab === b.dataset.t); open(k) }
    else if (b.dataset.k) open(b.dataset.k);
    else if (b.dataset.v) view(b.dataset.v);
    else if (b.classList.contains('prev')) open(S.page - 1);
    else if (b.classList.contains('next')) open(S.page + 1);
    else if (b.dataset.part) find(b.dataset.part);
    return;
  }
  if (to) { open(to.dataset.to); return }
  if (g) mark(over(e));
});
document.addEventListener('dblclick', e => { const h = e.target.closest('.pics') && over(e); if (!h) return; S.mark = null; mark(h, 1); if (KC) board('centre'); else if (innerWidth < 1100) view('brd') });
document.addEventListener('keydown', e => { if (e.target.matches('input')) return; if (e.key === 'Escape') mark(null); if (e.key === 'ArrowRight') open(S.page + 1); if (e.key === 'ArrowLeft') open(S.page - 1) });

/* ---- search ---- */
function find(r) { const on = D.parts[r]?.[7] || [], k = on.includes(D.pages[S.page].k) ? D.pages[S.page].k : on[0]; if (k) { open(k); S.mark = null; mark({r}) } }
const Q = $('.q input'), L = $('.q ul');
Q.addEventListener('input', () => {
  const t = Q.value.trim().toLowerCase().replace(/ё/g, 'е'); if (t.length < 2) { L.hidden = true; return }
  const hit = s => s.toLowerCase().replace(/ё/g, 'е').includes(t), A = Object.entries(D.parts).filter(([r, p]) => hit(r) || t.length > 2 && hit(p[2])).sort((a, b) => hit(b[0]) - hit(a[0])).slice(0, 9).map(([r, p]) => `<li><button type="button" data-part="${r}"><b>${r}</b> ${esc(p[2].split('. ')[0])}</button></li>`);
  const G = D.pages.filter(p => hit(p.title)).slice(0, 3).map(p => `<li><button type="button" data-k="${p.k}"><b>Страница</b> ${esc(p.title)}</button></li>`);
  L.innerHTML = [...G, ...A].join('') || '<li class="no">Ничего не нашлось</li>'; L.hidden = false;
});
document.addEventListener('pointerdown', e => { if (!e.target.closest('.q')) L.hidden = true });
L.addEventListener('click', () => { L.hidden = true; Q.value = ''; Q.blur() });
Q.addEventListener('keydown', e => { if (e.key === 'Enter') $('button', L)?.click(); if (e.key === 'Escape') { L.hidden = true; Q.blur() } });

/* ---- the real board beside the panel (tools/kicad/atlas): what is open and lit here is lit there ---- */
let held, wait;
const send = m => { if (!KC) return; clearTimeout(wait); const go = () => { held = null; const t = JSON.stringify(m); window.kicad ? window.kicad.postMessage(t) : (window.kclog ||= []).push(m) }; if (m.t === 'show') { held = m; wait = setTimeout(go, 50) } else if (held) { const h = held; held = null; const t = JSON.stringify(h); window.kicad ? window.kicad.postMessage(t) : (window.kclog ||= []).push(h); go() } else go() };
function board(go) {
  if (!KC || S.page < 0) return;
  const p = D.pages[S.page], h = S.mark, nets = h?.n ? [h.n] : p.nets.filter(n => n !== 'GND'), refs = p.refs, main = nets.length ? D.nets[nets[0]]?.[5] : null, flat = nets.some(n => D.nets[n]?.[6]);
  const at = (h?.r ? [h.r] : refs).filter(r => r !== 'J101').map(r => [r, '', D.parts[r][5], D.parts[r][6]]), big = refs.filter(r => /^[UJLQ]/.test(r));
  send({t: 'show', only: false, thin: nets.length > 0, names: refs.length > 40 ? big : refs, body: refs, pins: [], nets, parts: h?.r ? [h.r] : [], layers: main ? D.layers : null, bare: false, top: main || 'F.Cu', clean: false, flat, go, at: go === 'look' ? at : [], goal: null, least: 16});
}
window.kc = {
  say(t) { const e = $('.msg'); e.textContent = t; e.hidden = !t; clearTimeout(this.w); if (t) this.w = setTimeout(() => e.hidden = true, 6000) },
  again() { board('') },
  pick(o) { const r = o.refs?.[0]; if (r && D.parts[r]) { if (!D.pages[S.page].refs.includes(r)) find(r); else mark({r}, 1) } else if (o.net && D.nets[o.net]) mark({n: o.net}, 1); else if (!o.refs?.length && !o.net) mark(null, 1) },
  over(x, y, r) {
    if (x === undefined) { if (S.from === 'board') { S.from = ''; hover(null, 'board') } return }
    let best = null, a = 1e9; for (const q of D.pages[S.page].refs) { const b = D.box[q]; if (x >= b[0] - r && x <= b[2] + r && y >= b[1] - r && y <= b[3] + r) { const s = (b[2] - b[0]) * (b[3] - b[1]); if (s < a) { a = s; best = q } } }
    S.from = 'board'; hover(best ? {r: best} : null, 'board');
  }};

view(KC ? 'sch' : mem.get('view') || 'sch'); open(Math.max(0, D.pages.findIndex(p => p.k === (location.hash.slice(1) || mem.get('page')))));
window.X = {D, S, open, mark, hover, view};
if (KC) setTimeout(() => send({t: 'ready'}), 0);
/* ---- the list: at first it ends with a whole line, and a note tells what stands below ---- */
const LIST = $('.all'), BELOW = $('.below');
function whole() {
  const room = LIST.parentNode.clientHeight - 40; if (room < 80) return;
  const top = LIST.getBoundingClientRect().top - LIST.scrollTop, ends = $$('.tb>div, .all h2', LIST).map(e => [e.getBoundingClientRect().top - top, e.getBoundingClientRect().bottom - top]), cut = y => ends.some(([a, b]) => a < y - 1 && b > y + 1);
  LIST.style.maxHeight = (Math.max(0, ...ends.map(e => e[1]).filter(y => y <= room && !cut(y))) || room) + 'px';
}
LIST.addEventListener('scroll', () => { BELOW.style.visibility = LIST.scrollTop + LIST.clientHeight > LIST.scrollHeight - 70 ? 'hidden' : '' });
addEventListener('resize', () => { whole(); fit() }); document.fonts?.ready.then(() => { whole(); fit() });
