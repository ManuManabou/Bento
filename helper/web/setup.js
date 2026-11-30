// First-run welcome on the deck list. window.ahSetup = {decks: [[id, name]], made: {did, lang} | null}. Talks to Python with pycmd("ah:setup:{...}").
(() => {
  const S = window.ahSetup || {};
  const send = (d) => pycmd('ah:setup:' + JSON.stringify(d));
  const LANGS = window.AH_LANGS;  // langs.js
  const NOTE = { ja: 'Everything', zh: 'Look-up and word counts', sp: 'Look-up and word counts', other: 'Look-up from Wiktionary' };
  const FIRST = { py: 'Pinyin', ro: 'Romanisation', g: 'Gender' };  // the language's own help leads its line in the list
  const note = (l) => { const f = l.help.map((h) => FIRST[h]).find(Boolean); return f ? f + ', look-up and word counts' : NOTE[l.kind]; };
  const gets = (l) => {
    const k = l.kind, has = (h) => l.help.includes(h);
    return [
      ['Hover a word', k === 'ja' ? 'Meaning and reading from JMdict' : k === 'zh' ? 'Meaning from Wiktionary, Chinese entries only' : 'Meaning from Wiktionary'],
      ['Words you know', k === 'zh' ? 'Counted by character' : 'Counted from your bold words'],
      ['Study these', 'Cards with just one new word, first'],
      ['Furigana', k === 'ja' ? 'Readings over kanji you don’t know yet' : null],
      ['Pinyin', has('py') ? 'Tone-coloured, over characters you don’t know yet' : null],
      ['Romanisation', has('ro') ? 'Over words you don’t know yet' : null],
      [has('g') ? 'Gender and IPA' : 'IPA', has('g') ? 'In the pop-up: the article, gender and pronunciation' : has('ipa') ? 'Pronunciation in the pop-up' : null],
      ['Gender colours', has('g') ? 'Nouns tinted by gender until you know them' : null],
      ['JLPT levels', k === 'ja' ? 'N5 to N1, from what you know' : null],
      ['Grammar and pitch', k === 'ja' ? 'Grammar points and pitch accent' : null],
    ];
  };
  const el = (html) => { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstChild; };

  const root = el('<section class="bh" aria-label="Set up Bento"></section>');
  (document.querySelector('center') || document.body).prepend(root);

  if (S.made) {  // just made a deck: say so, offer the first card
    root.innerHTML = `<div class="done"><h2>Your <span class="nm"></span> deck is ready.</h2>
      <p>Add your first card, put the new word in bold, and Bento takes it from there.</p>
      <div class="acts"><button type="button" class="btn go" data-do="add">Add a card</button><button type="button" class="btn quiet" data-do="close">Close</button></div></div>`;
    root.querySelector('.nm').textContent = S.made.lang;
    root.onclick = (e) => { const b = e.target.closest('[data-do]'); if (b) send({ do: b.dataset.do, did: S.made.did }); };
    return;
  }

  root.innerHTML = `<div class="ask">
      <h2>What are you learning?</h2>
      <div class="lp"><button type="button" class="lp-btn" aria-haspopup="listbox" aria-expanded="false"></button>
        <ul role="listbox" tabindex="-1" aria-label="Languages"></ul>
        <input class="lp-own" type="text" placeholder="Which language?" aria-label="Your language" spellcheck="false" maxlength="40" hidden></div>
      <dl aria-live="polite"></dl>
      <div class="acts"><button type="button" class="btn go" data-do="make">Make my <span class="nm"></span> deck</button>
        ${S.open ? '<button type="button" class="btn" data-do="plain">Plain deck</button><button type="button" class="btn quiet" data-do="later">Close</button>'
          : '<button type="button" class="btn quiet" data-do="later">Not now</button>'}</div>
      <div class="own">
        <h3>Got cards already?</h3>
        <p>Bring them in. Bento finds the sentence and the meaning on each card by itself, as long as the new word is in bold.</p>
        <div class="acts"><span class="use"><select aria-label="Your deck"></select> <button type="button" class="btn" data-do="use">Use this deck</button>
          <span class="or">or</span></span><button type="button" class="btn" data-do="import">Import a file</button></div>
      </div></div>`;

  const btn = root.querySelector('.lp-btn'), ul = root.querySelector('ul'), own = root.querySelector('.lp-own'), sel = root.querySelector('select');
  (S.decks || []).forEach(([id, name]) => sel.add(new Option(name, id)));
  root.querySelector('.use').hidden = !sel.options.length;

  ul.innerHTML = LANGS.map((l, i) => `<li role="option" id="lp-${i}"${l.kind === 'other' ? ' class="sep"' : ''}><span class="nat">${l.nat || l.en}</span><span>${l.nat ? l.en : ''}</span><small>${note(l)}</small></li>`).join('');
  const items = [...ul.children];
  let pick = 0, cur = 0;
  const name = () => LANGS[pick].kind === 'other' ? own.value.trim() : LANGS[pick].en;
  const draw = () => {
    root.querySelector('.nm').textContent = name() || 'new';
    root.querySelector('dl').innerHTML = gets(LANGS[pick]).filter(([, v]) => v).map(([f, v]) => `<dt>${f}</dt><dd>${v}</dd>`).join('');  // only what this language gets
  };
  const show = (i) => { cur = i; items.forEach((li, j) => li.classList.toggle('cur', j === i)); ul.setAttribute('aria-activedescendant', 'lp-' + i); items[i].scrollIntoView({ block: 'nearest' }); };
  const open = (o) => { ul.classList.toggle('open', o); btn.setAttribute('aria-expanded', o); if (o) { show(pick); ul.focus(); } };
  const choose = (i, focus = true) => {
    pick = i; const l = LANGS[i];
    items.forEach((li, j) => li.setAttribute('aria-selected', j === i));
    btn.innerHTML = l.nat ? `<span class="nat">${l.nat}</span><span class="en">${l.en}</span>` : `<span class="nat">${l.en}</span>`;
    own.hidden = l.kind !== 'other';
    open(false);
    if (focus) (own.hidden ? btn : own).focus();
    draw();
  };
  btn.onclick = () => open(!ul.classList.contains('open'));
  btn.onkeydown = (e) => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); open(true); } };
  ul.onkeydown = (e) => {
    const k = e.key;
    if (k === 'ArrowDown') show(Math.min(cur + 1, items.length - 1));
    else if (k === 'ArrowUp') show(Math.max(cur - 1, 0));
    else if (k === 'Home') show(0);
    else if (k === 'End') show(items.length - 1);
    else if (k === 'Enter' || k === ' ') choose(cur);
    else if (k === 'Escape' || k === 'Tab') { open(false); btn.focus(); return; }
    else if (k.length === 1) {  // type-ahead on the first letter
      const f = (j) => LANGS.findIndex((l, i) => i > j && l.en[0].toLowerCase() === k.toLowerCase());
      const j = f(cur) >= 0 ? f(cur) : f(-1); if (j >= 0) show(j);
    } else return;
    e.preventDefault();
  };
  items.forEach((li, i) => { li.onclick = () => choose(i); li.onmousemove = () => show(i); });
  document.addEventListener('click', (e) => { if (!btn.parentNode.contains(e.target)) open(false); });
  own.oninput = draw;
  // the deck picked under "Got cards already?" sets the language, so a Chinese deck doesn't promise furigana
  const follow = () => { const i = LANGS.findIndex((l) => l.en === (S.decks || [])[sel.selectedIndex]?.[2]); if (i >= 0) choose(i, false); };
  sel.onchange = follow;

  root.onclick = (e) => {
    const b = e.target.closest('[data-do]');
    if (!b) return;
    const lang = name();
    if (!lang && !['later', 'plain'].includes(b.dataset.do)) { own.focus(); return; }  // "Something else" needs a name first
    send({ do: b.dataset.do, lang, did: b.dataset.do === 'use' ? +sel.value : undefined });
  };
  choose(0, false);
  follow();
})();
