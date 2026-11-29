// Bento Helper settings: the gear (top right) and what it changes on the page.
// Loaded on the deck list, the deck page and both sides of a review. window.ahCfg holds only the settings that
// fit this page (Python decides: Japanese ones only inside a Japanese deck); window.ahKanji is the known kanji.

// <furigana> Smart furigana: a reading steps aside when every kanji under it is known (Kanji Grid's data).
function ahKnownBase(base, known) {
  var k = base.match(/[㐀-鿿]/g);  // 々 just repeats the kanji before it, so it doesn't count
  return !!k && k.every(function (ch) { return known.indexOf(ch) >= 0; });
}
// </furigana>

// Furigana off: no readings; smart: only over kanji not known yet; all (or not a Japanese deck): as written on the note.
// JLPT off hides the tile on the deck page.
function ahApply() {
  var cfg = window.ahCfg || {}, mode = cfg.furigana || 'all', known = window.ahKanji || '';
  document.documentElement.classList.toggle('ah-furi-off', mode === 'off');
  document.documentElement.classList.toggle('ah-jlpt-off', cfg.jlpt === 'off');
  document.querySelectorAll('ruby').forEach(function (r) {
    var c = r.cloneNode(true);
    c.querySelectorAll('rt, rp').forEach(function (x) { x.remove(); });
    r.classList.toggle('ah-known', mode === 'smart' && ahKnownBase(c.textContent, known));
  });
}
ahApply();

// The gear: Bento's settings in four groups. Bento Helper's own come from window.ahCfg (add one here and to
// decks.DEFAULTS/CHOICES, then to decks.GENERAL or JAPANESE). The rest only show inside Bento: the deck list's
// sections (window.sumiSecs, from the theme) and Look and Add-ons (window.bentoGear, sent back as bento:set).
var AH_PREFS = [
  {k: 'lookup', label: 'Word lookup', opts: [['on', 'On'], ['off', 'Off']],
   hint: {on: 'Tap a word on the answer side to look it up.', off: 'Words on the answer side stay plain.'}},
  {k: 'furigana', label: 'Furigana', opts: [['off', 'Off'], ['smart', 'Smart'], ['all', 'All']],
   hint: {off: 'No readings.', smart: 'Readings only over kanji you don’t know yet.', all: 'Every reading.'}},
];
var AH_LOOK = [
  {k: 'theme', label: 'Theme', opts: [['system', 'System'], ['light', 'Light'], ['dark', 'Dark']],
   hint: {system: 'Light or dark, the same as Windows.', light: 'Warm paper.', dark: 'Ink.'}},
  {k: 'motion', label: 'Motion', opts: [['on', 'On'], ['reduced', 'Reduced']],
   hint: {on: 'Soft fades between screens.', reduced: 'No fades or glides. Pages just appear.'}},
];

