// Bento's Settings tab: one sheet over the deck list, opened from the toolbar's Settings link (__init__.py _settings).
// A side list of sections, each with a line on what it's set to now; one section shows at a time, so nothing scrolls.
// Ported from the approved mockup (anki-mockup/themes/look.js, menu C "Contents"). Deck icons aren't here yet.
// Python fits a custom accent and says how it reads (palette.shown), and checks every value (palette.options).

// what the goal box holds: empty is off (0), a whole 1-999 is the goal, anything else is null (left alone). Tested too
window.bentoGoal = s => { if (!String(s).trim()) return 0; const v = +s; return Number.isInteger(v) && v >= 1 && v <= 999 ? v : null; };

// what each section is set to now, for the side list. Pure, so tests/test_settings.js can check it
window.bentoSummary = function (id, gear, secs, cfg) {
  // Bento's words in the language picked (window.bentoWords, from helper/i18n.py); the English is the key and the fallback
  const bt = (s, v) => { s = (globalThis.bentoWords || {})[s] || s; return v ? s.replace(/\{(\w+)\}/g, (m, k) => k in v ? v[k] : m) : s; };
  gear = gear || {};
  const look = gear.look || {}, name = (list, k) => bentoColourName(k, ((Array.isArray(list) ? list : []).find(x => x[0] === k) || [])[1]);
  if (id === 'look') return [name(gear.palettes, look.palette) || bt('Sumi'), look.accent === 'custom' ? bt('Your own colour') : name(gear.accents, look.accent) || bt('Brass'),
    { system: bt('System'), light: bt('Light'), dark: bt('Dark') }[look.theme] || bt('System')].join(' · ');
  if (id === 'text') return `${{ mincho: bt('Mincho'), system: bt('System') }[look.font] || 'Murecho'} · ${look.card_size || 100}%`;
  if (id === 'decks') {
    let r = []; try { r = (secs.rows() || []).map(x => x[3]); } catch (e) {}
    if (cfg && 'jlpt' in cfg) r.push(cfg.jlpt === 'on');  // Bento Helper's rows, same as the Deck list group
    if (cfg && 'nextbest' in cfg) r.push(cfg.nextbest !== 'off');
    if (cfg && 'leeches' in cfg) r.push(cfg.leeches !== 'off');
    return bt('{n} of {total} shown', { n: r.filter(Boolean).length, total: r.length });
  }
  if (id === 'reviews') return [look.goal > 0 ? bt('{n} a day', { n: look.goal }) : bt('No goal'), cfg && cfg.lookup && (cfg.lookup === 'off' ? bt('lookup off') : bt('lookup on')),
    look.timer === 'off' && bt('no timer')].filter(Boolean).join(' · ');
  const m = Array.isArray(gear.mods) ? gear.mods : [];
  return bt('{n} of {total} on', { n: m.filter(x => x[2]).length, total: m.length });
};

// a colour theme's or accent's name in the language picked; Python's label (palette.py) when it isn't one of these
window.bentoColourName = function (k, label) {
  // Bento's words in the language picked (window.bentoWords, from helper/i18n.py); the English is the key and the fallback
  const bt = (s, v) => { s = (globalThis.bentoWords || {})[s] || s; return v ? s.replace(/\{(\w+)\}/g, (m, k) => k in v ? v[k] : m) : s; };
  return { sumi: bt('Sumi'), washi: bt('Washi'), slate: bt('Slate'), matcha: bt('Matcha'), sakura: bt('Sakura'), fuji: bt('Fuji'),
    brass: bt('Brass'), ash: bt('Ash'), clay: bt('Clay'), wisteria: bt('Wisteria'), indigo: bt('Indigo'), sage: bt('Sage') }[k] || label;
};

