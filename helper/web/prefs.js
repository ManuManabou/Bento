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

// The gear: one row per setting. Add a setting here and to decks.DEFAULTS/CHOICES, then to decks.GENERAL or JAPANESE.
var AH_PREFS = [
  {k: 'furigana', label: 'Furigana', opts: [['off', 'Off'], ['smart', 'Smart'], ['all', 'All']],
   hint: {off: 'No readings.', smart: 'Readings only over kanji you don’t know yet.', all: 'Every reading.'}},
  {k: 'jlpt', label: 'JLPT readiness', opts: [['on', 'On'], ['off', 'Off']],
   hint: {on: 'Shows how many words of each JLPT level you know, on the deck page.', off: 'No JLPT tile on the deck page.'}},
  {k: 'lookup', label: 'Word lookup', opts: [['on', 'On'], ['off', 'Off']],
   hint: {on: 'Tap a word on the answer side to look it up.', off: 'Words on the answer side stay plain.'}},
];

(function () {
  if (document.getElementById('ah-gear')) return;  // Anki keeps the page between card sides
  var gear = document.createElement('button'), panel = document.createElement('div');
  gear.id = 'ah-gear';
  gear.type = 'button';
  gear.setAttribute('aria-label', 'Bento settings');
  gear.setAttribute('aria-expanded', 'false');
  gear.setAttribute('aria-controls', 'ah-prefs');
  gear.innerHTML = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' +
    '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>';
  panel.id = 'ah-prefs';
  panel.hidden = true;

  function draw() {
    var cfg = window.ahCfg || {};
    panel.innerHTML = '';
    AH_PREFS.filter(function (p) { return p.k in cfg; }).forEach(function (p) {
      var row = document.createElement('div'), seg = document.createElement('div'), hint = document.createElement('div');
      row.className = 'ah-pref';
      row.innerHTML = '<div class="ah-pref-label" id="ah-pref-' + p.k + '">' + p.label + '</div>';
      seg.className = 'ah-seg';
      seg.setAttribute('role', 'group');
      seg.setAttribute('aria-labelledby', 'ah-pref-' + p.k);
      p.opts.forEach(function (o) {
        var b = document.createElement('button');
        b.type = 'button';
        b.textContent = o[1];
        b.setAttribute('aria-pressed', String(cfg[p.k] === o[0]));
        b.onclick = function (e) {
          if (e.detail) b.blur();  // a mouse click: don't leave focus here, or Space would press it again instead of Anki's Show Answer
          window.ahCfg = Object.assign({}, window.ahCfg, {[p.k]: o[0]});
          pycmd('ah:cfg:' + JSON.stringify({[p.k]: o[0]}));
          draw();
          ahApply();
        };
        seg.appendChild(b);
      });
      hint.className = 'ah-pref-hint';
      hint.textContent = (p.hint || {})[cfg[p.k]] || '';
      row.appendChild(seg);
      row.appendChild(hint);
      panel.appendChild(row);
    });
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