(function () {
  if (document.getElementById('ah-gear')) return;  // Anki keeps the page between card sides
  var gear = document.createElement('button'), panel = document.createElement('div'), restart = false;
  gear.id = 'ah-gear';
  gear.type = 'button';
  gear.setAttribute('aria-label', 'Bento settings');
  gear.setAttribute('aria-expanded', 'false');
  gear.setAttribute('aria-controls', 'ah-prefs');
  gear.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' +
    '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>';
  panel.id = 'ah-prefs';
  panel.hidden = true;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function btn(text, on, click) {
    var b = el('button', '', text);
    b.type = 'button';
    b.setAttribute('aria-pressed', String(on));
    b.onclick = function (e) {
      if (e.detail) b.blur();  // a mouse click: don't leave focus here, or Space would press it again instead of Anki's Show Answer
      Promise.resolve(click()).then(draw, draw);  // a change can redraw the page first (All stats)
    };
    return b;
  }
  function group(name, rows, foot, into) {
    if (!rows.length) return;
    var g = el('section', 'ah-group');
    g.appendChild(el('h3', 'ah-group-name', name));
    rows.forEach(function (r) { g.appendChild(r); });
    if (foot) g.appendChild(el('p', 'ah-pref-hint ah-foot', foot));
    (into || panel).appendChild(g);
  }
  // a choice of two or three: label, buttons, a line on the picked one
  function choice(p, val, pick) {
    var row = el('div', 'ah-pref'), seg = el('div', 'ah-seg'), label = el('div', 'ah-pref-label', p.label);
    label.id = 'ah-pref-' + p.k;
    seg.setAttribute('role', 'group');
    seg.setAttribute('aria-labelledby', label.id);
    p.opts.forEach(function (o) { seg.appendChild(btn(o[1], val === o[0], function () { pick(o[0]); })); });
    row.appendChild(label);
    row.appendChild(seg);
    row.appendChild(el('div', 'ah-pref-hint', (p.hint || {})[val] || ''));
    return row;
  }
  // shown or hidden, on or off: one line, one button that flips it
  function toggle(name, say, on, words, flip) {
    var row = el('div', 'ah-pref ah-flip'), text = el('div'), word = on ? words[0] : words[1];
    text.appendChild(el('div', 'ah-flip-name', name));
    if (say) text.appendChild(el('div', 'ah-pref-hint', say));
    row.appendChild(text);
    var b = btn(word, on, function () { return flip(!on); });
    b.setAttribute('aria-label', name + ': ' + word);
    row.appendChild(b);
    return row;
  }
  function ahSet(k, v) {
    window.ahCfg = Object.assign({}, window.ahCfg, {[k]: v});
    pycmd('ah:cfg:' + JSON.stringify({[k]: v}));
    var h = document.documentElement;  // ah-anim: the JLPT tile folds in or out (prefs.css)
    h.classList.add('ah-anim');
    clearTimeout(ahSet.t);
    ahSet.t = setTimeout(function () { h.classList.remove('ah-anim'); }, 400);
    ahApply();
  }

  function draw() {
    var cfg = window.ahCfg || {}, bg = window.bentoGear, secs = window.sumiSecs, shown = ['Shown', 'Hidden'];
    panel.innerHTML = '';
    // inside Bento: page and Reading on the left, Look and Add-ons on the right
    panel.classList.toggle('ah-two', !!bg);
    var left = bg ? panel.appendChild(el('div', 'ah-col')) : panel, right = bg ? panel.appendChild(el('div', 'ah-col')) : panel;
    var page = secs ? secs.rows().map(function (r) {
      return toggle(r[1], r[2], r[3], shown, function (v) { return secs.set(r[0], v); });
    }) : [];
    if ('jlpt' in cfg) page.push(toggle('JLPT readiness', 'How many words of each JLPT level you know.', cfg.jlpt === 'on', shown,
      function (v) { ahSet('jlpt', v ? 'on' : 'off'); }));
    group('On this page', page, '', left);
    group('Reading', AH_PREFS.filter(function (p) { return p.k in cfg; }).map(function (p) {
      return choice(p, cfg[p.k], function (v) { ahSet(p.k, v); });
    }), '', left);
    if (!bg) return;  // Bento Helper on its own, outside Bento
    group('Look', AH_LOOK.map(function (p) {
      return choice(p, bg.look[p.k], function (v) {
        bg.look[p.k] = v;
        // back on: data-played keeps the entrance fades from replaying (sumi.css)
        if (p.k === 'motion') { document.documentElement.toggleAttribute('data-still', v === 'reduced'); if (v === 'on') document.documentElement.dataset.played = ''; }
        pycmd('bento:set:' + JSON.stringify({[p.k]: v}));
      });
    }), '', right);
    // the card screen sends no add-ons (card scripts share that page, so Bento only takes them from the deck pages)
    if (bg.mods && bg.mods.length) group('Add-ons', bg.mods.map(function (m) {
      return toggle(m[1], '', m[2], ['On', 'Off'], function (v) {
        m[2] = v;
        restart = true;
        pycmd('bento:set:' + JSON.stringify({mods: {[m[0]]: v}}));
      });
    }), restart ? 'Restart Anki to apply.' : 'A change here needs a restart of Anki.', right);
  }

  function open(on) {
    if (on) draw();
    panel.hidden = !on;
    gear.setAttribute('aria-expanded', String(on));
  }
  gear.onclick = function (e) { e.stopPropagation(); if (e.detail) gear.blur(); open(panel.hidden); };
  panel.onclick = function (e) { e.stopPropagation(); };
  document.addEventListener('click', function () { open(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !panel.hidden) { e.stopPropagation(); open(false); gear.focus(); }
  }, true);
  document.body.appendChild(gear);
  document.body.appendChild(panel);
})();
