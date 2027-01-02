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
  const cir = S.view === 'cir' && !!D.pages[S.page]?.cir; document.body.dataset.view = cir ? 'cir' : S.page >= 0 && $('.sw.two', now()) ? 'brd' : S.view === 'cir' ? 'sch' : S.view;
  for (const b of $$('.sw button')) b.setAttribute('aria-pressed', b.dataset.v === document.body.dataset.view);
  if (cir) C.show(); if (v) fit();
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
  if (from !== 'board') send({t: 'hover', parts: h?.r ? [h.r] : [], nets: h?.n ? [h.n] : [], with: h?.n ? partsOn([h.n]) : [], pins: []});
}
function mark(h, quiet) {
  if (!quiet && keyOf(h) === keyOf(S.mark)) h = null;
  S.mark = h; const pg = now(); paint('sel', h); pg.classList.toggle('chosen', !!h && !!$('.sel', pg));
  for (const e of $$('.near')) e.classList.remove('near');
  if (h?.r) for (const n of pinsOf(h.r)) for (const e of $$(`.net[data-n="${CSS.escape(n)}"]`, pg)) e.classList.add('near');
  if (h?.n) { const i = D.names.indexOf(h.n); for (const e of $$('[data-r]', pg)) if (e.dataset.r.split(' ').some(r => D.pins[r]?.includes(i))) e.classList.add('near') }   // a wire is seen with its parts
  card(h); if (!quiet) board('');
}
/* every part of the card that hangs on these wires. Ground goes to all of them: lit, they would hide it; the slot is the edge of the card itself, its contacts are seen */
const partsOn = nets => { const I = new Set(nets.filter(n => n !== 'GND').map(n => D.names.indexOf(n))); return Object.keys(D.pins).filter(r => r !== 'J101' && D.parts[r] && D.pins[r].some(i => I.has(i))) };
const pinsOf = r => (D.pins[r] || []).map(i => D.names[i]).filter(n => n !== 'GND');

/* ---- words under the picture: of the page, or of what is lit ---- */
function card(h) {
  const box = $('.card'), p = D.pages[S.page]; document.body.classList.toggle('told', !!h);
  if (!h) { box.innerHTML = ''; return }
  if (h.r) {
    const [v, pack, what, why, face, , , on] = D.parts[h.r], more = on.filter(k => k !== p.k).map(k => D.pages.find(q => q.k === k)).filter(Boolean);
    box.innerHTML = `<h2>${esc(h.r)} <small>${esc([v, pack, face ? 'обратная сторона' : 'лицевая сторона'].filter(Boolean).join(' · '))}</small></h2><p>${esc(what)}</p>${why ? `<p class="why"><b>Почему такая:</b> ${esc(why)}</p>` : ''}${more.length ? `<p class="also">Ещё здесь: ${more.map(q => `<button type="button" data-k="${q.k}">${esc($(`.tabs [data-t="${q.tab}"]`).textContent)}, ${esc(q.name[0].toLowerCase() + q.name.slice(1))}</button>`).join('; ')}</p>` : ''}`;
  } else {
    const [name, volt, at, say] = D.nets[h.n] || [h.n]; box.innerHTML = `<h2>${esc(name)} <small>${esc([volt, h.n === name ? '' : 'в KiCad ' + h.n].filter(Boolean).join(' · '))}</small></h2>${say ? `<p>${esc(say)}</p>` : ''}${at ? `<p class="why"><b>Где измерить:</b> ${esc(at)}</p>` : ''}${C.ends(h.n)}`;
  }
}

