// First-run setup, on a screen of its own: the deck list stays hidden until it's done or skipped.
// One question at a time: "Got Anki cards already?", then either the language for a new deck or which of their decks are language decks.
// window.ahSetup = {decks: [[id, name, language, cards, has bold words]], made: {did, lang, samples} | null, open, feats: {lookup, furigana, jlpt}, level}.
// Talks to Python with pycmd("ah:setup:{...}").
(() => {
  const S = window.ahSetup || {};
  const send = (d) => pycmd('ah:setup:' + JSON.stringify(d));
  const LANGS = window.AH_LANGS;  // langs.js
  const gets = (l) => {  // [label, what it does, setting it can be switched off with]
    const k = l.kind, has = (h) => l.help.includes(h);
    return [
      // the dictionaries download once, only for the language picked (dicts.py SIZE_MB): say so before it starts
      ['Tap a word', k === 'ja' ? 'Meaning and reading from JMdict. Downloads once, 32 MB'
        : k === 'zh' ? 'Meaning from Wiktionary, Chinese entries only. Pinyin downloads once, 5 MB'
        : l.en === 'English' ? 'Meaning in Japanese, works offline. Downloads once, 8 MB' : 'Meaning from Wiktionary', 'lookup'],
      ['Furigana', k === 'ja' ? 'Readings over kanji you don’t know yet' : null, 'furigana'],
      ['JLPT levels', k === 'ja' ? 'N5 to N1, from what you know' : null, 'jlpt'],
      ['Kanji you know', k === 'ja' ? 'No furigana over these' : null, 'level'],
      ['Words you know', 'x'],
      ['Next best', 'x'],
      ['Pinyin', has('py') ? 'x' : null],
      ['Romanisation', has('ro') ? 'x' : null],
      [has('g') ? 'Gender and IPA' : 'IPA', has('g') || has('ipa') ? 'x' : null],
      ['Gender colours', has('g') ? 'x' : null],
      ['Grammar and pitch', k === 'ja' ? 'x' : null],
    ].filter(([, v]) => v);
  };
  const F = S.feats || {};
  // the kanji they know already (Japanese): none yet, N5-N4, or N5-N2. kanji.py LEVELS has the same keys
  const LV = [['new', 'None yet'], ['some', 'N5–N4'], ['advanced', 'Up to N2']];
  let level = S.level || 'new';
  const lvSeg = () => `<div class="seg" role="group" aria-label="Kanji you know" data-lv="${level}">${LV.map(([v, t]) =>
    `<button type="button" data-v="${v}" aria-pressed="${v === level}">${t}</button>`).join('')}</div>`;
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const el = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; };
  // the switchable ones get On / Off, everything else is one "Always on" row
  const seg = (k, on, label) => `<div class="seg" role="group" aria-label="${esc(label || k)}" data-k="${k}" data-v="${on ? 'on' : 'off'}">
    <button type="button" data-v="on" aria-pressed="${on}">On</button><button type="button" data-v="off" aria-pressed="${!on}">Off</button></div>`;
  const rows = (list) => {
    const keep = list.filter(([, , k]) => k), rest = list.filter(([, , k]) => !k).map(([f]) => f);
    return keep.map(([f, v, k]) => `<div class="row"><div><b>${f}</b><span>${v}</span></div>${k === 'level' ? lvSeg() : seg(k, F[k] !== 'off', f)}</div>`).join('')
      + (rest.length ? `<div class="row"><div><b>${rest.join(', ')}</b></div><span class="always">Always on</span></div>` : '');
  };
  const feats = (pane) => Object.fromEntries([...pane.querySelectorAll('.seg[data-k]')].map((s) =>
    [s.dataset.k, s.dataset.v === 'on' ? (s.dataset.k === 'furigana' ? (F.furigana && F.furigana !== 'off' ? F.furigana : 'smart') : 'on') : 'off']));
  const flip = (e) => {  // an On / Off button was pressed
    const b = e.target.closest('.seg button'); if (!b) return false;
    const s = b.parentNode;
    s.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', x === b));
    if (s.dataset.lv) { s.dataset.lv = level = b.dataset.v; return true; }
    s.dataset.v = b.dataset.v; const k = s.dataset.k;
    F[k] = b.dataset.v === 'off' ? 'off' : F[k] && F[k] !== 'off' ? F[k] : k === 'furigana' ? 'smart' : 'on';  // remembered when the rows redraw
    return true;
  };

  const root = el('<section class="bh" aria-label="Set up Bento"></section>');
  (document.querySelector('center') || document.body).prepend(root);
  document.body.classList.add('bh-solo');  // setup.css hides everything not on the way to this section
  for (let n = root.parentElement; n; n = n.parentElement) n.classList.add('bh-path');
  const centre = () => {  // middle of the window; on open, resize and each new step
    root.style.marginTop = '0px';
    const r = root.getBoundingClientRect(), z = r.height / root.offsetHeight || 1;  // the page zoom, from what's on screen
    root.style.marginTop = `${Math.max(16, ((innerHeight - r.height) / 2 - r.top - scrollY) / z)}px`;
  };
  addEventListener('resize', centre);
  requestAnimationFrame(centre);

  if (S.made) {  // just made a deck: say so, offer the first card
    root.innerHTML = `<div class="done"><h2>Your <span class="nm"></span> deck is ready.</h2>
      <p>Add a sentence with the word you’re learning in bold. When it comes up, tap any word you don’t know to see what it means.</p>
      ${S.made.samples ? `<p>Or start with ${S.made.samples} sample cards and see how it all works.</p>` : ''}
      <div class="foot"><span></span><div><button type="button" class="btn quiet" data-do="close">Close</button>${S.made.samples
        ? `<button type="button" class="btn quiet" data-do="samples">Add ${S.made.samples} sample cards</button>` : ''}<button type="button" class="btn go" data-do="add">Add a card</button></div></div></div>`;
    root.querySelector('.nm').textContent = S.made.lang;
    root.onclick = (e) => { const b = e.target.closest('[data-do]'); if (b) send({ do: b.dataset.do, did: S.made.did }); };
    return;
  }

  const decks = S.decks || [];
  // they might have cards: ask that first. Also when opened again later (Create Deck), so a deck that's already
  // there (an import, a Spanish deck added later) can still get its language
  // Create Deck (S.open) wants a new deck: straight to the language, with a way across to their own decks
  const two = decks.length > 0 && !S.open;
  const step = (n) => S.open ? '' : two ? `<p class="step">Set up Bento · ${n} of 2</p>` : '<p class="step">Set up Bento</p>';
  const back = two ? '<button type="button" class="btn quiet" data-to="q1">Back</button>' : S.open
    ? '<button type="button" class="btn quiet" data-do="later">Close</button>' : '<button type="button" class="btn quiet" data-do="later">Not now</button>';
  root.innerHTML = `
    <div class="q1" hidden>${step(1)}<h2>Got Anki cards already?</h2>
      <div class="choices">
        <button type="button" class="choice" data-to="ask"><span><strong>No, start me a new deck</strong><span>Pick a language and add your first card.</span></span></button>
        <button type="button" class="choice" data-to="own"><span><strong>Yes, use my decks</strong><span>Bento works on the cards you’ve got. Nothing about them changes.</span></span></button>
      </div>
      <p class="aside">Bento’s made for learning languages. Not doing that? Any deck still works, so skip this.</p>
      <div class="foot"><span></span><button type="button" class="btn quiet" data-do="later">${S.open ? 'Close' : 'Not now'}</button></div></div>
    <div class="ask" hidden>${step(2)}<h2>Which language?</h2>
      <div class="langs" aria-label="Languages"></div>
      <input class="lp-own" type="text" placeholder="Which language?" aria-label="Your language" spellcheck="false" maxlength="40" hidden>
      <div class="gets"><h3>What you get</h3><div class="list" aria-live="polite"></div></div>
      <div class="plain"><span>Not learning a language?</span><button type="button" class="btn quiet" data-do="plain">Make a plain deck</button></div>
      ${S.open && decks.length ? '<div class="plain"><span>Got decks already?</span><button type="button" class="btn quiet" data-to="own">Set up my decks</button></div>' : ''}
      <div class="foot">${back}<div><button type="button" class="btn quiet" data-do="import">Import a file</button>
        <button type="button" class="btn go" data-do="make"><span>Make my <span class="nm"></span> deck</span></button></div></div></div>
    <div class="own" hidden>${step(2)}<h2>Which decks are for learning a language?</h2>
      <p class="lede">Tick those and pick their language. The rest stay plain decks. Your cards and review history stay as they are.</p>
      <ul class="mine"></ul>
      <div class="gets"><h3>What you get</h3><div class="list"></div></div>
      <div class="foot">${S.open && !two ? '<button type="button" class="btn quiet" data-to="ask">Back</button>' : back}<button type="button" class="btn go" data-do="use"></button></div></div>`;
  const ask = root.querySelector('.ask'), own = root.querySelector('.own'), q1 = root.querySelector('.q1');
  const go = (t) => {
    [q1, ask, own].forEach((p) => { p.hidden = !p.classList.contains(t); });
    centre();
    const f = root.querySelector(`.${t} :is(.choice, .langs .on, .mine input)`); if (f) f.focus();
  };
  root.addEventListener('click', (e) => { const b = e.target.closest('[data-to]'); if (b) go(b.dataset.to); });

  // --- a new deck: pick the language ---
  const grid = ask.querySelector('.langs'), typed = ask.querySelector('.lp-own');
  grid.innerHTML = LANGS.map((l, i) => `<button type="button" class="btn lang${l.nat ? '' : ' else'}" data-i="${i}" aria-pressed="false">
    <span class="nat${(l.nat || '').length > 12 ? ' long' : ''}">${l.nat || l.en}</span>${l.nat ? `<small>${l.en}</small>` : ''}</button>`).join('');
  let pick = 0;
  const name = () => LANGS[pick].kind === 'other' ? typed.value.trim() : LANGS[pick].en;
  const draw = () => { ask.querySelector('.nm').textContent = name() || 'new'; };
  const choose = (i) => {
    pick = i;
    grid.querySelectorAll('.lang').forEach((b, j) => { b.classList.toggle('on', j === i); b.setAttribute('aria-pressed', j === i); });
    typed.hidden = LANGS[i].kind !== 'other';
    ask.querySelector('.list').innerHTML = rows(gets(LANGS[i]));  // only what this language gets
    draw();
  };
  typed.oninput = draw;
  ask.onclick = (e) => {
    if (flip(e)) return;
    const l = e.target.closest('.lang'); if (l) { choose(+l.dataset.i); if (!typed.hidden) typed.focus(); return; }
    const b = e.target.closest('[data-do]'); if (!b) return;
    const lang = name();
    if (!lang && !['later', 'plain'].includes(b.dataset.do)) { typed.focus(); return; }  // "Something else" needs a name first
    const plain = ['later', 'plain'].includes(b.dataset.do);
    send({ do: b.dataset.do, lang, feats: plain ? undefined : feats(ask), level: !plain && LANGS[pick].kind === 'ja' ? level : undefined });
  };

  // --- their own decks: tick the language ones, each with its language ---
  // ponytail: no "Something else" in the deck's language list; a deck in a language off the list is set up from the new-deck path for now.
  const opts = (v) => ['<option value="">Pick a language</option>', ...LANGS.filter((l) => l.kind !== 'other').map((l) => l.en),
    ...(v && !LANGS.some((l) => l.en === v) ? [v] : [])].map((o) => o.startsWith('<') ? o : `<option${o === v ? ' selected' : ''}>${esc(o)}</option>`).join('');
  const list = own.querySelector('.mine');
  list.innerHTML = decks.map(([id, n, l, cards, bold]) => `<li data-id="${id}">
      <label class="tk"><input type="checkbox"${l ? ' checked' : ''}><span class="dn">${esc(n)}<small>${cards.toLocaleString()} card${cards === 1 ? '' : 's'}</small>
      ${bold ? '' : '<span class="warn">No bold words on most cards, so Words you know and Next best can’t count them. Tap a word still works.</span>'}</span></label>
      <select aria-label="Language of ${esc(n)}">${opts(l || '')}</select></li>`).join('');
  const decksOn = () => [...list.children].filter((r) => r.querySelector('input').checked);
  const drawOwn = () => {  // furigana and JLPT only when a ticked deck is Japanese; none ticked means carry on without
    const on = decksOn(), ja = on.some((r) => r.querySelector('select').value === 'Japanese');
    own.querySelector('.gets').hidden = !on.length;
    own.querySelector('.list').innerHTML = rows([['Tap a word', 'Meaning in a pop-up, on any card', 'lookup'],
      ...(ja ? [['Furigana', 'Readings over kanji you don’t know yet', 'furigana'], ['JLPT levels', 'N5 to N1, from what you know', 'jlpt'],
        ['Kanji you know', 'No furigana over these', 'level']] : []),
      ['Stats and history']]);
    own.querySelector('[data-do=use]').textContent = on.length ? `Use ${on.length} deck${on.length === 1 ? '' : 's'}` : 'None of them';
  };
  list.onchange = (e) => {
    if (e.target.tagName === 'SELECT' && e.target.value) e.target.closest('li').querySelector('input').checked = true;  // picking a language ticks the deck
    drawOwn();
  };
  own.onclick = (e) => {
    if (flip(e)) return;
    const b = e.target.closest('[data-do]'); if (!b) return;
    const on = decksOn();
    if (b.dataset.do === 'later') return send({ do: 'later' });  // not now: Bento just carries on
    const gap = on.find((r) => !r.querySelector('select').value);
    if (gap) { gap.querySelector('select').focus(); return; }  // each ticked deck needs a language
    // every row, none ticked too: an unticked deck goes as "", so it stays plain instead of being guessed from its notes
    const rows = [...list.querySelectorAll('li[data-id]')];
    const ja = on.some((r) => r.querySelector('select').value === 'Japanese');
    send({ do: 'use', decks: rows.map((r) => [+r.dataset.id, r.querySelector('input').checked ? r.querySelector('select').value : '']), feats: feats(own),
      level: ja ? level : undefined });
  };

  choose(0);
  drawOwn();
  go(two ? 'q1' : 'ask');
})();