addEventListener('DOMContentLoaded', () => {
  const root = document.documentElement, G = window.bentoGear;
  if (!G || !G.look) return;
  // Bento's words in the language picked (window.bentoWords, from helper/i18n.py); the English is the key and the fallback
  const bt = (s, v) => { s = (globalThis.bentoWords || {})[s] || s; return v ? s.replace(/\{(\w+)\}/g, (m, k) => k in v ? v[k] : m) : s; };
  const SECTIONS = [['look', bt('Look')], ['text', bt('Text')], ['decks', bt('Deck list')], ['reviews', bt('Reviews')], ['addons', bt('Add-ons')]];
  const HINTS = { sumi: bt('Plain ink and grey.'), washi: bt('Warm paper and brown ink.'), slate: bt('Cool blue-grey.'), matcha: bt('A soft tea green.'),
    sakura: bt('A soft blossom pink.'), fuji: bt('Wisteria. A lilac grey.') };
  const sheet = document.createElement('main');
  sheet.id = 'bento-settings'; sheet.hidden = true; sheet.setAttribute('aria-label', bt('Settings'));
  document.body.appendChild(sheet);
  let here = 'look', pop = false, hsv = [40, .75, .9], fit = null, night = root.classList.contains('night-mode');
  const mode = () => root.classList.contains('night-mode') ? 'dark' : 'light';

  // one message in flight; picks made meanwhile are merged and sent next, so a picker drag can't pile up writes
  let busy = false, next = null;
  function send(d) {
    if (busy) { const m = next && next.mods; next = Object.assign(next || {}, d); if (m && d.mods) next.mods = Object.assign(m, d.mods); return; }
    busy = true;
    pycmd('bento:set:' + JSON.stringify(d), r => {
      busy = false;
      if (r && r.acc) { fit = r; if (pop) paint(); }
      if (next) { const n = next; next = null; send(n); }
    });
  }

  function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text) e.textContent = text; return e; }
  function btn(text, on, click) {
    const b = el('button', '', text);
    b.type = 'button'; b.setAttribute('aria-pressed', String(on));
    b.onclick = e => { if (e.detail) b.blur(); Promise.resolve(click()).then(redraw, redraw); };
    return b;
  }
  function group(id, rows, foot, into) {
    const g = el('section', 'ah-group');
    g.id = 'bs-' + id; g.hidden = id !== here;
    rows.forEach(r => g.appendChild(r));
    if (foot) g.appendChild(el('p', 'ah-pref-hint ah-foot', foot));
    into.appendChild(g);
  }
  function choice(p, val, pick) {
    const row = el('div', 'ah-pref bs-line'), seg = el('div', 'ah-seg'), label = el('div', 'ah-pref-label', p.label);
    label.id = 'bs-pref-' + p.k;
    seg.setAttribute('role', 'group'); seg.setAttribute('aria-labelledby', label.id);
    p.opts.forEach(o => { const b = seg.appendChild(btn(o[1], val === o[0], () => pick(o[0]))); b.dataset.v = o[0]; });
    row.dataset.k = p.k;
    row.append(label, seg, el('div', 'ah-pref-hint', (p.hint || {})[val] || ''));
    return row;
  }
  function toggle(name, say, on, words, flip, k) {
    const row = el('div', 'ah-pref ah-flip'), text = el('div');
    text.appendChild(el('div', 'ah-flip-name', name));
    if (say) text.appendChild(el('div', 'ah-pref-hint', say));
    row.appendChild(text);
    // a pair (Shown | Hidden), like every other row: one lone button didn't say if it was the state or the action
    const seg = el('div', 'ah-seg');
    seg.setAttribute('role', 'group'); seg.setAttribute('aria-label', name);
    words.forEach((w, i) => { const b = seg.appendChild(btn(w, on === !i, () => on === !i || flip(!i))); b.dataset.v = i ? 'off' : 'on'; });
    row.appendChild(seg);
    if (k) row.dataset.k = k;
    return row;
  }
  // the daily goal: Off, or a number of reviews typed in (1 to 999). The Today tile shows it once Settings shuts
  function goal() {
    const row = el('div', 'ah-pref bs-line'), seg = el('div', 'ah-seg'), label = el('div', 'ah-pref-label', bt('Daily goal')), g = G.look.goal;
    label.id = 'bs-pref-goal'; row.dataset.k = 'goal';
    seg.setAttribute('role', 'group'); seg.setAttribute('aria-labelledby', label.id);
    seg.appendChild(btn(bt('Off'), !g, () => look('goal', 0))).dataset.v = 'off';
    const n = seg.appendChild(el('input', 'bs-goal'));
    Object.assign(n, { type: 'number', min: 1, max: 999, placeholder: '150', value: g || '' });
    n.setAttribute('aria-label', bt('Reviews a day')); n.classList.toggle('on', !!g); n.dataset.v = 'n';
    const said = v => v ? bt('{n} reviews a day, on the Today tile.', { n: v }) : bt('Type how many reviews a day.');
    const hint = el('div', 'ah-pref-hint', said(g));
    // empty turns it off; a half-typed or too-big number waits, and leaving the box puts back what's saved
    n.oninput = () => { const v = n.validity.badInput ? null : bentoGoal(n.value);
      if (v === null) { hint.textContent = bt('A whole number from 1 to 999.'); return; }
      hint.textContent = said(v);
      if (v === G.look.goal) return;
      G.look.goal = v; send({ goal: v }); n.classList.toggle('on', !!v); seg.firstChild.setAttribute('aria-pressed', String(!v)); summaries(); };
    n.onchange = () => { n.value = G.look.goal || ''; hint.textContent = said(G.look.goal); };
    row.append(label, seg, hint);
    return row;
  }
  function look(k, v) { G.look[k] = v; send({ [k]: v }); }
  // Bento Helper's own settings (window.ahCfg): saved by it, applied when a page next opens
  function ah(k, v) { window.ahCfg[k] = v; pycmd('ah:cfg:' + JSON.stringify({ [k]: v })); }
  // a redraw swaps every button, so put focus back on the same one
  function redraw() {
    const f = document.activeElement, k = f && f.closest('[data-k]') && f.closest('[data-k]').dataset.k, v = f && f.dataset.v;
    if (!sheet.hidden) draw();
    if (k) (sheet.querySelector(`[data-k="${k}"] [data-v="${v}"]`) || sheet.querySelector(`[data-k="${k}"] button`) || { focus() {} }).focus();
  }

  // ---------- your own colour: a picker hung under its swatch ----------
  const hsv2hex = ([h, s, v]) => '#' + [5, 3, 1].map(n => { const k = (n + h / 60) % 6;
    return Math.round((v - v * s * Math.max(0, Math.min(k, 4 - k, 1))) * 255).toString(16).padStart(2, '0'); }).join('');
  function hex2hsv(x) {
    const [r, g, b] = [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16) / 255), mx = Math.max(r, g, b), d = mx - Math.min(r, g, b);
    const h = !d ? hsv[0] : mx === r ? 60 * (((g - b) / d) % 6) : mx === g ? 60 * ((b - r) / d + 2) : 60 * ((r - g) / d + 4);
    return [(h + 360) % 360, mx ? d / mx : 0, mx];
  }
  const accName = k => bentoColourName(k, (G.accents.find(a => a[0] === k) || [, ''])[1]);
  function accentHint() {
    if (G.look.accent !== 'custom') return accName(G.look.accent);
    if (!fit) return bt('Your own colour.');
    return fit.acc === G.look.custom ? bt('Your own colour. It reads fine on this page as it is.')
      : mode() === 'dark' ? bt('Your own colour, lightened a touch so it reads on this page.') : bt('Your own colour, darkened a touch so it reads on this page.');
  }
  let paint = () => {};
  function picker() {
    const p = el('div', 'bs-pop');
    p.setAttribute('role', 'dialog'); p.setAttribute('aria-label', bt('Your own colour'));
    p.innerHTML = `<div class="bs-sv" tabindex="0" role="slider" aria-label="${bt('Shade. Arrow keys move it.')}"><i></i></div>
      <input class="bs-hue" type="range" min="0" max="359" aria-label="${bt('Colour')}">
      <label class="bs-hexrow">${bt('Hex')} <input class="bs-hex" spellcheck="false" maxlength="7" aria-label="${bt('Hex code')}"></label>
      <div class="bs-pair"><span><b class="raw"></b>${bt('Picked')}</span><span><b class="used"></b>${bt('On this page')}</span></div>
      <p class="bs-note" aria-live="polite"></p><div class="bs-done"><button type="button">${bt('Done')}</button></div>`;
    const sv = p.querySelector('.bs-sv'), hue = p.querySelector('.bs-hue'), hx = p.querySelector('.bs-hex');
    paint = () => {
      const raw = hsv2hex(hsv), used = fit && G.look.accent === 'custom' ? fit.acc : raw;
      sv.style.setProperty('--h', hsv[0]); sv.style.setProperty('--x', hsv[1]); sv.style.setProperty('--y', 1 - hsv[2]);
      sv.setAttribute('aria-valuetext', raw); hue.value = Math.round(hsv[0]); hue.style.setProperty('--now', hsv2hex([hsv[0], 1, 1]));
      if (document.activeElement !== hx) hx.value = raw;
      p.querySelector('.raw').style.background = raw; p.querySelector('.used').style.background = used;
      p.querySelector('.bs-note').textContent = !fit || G.look.accent !== 'custom' ? '' : used === raw ? bt('{hex}, {ratio}:1. Reads fine as it is.', { hex: raw, ratio: fit.ratio.toFixed(1) })
        : bt('Shown as {hex} here, {ratio}:1, so text in it stays easy to read.', { hex: used, ratio: fit.ratio.toFixed(1) });
      const own = sheet.querySelector('.bs-own');
      sheet.querySelectorAll('.ah-swatches > button, .bs-own').forEach(b => b.setAttribute('aria-pressed', String(b === own && G.look.accent === 'custom')));
      own.style.setProperty('--own', used);
      sheet.querySelector('[data-k="accent"] > .ah-pref-hint').textContent = accentHint();
      summaries();
    };
    const pickNow = () => { G.look.custom = hsv2hex(hsv); G.look.accent = 'custom'; send({ accent: 'custom', custom: G.look.custom }); paint(); };
    const at = e => { const r = sv.getBoundingClientRect();
      hsv[1] = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); hsv[2] = 1 - Math.min(1, Math.max(0, (e.clientY - r.top) / r.height)); pickNow(); };
    sv.onpointerdown = e => { sv.setPointerCapture(e.pointerId); at(e); sv.onpointermove = at; };
    sv.onpointerup = () => { sv.onpointermove = null; };
    sv.onkeydown = e => { const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1] }[e.key]; if (!d) return;
      e.preventDefault(); const st = e.shiftKey ? .1 : .02;
      hsv[1] = Math.min(1, Math.max(0, hsv[1] + d[0] * st)); hsv[2] = Math.min(1, Math.max(0, hsv[2] + d[1] * st)); pickNow(); };
    hue.oninput = () => { hsv[0] = +hue.value; pickNow(); };
    hx.oninput = () => { let v = hx.value.trim(); if (!v.startsWith('#')) v = '#' + v;
      if (/^#[0-9a-f]{6}$/i.test(v)) { hsv = hex2hsv(v.toLowerCase()); pickNow(); } };
    hx.onblur = () => paint();
    p.querySelector('.bs-done button').onclick = () => closePicker(true);
    setTimeout(paint);
    return p;
  }
  function closePicker(focus) { if (!pop) return; pop = false; paint = () => {}; draw(); if (focus) sheet.querySelector('.bs-own').focus(); }

  // ---------- the sheet ----------
  function summaries() { sheet.querySelectorAll('.bs-nav small').forEach(s => { s.textContent = bentoSummary(s.parentNode.dataset.s, G, window.sumiSecs, window.ahCfg); }); }
  // swap the section in place (no rebuild), so the new one can ease in; the picker, if open, shuts
  function go(id) {
    if (id === here) return;
    const was = pop; here = id; pop = false; paint = () => {};
    if (was) return draw(), sheet.querySelector(`[data-s="${id}"]`).focus();
    sheet.querySelectorAll('.bs-nav button').forEach(b => b.toggleAttribute('aria-current', b.dataset.s === id));
    sheet.querySelectorAll('.ah-group').forEach(g => {
      const on = g.id === 'bs-' + id; g.hidden = !on;
      g.classList.remove('bs-in'); if (on) { void g.offsetWidth; g.classList.add('bs-in'); }
    });
    sheet.querySelector(`[data-s="${id}"]`).focus();
  }
  function draw() {
    const m = mode(), shown = [bt('Shown'), bt('Hidden')], secs = window.sumiSecs, cfg = window.ahCfg;
    // the box itself stays: a new one would replay its slide-in on every click, and the whole panel twitches
    const box = sheet.querySelector('.bs-wrap') || sheet.appendChild(el('div', 'bs-wrap'));
    box.innerHTML = `<div class="bs-top"><h1>${bt('Settings')}</h1><button type="button" class="bs-close">${bt('Close')}</button></div><p class="bs-lede">${bt('Everything Bento does, in one place. Changes save as you go.')}</p>
      <div class="bs-body"><nav class="bs-nav" aria-label="${bt('Sections')}"></nav><div class="bs-main"></div></div>`;
    const nav = sheet.querySelector('.bs-nav'), main = sheet.querySelector('.bs-main');
    sheet.querySelector('.bs-close').onclick = () => settings(false);
    SECTIONS.forEach(([id, name]) => { const b = nav.appendChild(el('button', '', name)); b.type = 'button'; b.dataset.s = id;
      b.appendChild(el('small'));
      if (id === here) b.setAttribute('aria-current', 'true');
      b.onclick = () => go(id); });
    summaries();

    // look: light or dark, the colour theme, the accent, motion. (Bento's language is Anki's own: Preferences > Language)
    const lightDark = choice({ k: 'theme', label: bt('Light or dark'), opts: [['system', bt('System')], ['light', bt('Light')], ['dark', bt('Dark')]],
      hint: { system: bt('Follows Windows.'), light: bt('Always light.'), dark: bt('Always dark.') } }, G.look.theme, v => look('theme', v));
    const th = el('div', 'ah-pref'), tiles = el('div', 'bs-themes');
    th.dataset.k = 'palette'; tiles.setAttribute('role', 'group'); tiles.setAttribute('aria-label', bt('Colour theme'));
    G.palettes.forEach(([k, name, c, hue]) => {
      const t = c[m], b = tiles.appendChild(btn('', k === G.look.palette, () => look('palette', k)));
      b.dataset.v = k; b.innerHTML = `<span class="tp" style="background:${t.page};color:${t.ink}">Aa<i style="background:${hue || t.soft}"></i></span>${bentoColourName(k, name)}`;
    });
    th.append(el('div', 'ah-pref-label', bt('Colour theme')), tiles, el('div', 'ah-pref-hint', HINTS[G.look.palette] || ''));

    const ac = el('div', 'ah-pref'), sw = el('div', 'ah-swatches');
    ac.dataset.k = 'accent'; sw.setAttribute('role', 'group'); sw.setAttribute('aria-label', bt('Accent'));
    G.accents.forEach(([k, label, c]) => { label = bentoColourName(k, label); const b = sw.appendChild(btn('', k === G.look.accent, () => look('accent', k)));
      b.dataset.v = k; b.title = label; b.setAttribute('aria-label', label); b.style.background = c[m]; });
    const wrap = sw.appendChild(el('span', 'bs-ownwrap')), own = wrap.appendChild(el('button', 'bs-own'));
    own.type = 'button'; own.dataset.v = 'custom'; own.setAttribute('aria-pressed', String(G.look.accent === 'custom'));
    own.setAttribute('aria-label', bt('Your own colour')); own.setAttribute('aria-expanded', String(pop)); own.title = bt('Your own colour');
    if (fit && G.look.accent === 'custom') own.style.setProperty('--own', fit.acc);
    own.onclick = () => { if (pop) return closePicker(true);
      const now = getComputedStyle(root).getPropertyValue('--acc').trim();
      hsv = hex2hsv(G.look.custom || (/^#[0-9a-f]{6}$/i.test(now) ? now.toLowerCase() : '#cdb07a')); pop = true;
      if (G.look.custom) { G.look.accent = 'custom'; send({ accent: 'custom' }); }
      draw(); sheet.querySelector('.bs-sv').focus(); };
    if (pop) wrap.appendChild(picker());
    ac.append(el('div', 'ah-pref-label', bt('Accent')), sw, el('div', 'ah-pref-hint', accentHint()));
    const motion = choice({ k: 'motion', label: bt('Motion'), opts: [['on', bt('On')], ['reduced', bt('Reduced')]],
      hint: { on: bt('Soft fades between screens.'), reduced: bt('No fades. Pages just appear.') } }, G.look.motion, v => {
      root.toggleAttribute('data-still', v === 'reduced'); if (v === 'on') root.dataset.played = '';  // motion back on: glides return, but the page's entrance doesn't replay (sumi.css)
      look('motion', v); });
    const browse = choice({ k: 'browse', label: bt('Browse sidebar'), opts: [['trim', bt('Trim')], ['full', bt('Full')]],
      hint: { trim: bt('Hides Flags, Card State and Note Types in the Browse window.'), full: bt('Shows every group Anki has, Flags and Note Types too.') } },
    G.look.browse || 'trim', v => look('browse', v));
    group('look', [lightDark, th, ac, motion, browse], '', main);

    // text: the font everywhere, and how big a card's text shows on the review screen
    const font = choice({ k: 'font', label: bt('Font'), opts: [['murecho', 'Murecho'], ['mincho', bt('Mincho')], ['system', bt('System')]],
      hint: { murecho: bt('Rounded and plain. Bento’s own.'), mincho: bt('A brush-edged serif, like a printed book.'), system: bt('The one Windows uses.') } },
    G.look.font, v => look('font', v));
    const size = choice({ k: 'card_size', label: bt('Card text size'), opts: [80, 90, 100, 110, 120, 130].map(n => [n, n + '%']),
      hint: { 100: bt('The card’s own size.') } }, G.look.card_size, v => look('card_size', v));
    size.lastChild.textContent = G.look.card_size === 100 ? bt('The card’s own size.') : bt('{n}% of the card’s own size. Shows when the next card opens.', { n: G.look.card_size });
    group('text', [font, size], '', main);

    // deck list: ridge.js's own sections, and the JLPT tile on a Japanese deck's page (Bento Helper)
    const rows = (secs ? secs.rows() : []).map(r => toggle(r[1], r[0] === 'chart' ? bt('The heatmap or Momentum chart, over the deck list.') : r[2], r[3], shown,
      v => secs.set(r[0], v), r[0]));
    if (cfg && 'jlpt' in cfg) rows.push(toggle(bt('JLPT levels'), bt('How many words of each JLPT level you know, on a Japanese deck’s page.'),
      cfg.jlpt === 'on', shown, v => ah('jlpt', v ? 'on' : 'off'), 'jlpt'));
    if (cfg && 'nextbest' in cfg) rows.push(toggle(bt('Next best'), bt('New cards with just one new word, and a Study button to learn them first, on a deck’s page.'),
      cfg.nextbest !== 'off', shown, v => ah('nextbest', v ? 'on' : 'off'), 'nextbest'));
    if (cfg && 'leeches' in cfg) rows.push(toggle(bt('Leeches'), bt('Cards you keep missing, the words you mix them up with, and ways to fix them, on a Japanese deck’s page.'),
      cfg.leeches !== 'off', shown, v => ah('leeches', v ? 'on' : 'off'), 'leeches'));
    group('decks', rows.length ? rows : [el('div', 'ah-pref-hint', bt('Nothing to show or hide yet. Turn on Bento Helper to add more here.'))], '', main);

    // reviews: the two buttons, and word lookup on the answer side when Bento Helper is on
    const bar = el('div', 'ah-rbar');
    bar.setAttribute('aria-hidden', 'true');
    // the buttons as they run now: a PassFail (Bento's, or the user's own) names them Fail and Pass, else Anki's Again and Good
    const [no, yes] = G.passfail ? [bt('Fail'), bt('Pass')] : [bt('Again'), bt('Good')];
    bar.innerHTML = `<span data-ease="1"><em>${no}</em></span><span data-ease="3"><em>${yes}</em></span>`;
    const rv = el('div', 'ah-pref'); rv.append(el('div', 'ah-pref-label', bt('Review buttons')), bar,
      el('div', 'ah-pref-hint', bt('{no} and {yes}, nothing else. Hard and Easy make it too easy to wreck a deck.', { no, yes })));
    const reading = [];
    if (cfg) reading.push(choice({ k: 'lookup', label: bt('Word lookup'), opts: [['on', bt('On')], ['off', bt('Off')]],
      hint: { on: bt('Tap a word on the answer side to look it up.'), off: bt('Words on the answer side stay plain.') } },
    cfg.lookup === 'off' ? 'off' : 'on', v => ah('lookup', v)));
    if (cfg && 'furigana' in cfg) reading.push(choice({ k: 'furigana', label: bt('Furigana'), opts: [['off', bt('Off')], ['smart', bt('Smart')], ['all', bt('All')]],
      hint: { off: bt('No readings.'), smart: bt('Readings only over kanji you don’t know yet.'), all: bt('Readings over every kanji.') } },
    cfg.furigana, v => ah('furigana', v)));
    const timer = choice({ k: 'timer', label: bt('Answer timer'), opts: [['on', bt('On')], ['off', bt('Off')]],
      hint: { on: bt('Shows when the deck’s options turn it on.'), off: bt('No timer while you review.') } }, G.look.timer, v => look('timer', v));
    group('reviews', [rv, goal(), timer, ...reading], '', main);

    group('addons', G.mods.map(x => {
      const row = toggle(x[1], '', x[2], [bt('On'), bt('Off')], v => { x[2] = v; x[3] = false; send({ mods: { [x[0]]: v } }); }, x[0]);
      if (x[3]) {  // on and loaded, with settings of its own: they open in Anki's window, no JSON to edit by hand
        // their own windows are raw next to Bento's, and the defaults are fine: say so on the button
        const b = btn(bt('Advanced'), false, () => { pycmd('bento:modcfg:' + x[0]); });
        b.removeAttribute('aria-pressed'); b.setAttribute('aria-label', bt('{name} advanced settings', { name: x[1] }));
        row.insertBefore(b, row.lastChild);
      }
      return row;
    }),
      bt('Changes here need an Anki restart. The defaults work fine, but Advanced is there if you want to fiddle.'), main);
  }

  function settings(on) {
    if (on === undefined) on = sheet.hidden;
    if (on === !sheet.hidden) return;
    pop = false; paint = () => {};
    if (on) { here = 'look'; draw(); send({}); }  // an empty set just asks how the accent shows (fit)
    sheet.hidden = !on;
    document.body.classList.toggle('in-settings', on);
    pycmd('bento:settings:' + (on ? 'on' : 'off'));
    if (on) sheet.querySelector('[data-s="look"]').focus();
  }
  window.bentoSettings = settings;

  // a click on the blurred deck list shuts the popup (with the colour picker open, it only shuts the picker)
  // (only a click that also started there: a drag out of the panel, like selecting text, doesn't count)
  let down = null;
  sheet.addEventListener('pointerdown', e => { down = e.target; });
  sheet.addEventListener('click', e => { if (e.target === sheet && down === sheet && !pop) settings(false); });
  document.addEventListener('click', e => { if (pop && !e.target.closest('.bs-ownwrap')) closePicker(false); });
  addEventListener('keydown', e => {
    if (sheet.hidden) return;
    if (e.key === 'Tab') return keepIn(e);
    if (e.key !== 'Escape') return;
    e.stopPropagation();
    pop ? closePicker(true) : settings(false);
  }, true);
  // Tab goes round the popup and never reaches the deck list behind it
  function keepIn(e) {
    const f = [...sheet.querySelectorAll('button, input, [tabindex]:not([tabindex="-1"])')].filter(x => !x.disabled && x.offsetParent);
    if (!f.length) return;
    const a = f[0], z = f[f.length - 1], at = document.activeElement;
    if (!sheet.contains(at) || at === (e.shiftKey ? a : z)) { e.preventDefault(); (e.shiftKey ? z : a).focus(); }
  }
  // light or dark flipped (by this sheet, or Windows when it's on System): the tiles and swatches take the new page's colours
  new MutationObserver(() => {
    const n = root.classList.contains('night-mode');
    if (n === night) return;
    night = n;
    if (!sheet.hidden) { redraw(); send({}); }
  }).observe(root, { attributes: true, attributeFilter: ['class'] });
  // opened from another screen: wait for Anki's bridge (pycmd), which lands a moment after the page
  let tries = 0;
  if (window.bentoOpen) (function go() { window.pycmd ? settings(true) : ++tries < 100 && setTimeout(go, 30); })();
});