/* ---- «Цепь»: the real sheet, whole. The window opens at the place of the page; the wheel and a pull move it, a pointer never does ---- */
const C = {
  box: null, s: -1, x: 0, y: 0, k: 5, moved: 0, drag: null,                     // sheet, corner of the window in mm, pixels per mm
  READ: 4.8,                                                                    // at this size the small letters can be read
  show() {
    const p = D.pages[S.page], f = $('#cir'), pics = $('.pics', now()); if (f.parentNode !== pics) pics.append(f);
    this.p = p.cir; this.sheet(p.cir[0], 1); this.home();
  },
  sheet(i, quiet) {
    const main = $('#cir .main'); if (this.s !== i) { if (this.s >= 0) $('#store').append($('#sh' + this.s)); main.prepend($('#sh' + i)); this.s = i; const c = $('#sh' + i).cloneNode(true); c.removeAttribute('id'); for (const e of $$('.part', c)) { const q = $('.hit', e), t = /^[UQLJ]/.test(e.dataset.r) && q && document.createElementNS('http://www.w3.org/2000/svg', 'text'); if (t) { const b = ['x', 'y', 'width', 'height'].map(a => +q.getAttribute(a)); t.textContent = e.dataset.r; t.setAttribute('x', b[0] + b[2] / 2); t.setAttribute('y', b[1] + b[3] / 2); t.setAttribute('class', 'tiny') } for (const x of $$('text,.hit', e)) x.remove(); if (t) e.append(t) } for (const e of $$('.net text,.net .hit,g>text:not(.tiny),.knc', c)) if (!e.matches('.tiny')) e.remove(); $('#cir .map').replaceChildren(c) }
    $('#cir .shs').innerHTML = D.sheets.map((s, j) => `<button type="button" data-sh="${j}" aria-pressed="${j === i}"${this.p[0] === j || this.p[5].includes(j) ? ' class="has" title="Здесь есть детали этой страницы"' : ''}>${esc(s[0])}</button>`).join('');
    const R = new Set(this.p[3]), N = new Set(this.p[4]); for (const e of $$('#sh' + i + '>g, #cir .map>g>g')) e.classList.toggle('own', R.has(e.dataset.r) || N.has(e.dataset.n));
    $$('.cir .hot').forEach(e => e.classList.remove('hot')); if (!quiet) { i === this.p[0] ? this.home() : this.zoom('all'); if (S.mark) { const m = S.mark; S.mark = null; mark(m, 1) } }
  },
  size() { const r = $('#cir .main').getBoundingClientRect(); return [r.width || 1, r.height || 1] },
  home() {
    $('#cir').classList.add('calm');
    if (this.s !== this.p[0]) { this.sheet(this.p[0]); return }
    const M = 3, b = this.p[1], P = [b[0] - M, b[1] - M, b[2] + M, b[3] + M], w = P[2] - P[0], h = P[3] - P[1], f = $('#cir'); this.place = P;
    f.classList.remove('long'); let [W, H] = this.size(), k = Math.min(W / w, H / h);
    if (k < this.READ * .92) { f.classList.add('long'); [W, H] = this.size(); k = this.READ } else k = Math.min(k, 7.5);
    const g = this.p[2], put = (a, c, size, from, to) => to - from <= size ? (from + to - size) / 2 : Math.max(from, Math.min(to - size, (a + c - size) / 2));
    this.k = k; this.x = put(g[0], g[2], W / k, P[0], P[2]); this.y = put(g[1], g[3], H / k, P[1], P[3]); this.draw();
  },
  draw() {
    const [W, H] = this.size(), s = D.sheets[this.s], w = W / this.k, h = H / this.k; this.x = Math.max(-w / 2, Math.min(s[1] - w / 2, this.x)); this.y = Math.max(-h / 2, Math.min(s[2] - h / 2, this.y));
    $('#cir .main').setAttribute('viewBox', [this.x, this.y, w, h].map(v => v.toFixed(2)).join(' '));
    const P = this.place, cx = this.x + w / 2, cy = this.y + h / 2, near = this.s === this.p[0] && cx > P[0] && cx < P[2] && cy > P[1] && cy < P[3] && w < (P[2] - P[0]) * 1.1;
    $('#cir .over').setAttribute('viewBox', near ? `${P[0]} ${P[1]} ${P[2] - P[0]} ${P[3] - P[1]}` : `8 8 ${s[1] - 8} ${s[2] - 8}`);
    const sc = $('#cir .over').getScreenCTM()?.a || 2; $('#cir .map').style.setProperty('--t', (11 / sc).toFixed(2) + 'px'); this.ways(w, h);
    const r = $('#cir .win'); for (const [a, v] of [['x', this.x], ['y', this.y], ['width', w], ['height', h]]) r.setAttribute(a, v.toFixed(2));
  },
  lines(n) {                                                                    // straight pieces of a wire
    const K = this.s + n; if (!(this.L ??= {})[K]) { const e = $$('#sh' + this.s + '>.net').find(e => e.dataset.n === n), d = e && $('.thin', e)?.getAttribute('d') || ''; this.L[K] = d.split('M').slice(1).flatMap(m => { const p = m.split('L').map(q => q.trim().split(' ').map(Number)); return p.slice(1).map((q, i) => [...p[i], ...q]) }) }
    return this.L[K];
  },
  ways(w, h) {                                                                  // a bright wire that leaves the window says at the edge where it goes; a click on that goes there
    const X0 = this.x, Y0 = this.y, X1 = X0 + w, Y1 = Y0 + h, u = 1 / this.k, B = D.sheets[this.s][3], out = [], done = [], used = {l: [], r: [], t: [], b: []};
    const sides = {l: (x, y) => x < X0, r: (x, y) => x > X1, t: (x, y) => y < Y0, b: (x, y) => y > Y1};
    for (const n of S.mark?.n && D.to[S.mark.n] ? [...new Set([S.mark.n, ...this.p[4]])] : this.p[4]) for (const [a, b, c, d] of this.lines(n)) {
      const hit = []; if (b === d && b > Y0 && b < Y1) { if (Math.min(a, c) < X0 && Math.max(a, c) > X0) hit.push(['l', X0, b]); if (Math.max(a, c) > X1 && Math.min(a, c) < X1) hit.push(['r', X1, b]) }
      if (a === c && a > X0 && a < X1) { if (Math.min(b, d) < Y0 && Math.max(b, d) > Y0) hit.push(['t', a, Y0]); if (Math.max(b, d) > Y1 && Math.min(b, d) < Y1) hit.push(['b', a, Y1]) }
      for (const [s, x, y] of hit) {
        const mid = r => { const q = B[r][0]; return [(q[0] + q[2]) / 2, (q[1] + q[3]) / 2] }, all = [...new Set((D.to[n] || []).map(q => q[0]))].filter(r => B[r]), off = all.filter(r => B[r].every(q => q[2] < X0 || q[0] > X1 || q[3] < Y0 || q[1] > Y1)), R = (off.filter(r => sides[s](...mid(r))).length ? off.filter(r => sides[s](...mid(r))) : off).sort((p, q) => (/^[UQJL]/.test(q) - /^[UQJL]/.test(p)) || Math.hypot(mid(p)[0] - x, mid(p)[1] - y) - Math.hypot(mid(q)[0] - x, mid(q)[1] - y));
        const short = n.split('/').pop(), name = /^(Net-|unconnected)/.test(short) ? '' : short, t = name && (/^[+-]\d/.test(name) || !R.length) ? name : R.length ? (name && name.length < 9 ? name + ' · ' : '') + R[0] : name; if (!t) continue;
        const tw = (t.length * 7.2 + 12) * u, th = 18 * u, flat = s === 'l' || s === 'r', span = flat ? [y - th / 2, y + th / 2] : [x - tw / 2, x + tw / 2], lim = flat ? [Y0, Y1] : [X0, X1];
        if (span[0] < lim[0]) { span[1] += lim[0] - span[0]; span[0] = lim[0] } if (span[1] > lim[1]) { span[0] -= span[1] - lim[1]; span[1] = lim[1] }
        if (used[s].some(q => span[0] < q[1] && span[1] > q[0])) continue;
        const bx = s === 'l' ? X0 + 3 * u : s === 'r' ? X1 - tw - 3 * u : span[0], by = s === 't' ? Y0 + 3 * u : s === 'b' ? Y1 - th - 3 * u : span[0], tone = $$('#sh' + this.s + '>.net').find(e => e.dataset.n === n)?.getAttribute('class').match(/t-\w+/)?.[0] || '';
        const on = Object.keys(B).filter(r => B[r].some(q => q[0] < bx + tw && q[2] > bx && q[1] < by + th && q[3] > by)); if (on.some(r => this.p[3].includes(r)) || on.length && used[s].some(q => q[2] === t) || used[s].some(q => q[3] === n) || done.some(q => q[0] < bx + tw && q[2] > bx && q[1] < by + th && q[3] > by)) continue; used[s].push([...span, t, n]); done.push([bx, by, bx + tw, by + th]);   // never over a part of the page
        out.push(`<g class="wayto ${tone}" data-go="${esc(R[0] || '')}" data-n="${esc(n)}"><title>${esc(R.length ? 'Дальше к ' + R.slice(0, 6).join(', ') : name)}</title><rect x="${bx}" y="${by}" width="${tw}" height="${th}" rx="${4 * u}" style="stroke-width:${1.2 * u}"/><text x="${bx + tw / 2}" y="${by + th * .7}" text-anchor="middle" style="font-size:${11.5 * u}px">${esc(t)}</text></g>`);
      }
    }
    $('#cir .ways').innerHTML = out.join('');
  },
  to(x, y, k = this.k) { const [W, H] = this.size(); this.k = k; this.x = x - W / k / 2; this.y = y - H / k / 2; this.draw() },
  least() { const [W, H] = this.size(), s = D.sheets[this.s]; return Math.min(W / (s[1] - 8), H / (s[2] - 8)) },
  zoom(z, x, y) {
    if (z === 'home') return this.home();
    $('#cir').classList.remove('calm'); const s = D.sheets[this.s], [W, H] = this.size(); if (z === 'all') return this.to((s[1] + 8) / 2, (s[2] + 8) / 2, this.least());
    const q = typeof z === 'number' ? z : z === 'in' ? 1.4 : 1 / 1.4, k = Math.max(this.least(), Math.min(16, this.k * q)), fx = x ?? W / 2, fy = y ?? H / 2;
    this.x += fx / this.k - fx / k; this.y += fy / this.k - fy / k; this.k = k; this.draw();
  },
  seek(r) {                                                                     // a part that was asked for by name: the window goes there only when the part cannot be seen or read
    const i = D.sheets[this.s][3][r] ? this.s : D.sheets.findIndex(s => s[3][r]); if (i < 0) return; if (i !== this.s) { this.sheet(i, 1); paint('sel', S.mark) }
    const b = D.sheets[i][3][r][0], [W, H] = this.size(), ok = this.k >= this.READ * .8 && b[0] > this.x && b[2] < this.x + W / this.k && b[1] > this.y && b[3] < this.y + H / this.k; if (!ok) this.to((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, Math.max(this.k, this.READ));
  },
  hop(n, i) { const q = D.hop[n]?.[i]; if (!q) return; this.sheet(i, 1); S.mark = null; mark({n}, 1); this.to(q[0], q[1], Math.max(this.k, this.READ)) },
  dbl(h) { if (h.r) { const b = D.sheets[this.s][3][h.r]?.[0]; if (b) this.to((b[0] + b[2]) / 2, (b[1] + b[3]) / 2, Math.max(this.k, this.READ)); return } const L = Object.keys(D.hop[h.n] || {}).map(Number); if (L.length > 1) this.hop(h.n, L[(L.indexOf(this.s) + 1) % L.length]) },
  ends(n) {                                                                     // what a wire joins, and the other sheets it goes to
    if (document.body.dataset.view !== 'cir' || !D.to[n]) return ''; const E = D.to[n], few = E.slice(0, 14), other = Object.keys(D.hop[n] || {}).map(Number).filter(i => i !== this.s);
    return `<p class="also">Соединяет: ${few.map(([r, q]) => `<button type="button" data-at="${r}">${r}</button>.${esc(q)}`).join(', ')}${E.length > few.length ? ` и ещё ${E.length - few.length}` : ''}.${other.map(i => ` <button type="button" data-hop="${i}">На лист «${esc(D.sheets[i][0])}»</button>`).join('')}</p>`;
  }};
{
  const v = $('#cir .main'), o = $('#cir .over');
  v.addEventListener('wheel', e => { e.preventDefault(); const r = v.getBoundingClientRect(); C.zoom(Math.exp(-Math.max(-120, Math.min(120, e.deltaY * (e.deltaMode ? 30 : 1))) / 420), e.clientX - r.left, e.clientY - r.top) }, {passive: false});
  v.addEventListener('pointerdown', e => { if (e.button) return; C.moved = 0; C.drag = [e.clientX, e.clientY, C.x, C.y] });
  addEventListener('pointermove', e => { const d = C.drag; if (!d) return; const a = e.clientX - d[0], b = e.clientY - d[1]; if (!C.moved && Math.hypot(a, b) < 5) return; C.moved = 1; $('#cir').classList.remove('calm'); v.classList.add('pull'); C.x = d[2] - a / C.k; C.y = d[3] - b / C.k; C.draw() });
  addEventListener('pointerup', () => { C.drag = null; v.classList.remove('pull'); setTimeout(() => C.moved = 0, 0) });
  const slide = e => { const p = new DOMPoint(e.clientX, e.clientY).matrixTransform(o.getScreenCTM().inverse()); C.to(p.x, p.y) };
  o.addEventListener('pointerdown', e => { o.setPointerCapture(e.pointerId); slide(e) }); o.addEventListener('pointermove', e => { if (e.buttons & 1) slide(e) }); o.addEventListener('click', e => e.stopPropagation());
}

/* ---- the mouse ---- */
const over = e => { const g = e.target.closest?.('[data-r],[data-n]'); return !g || !g.closest('.pg') ? null : g.dataset.r ? {r: g.dataset.r.split(' ')[0]} : {n: g.dataset.n} };
document.addEventListener('pointerover', e => { if (e.pointerType === 'mouse' && e.target.closest('.pics')) hover(over(e)) });
document.addEventListener('pointerover', e => { const b = e.target.closest?.('.rf'); if (b && e.pointerType === 'mouse') { paint('hot', {r: b.dataset.at}); send({t: 'hover', parts: [b.dataset.at], nets: [], pins: []}) } });
document.addEventListener('pointerout', e => { if (e.target.closest?.('.rf')) { paint('hot', null); send({t: 'hover', parts: [], nets: [], pins: []}) } });
document.addEventListener('pointerout', e => { if (!e.relatedTarget?.closest?.('.pics')) hover(null) });
document.addEventListener('click', e => {
  const b = e.target.closest('button'), g = e.target.closest('.pics'), to = e.target.closest('[data-to]');
  if (b) {
    if (b.dataset.t) { const k = D.pages.findIndex(p => p.tab === b.dataset.t); open(k) }
    else if (b.dataset.k) open(b.dataset.k);
    else if (b.dataset.v) view(b.dataset.v);
    else if (b.classList.contains('prev')) open(S.page - 1);
    else if (b.classList.contains('next')) open(S.page + 1);
    else if (b.dataset.z) C.zoom(b.dataset.z);
    else if (b.dataset.sh) C.sheet(+b.dataset.sh);
    else if (b.dataset.at) { const again = S.mark?.r === b.dataset.at && b.closest('.wc'); S.mark = null; if (again) { mark(null); return } mark({r: b.dataset.at}); C.seek(b.dataset.at); if (b.closest('.wc')) card(null) }
    else if (b.dataset.hop) C.hop(S.mark?.n || S.hov?.n, +b.dataset.hop);
    else if (b.dataset.part) find(b.dataset.part);
    return;
  }
  if (to) { open(to.dataset.to); return }
  if (g) { if (C.moved) { C.moved = 0; return } const w = e.target.closest('.wayto'); if (w) { if (w.dataset.go) C.seek(w.dataset.go); return } mark(over(e)) }
});
document.addEventListener('dblclick', e => { if (e.target.closest('.wayto')) return; const h = e.target.closest('.pics') && over(e); if (!h) return; S.mark = null; mark(h, 1); if (KC) board('centre'); if (document.body.dataset.view === 'cir') C.dbl(h); else if (!KC && innerWidth < 1100) view('brd') });
document.addEventListener('keydown', e => { if (e.target.matches('input')) return; if (e.key === 'Escape') mark(null); if (e.key === 'ArrowRight') open(S.page + 1); if (e.key === 'ArrowLeft') open(S.page - 1) });

/* ---- search ---- */
function find(r) { const on = D.parts[r]?.[7] || [], k = on.includes(D.pages[S.page].k) ? D.pages[S.page].k : on[0]; if (k) { open(k); S.mark = null; mark({r}); if (document.body.dataset.view === 'cir') C.seek(r) } }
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
const FEED = ['+3V3_AON', '+24V'];                                             // they go to half the card: a part with wires of its own is shown without them
/* chosen: the part with its wires and their vias, or the wire; where a pad is lit its part is seen whole, on whatever page it is. Nothing chosen: the whole page */
function only(h) {
  const p = D.pages[S.page]; if (!h) return [p.nets.filter(n => n !== 'GND'), p.refs];
  if (h.n) return [[h.n], partsOn([h.n])];
  const own = pinsOf(h.r), less = own.filter(n => !FEED.includes(n)), nets = less.length ? less : own.length ? own : (D.pins[h.r] || []).map(i => D.names[i]); return [nets, [...new Set([h.r, ...partsOn(nets)])]];
}
function board(go) {
  if (!KC || S.page < 0) return;
  const h = S.mark, [nets, refs] = only(h), main = nets.length ? D.nets[nets[0]]?.[5] : null, flat = nets.some(n => D.nets[n]?.[6]);
  const at = (h?.r ? [h.r] : refs).filter(r => r !== 'J101').map(r => [r, '', D.parts[r][5], D.parts[r][6]]), big = refs.filter(r => /^[UJLQ]/.test(r));
  send({t: 'show', only: false, thin: nets.length > 0, names: refs.length > 40 && !h ? big : refs, body: refs, whole: !!h, fill: h ? nets : nets.filter(n => n !== '+3V3_AON' || nets.length < 2 || D.pages[S.page].tab === 'aon'),   /* whose copper is filled, nobody else's is seen. The standby supply lies under the whole card: its copper only where it is the matter */
         pins: [], nets, parts: h?.r ? [h.r] : [], layers: main ? D.layers : null, bare: false, top: main || 'F.Cu', clean: false, flat, go, at: go === 'look' ? at : [], goal: null, least: 16});
}
window.kc = {
  say(t) { const e = $('.msg'); e.textContent = t; e.hidden = !t; clearTimeout(this.w); if (t) this.w = setTimeout(() => e.hidden = true, 6000) },
  again() { board('') },
  /* a click on the board itself. KiCad has dropped all that was lit, so whatever was clicked the board is told again what to show. A part: that part; a track, a via,
     a contact of the slot: its wire; an empty place: the whole page; ground (it joins everything), a foreign thing: what was open stays */
  pick(o) {
    const r = o.refs?.[0], h = r && r !== 'J101' && D.parts[r] ? {r} : o.net && o.net !== 'GND' && D.names.includes(o.net) ? {n: o.net} : null;
    if (h?.r && !D.pages[S.page].refs.includes(r)) return find(r);
    if (h ? keyOf(h) !== keyOf(S.mark) : !r && !o.net && !o.same) mark(h); else board('');
  },
  touch(o) { this.pick(o) },
  over(x, y, r) {
    if (x === undefined) { if (S.from === 'board') { S.from = ''; hover(null, 'board') } return }
    let best = null, a = 1e9; for (const q of D.pages[S.page].refs) { const b = D.box[q]; if (x >= b[0] - r && x <= b[2] + r && y >= b[1] - r && y <= b[3] + r) { const s = (b[2] - b[0]) * (b[3] - b[1]); if (s < a) { a = s; best = q } } }
    S.from = 'board'; hover(best ? {r: best} : null, 'board');
  }};

view(KC ? 'sch' : mem.get('view') || 'sch'); open(Math.max(0, D.pages.findIndex(p => p.k === (location.hash.slice(1) || mem.get('page')))));
window.X = {D, S, open, mark, hover, view, board};
if (KC) setTimeout(() => send({t: 'ready'}), 0);
/* ---- the list: at first it ends with a whole line, and a note tells what stands below ---- */
const LIST = $('.all'), BELOW = $('.below');
function whole() {
  const room = LIST.parentNode.clientHeight - 40; if (room < 80) return;
  const top = LIST.getBoundingClientRect().top - LIST.scrollTop, ends = $$('.tb>div, .all h2', LIST).map(e => [e.getBoundingClientRect().top - top, e.getBoundingClientRect().bottom - top]), cut = y => ends.some(([a, b]) => a < y - 1 && b > y + 1);
  LIST.style.maxHeight = (Math.max(0, ...ends.map(e => e[1]).filter(y => y <= room && !cut(y))) || room) + 'px';
}
LIST.addEventListener('scroll', () => { BELOW.style.visibility = LIST.scrollTop + LIST.clientHeight > LIST.scrollHeight - 70 ? 'hidden' : '' });
addEventListener('resize', () => { whole(); fit(); if (document.body.dataset.view === 'cir') C.home() }); document.fonts?.ready.then(() => { whole(); fit() });
