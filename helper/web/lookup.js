// Anki Helper: tap a word (or drag over text) in the sentence on the answer side to look it up.
// + Add puts it on the note.
(function () {
  var sent = document.querySelector('.e4.back .sent');
  if (!sent || sent.dataset.ah || !(window.Intl && Intl.Segmenter)) return;
  sent.dataset.ah = '1';

  // Wrap each word in a span. Skip readings (rt/rp), Jisho links and audio buttons.
  var seg = new Intl.Segmenter('ja', { granularity: 'word' });
  // Any language: text without kana/kanji splits with the default locale (spaces, apostrophes, hyphens).
  var segAny = new Intl.Segmenter(undefined, { granularity: 'word' });
  var JA = /[぀-ヿ㐀-鿿]/;
  var skip = { acceptNode: function (n) {
    return n.parentElement.closest('rt, rp, a, .replay-button') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
  } };
  var walk = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, skip);
  var texts = [];
  while (walk.nextNode()) texts.push(walk.currentNode);
  texts.forEach(function (t) {
    var f = document.createDocumentFragment();
    for (var s of (JA.test(t.data) ? seg : segAny).segment(t.data)) {
      if (s.isWordLike) f.append(el('span', 'ah-w', s.segment));
      else f.append(s.segment);
    }
    t.replaceWith(f);
  });

  // known-words: underline words that aren't on a mature card (needs window.ahKnown from Python)
  (function () {
    var known = window.ahKnown || [];
    if (!known.length) return;
    var stems = known.map(function (k) { return k.replace(/[ぁ-ゖァ-ヶー]+$/, ''); }).filter(Boolean);
    sent.querySelectorAll('.ah-w').forEach(function (w) {
      var t = w.textContent;
      if (/^[ぁ-ゖァ-ヶー]{1,2}$/.test(t)) return;
      // Known if exact, or a known stem followed only by kana (見る → 見, 見た; not 見解)
      if (known.indexOf(t) < 0 && !stems.some(function (s) { return t.indexOf(s) === 0 && /^[ぁ-ゖ]*$/.test(t.slice(s.length)); })) w.classList.add('ah-unk');
    });
  })();

  // grammar: dotted amber line under grammar not yet met on a mature card (needs window.ahGrammar from Python)
  (function () {
    var pts = window.ahGrammar || [];
    if (!pts.length) return;
    var text = '', map = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, skip);
    while (tw.nextNode()) {
      var n = tw.currentNode;
      map.push({ a: text.length, b: text.length + n.data.length, w: n.parentElement.closest('.ah-w') });
      text += n.data;
    }
    pts.forEach(function (g) {
      var rx, m;
      try { rx = new RegExp(g.rx, 'g'); } catch (e) { return; }
      while ((m = rx.exec(text))) {
        if (!m[0]) { rx.lastIndex++; continue; }
        var a = m.index, b = a + m[0].length;
        map.forEach(function (t) {
          if (!t.w || t.a >= b || t.b <= a) return;
          t.w.classList.add('ah-gram');
          t.w.ahGram = t.w.ahGram || [];
          if (t.w.ahGram.indexOf(g) < 0) t.w.ahGram.push(g);
          t.w.ahGramText = t.w.ahGramText || {};
          if (!t.w.ahGramText[g.label]) t.w.ahGramText[g.label] = m[0];  // text to bold on a grammar card
        });
      }
    });
  })();

  document.querySelectorAll('.ah-pop').forEach(function (e) { e.remove(); });  // left from the last redraw
  var pop = el('div', 'ah-pop');
  pop.hidden = true;
  document.body.append(pop);
  var cur = null;  // {text, rect(), span}
  var subs = window.ahSubs || {};  // subdeck names from Python, null when not routed
  function newLabel(sub) { return 'New card' + (sub ? ' → ' + sub : ''); }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  function close() {
    pop.hidden = true;
    if (cur && cur.span) cur.span.classList.remove('ah-on');
    cur = null;
  }
  function place() {
    var r = cur.rect();
    var left = r.left + r.width / 2 - pop.offsetWidth / 2;
    pop.style.left = Math.max(8, Math.min(left, innerWidth - pop.offsetWidth - 8)) + scrollX + 'px';
    pop.style.top = r.bottom + scrollY + 10 + 'px';
  }
  function open(c) {
    close();
    cur = c;
    if (c.span) c.span.classList.add('ah-on');
    pop.replaceChildren.apply(pop, gramNodes(c).concat(el('div', 'ah-msg', 'Looking up…')));
    pop.hidden = false;
    place();
    pycmd('ah:lookup:' + JSON.stringify({ surface: c.text, tail: c.tail || '' }));
  }
  // Grammar items for the tapped word: shown first, straight from local data (no lookup)
  function gramNodes(c) {
    return ((c && c.span && c.span.ahGram) || []).filter(function (g) { return !g.known; }).map(function (g) {
      var head = el('div', 'ah-head');
      head.append(el('span', 'ah-word', g.label), el('span', 'ah-freq ah-gtag', 'grammar · ' + g.level));
      var kb = el('button', 'ah-know', 'I know this');
      kb.onclick = function (e) {
        e.stopPropagation();
        kb.disabled = true;
        kb.textContent = 'Known';
        g.known = true;
        sent.querySelectorAll('.ah-gram').forEach(function (w) {
          if (w.ahGram.every(function (x) { return x.known; })) w.classList.remove('ah-gram');
        });
        pycmd('ah:knowgram:' + JSON.stringify({ label: g.label }));
      };
      var nb = el('button', 'ah-new', newLabel(subs.grammar));
      nb.dataset.word = g.label;
      nb.onclick = function (e) {
        e.stopPropagation();
        nb.disabled = true;
        nb.textContent = 'Making…';
        var match = (c.span.ahGramText || {})[g.label] || c.text;
        pycmd('ah:newgram:' + JSON.stringify({ label: g.label, meaning: g.meaning, match: match }));
      };
      var item = el('div', 'ah-item ah-gitem');
      item.append(head, el('div', 'ah-mean', g.meaning), nb, ' ', kb);
      return item;
    });
  }
  // Kana straight after a tapped word (見|ました), so Jisho can find 見る
  function tailAfter(w) {
    var r = document.createRange();
    r.setStartAfter(w);
    r.setEnd(sent, sent.childNodes.length);
    var f = r.cloneContents();
    f.querySelectorAll('rt, rp').forEach(function (x) { x.remove(); });
    return (f.textContent.match(/^[ぁ-ゖ]+/) || [''])[0].slice(0, 4);
  }
  // Selected text, without ruby readings
  function picked() {
    var s = getSelection();
    if (s.isCollapsed || !sent.contains(s.anchorNode) || !sent.contains(s.focusNode)) return null;
    var range = s.getRangeAt(0), frag = range.cloneContents();
    frag.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
    var text = frag.textContent.trim();
    return text && { text: text, rect: function () { return range.getBoundingClientRect(); } };
  }

  // Tap a word, or drag over any part of the sentence when the split is wrong
  var fromDrag = false;
  sent.addEventListener('mouseup', function () {
    var p = picked();
    fromDrag = !!p;
    if (p) open(p);
  });
  sent.addEventListener('click', function (e) {
    var w = e.target.closest('.ah-w');
    if (fromDrag || !w) return;
    e.stopPropagation();
    open({ text: w.textContent, tail: tailAfter(w), span: w, rect: function () { return w.getBoundingClientRect(); } });
  });
  // Page-wide listeners: this script runs again on every answer, so drop the last run's first
  function onDoc(e) {
    if (fromDrag) { fromDrag = false; return; }
    if (!pop.hidden && !pop.contains(e.target)) close();
  }
  function onKey(e) {
    if (e.key === 'Escape' && !pop.hidden) close();
  }
  if (window.ahOff) window.ahOff();
  document.addEventListener('click', onDoc);
  document.addEventListener('keydown', onKey);
  window.ahOff = function () {
    document.removeEventListener('click', onDoc);
    document.removeEventListener('keydown', onKey);
    window.ahOff = null;
  };

  // Python calls this with {surface, items:[{word, reading, meaning, exists}]} or {surface, error}
  window.ahShow = function (res) {
    if (!cur || res.surface !== cur.text) return;
    if (res.error) {
      pop.replaceChildren.apply(pop, gramNodes(cur).concat(el('div', 'ah-msg', res.error)));
    } else {
      pop.replaceChildren.apply(pop, gramNodes(cur));
      res.items.forEach(function (it) {
        var head = el('div', 'ah-head');
        head.append(el('span', 'ah-word', it.word));
        if (it.reading && it.reading !== it.word) head.append(el('span', 'ah-read', it.reading));
        if (typeof it.freq === 'number' && it.band) head.append(el('span', 'ah-freq', it.band));  // frequency tag
        var b = el('button', 'ah-add', it.exists ? 'Already on card' : '+ Add');
        b.disabled = !!it.exists;
        b.onclick = function (e) {
          e.stopPropagation();
          b.disabled = true;
          b.textContent = 'Adding…';
          pycmd('ah:add:' + JSON.stringify({ surface: res.surface, word: it.word, reading: it.reading, meaning: it.meaning }));
        };
        // New card (feature 2)
        var nb = el('button', 'ah-new', newLabel(it.particle && subs.particle));
        nb.onclick = function (e) {
          e.stopPropagation();
          nb.disabled = true;
          nb.textContent = 'Making…';
          nb.dataset.word = it.word;
          pycmd('ah:new:' + JSON.stringify({ surface: res.surface, word: it.word, reading: it.reading, meaning: it.meaning, particle: !!it.particle }));
        };
        // I know this: remembered in Python, underline goes at once
        var kb = el('button', 'ah-know', 'I know this');
        kb.onclick = function (e) {
          e.stopPropagation();
          kb.disabled = true;
          kb.textContent = 'Known';
          if (cur && cur.span) cur.span.classList.remove('ah-unk');
          pycmd('ah:know:' + JSON.stringify({ word: it.word }));
        };
        var item = el('div', 'ah-item');
        item.append(head, el('div', 'ah-mean', it.meaning), b, ' ', nb, ' ', kb);
        pop.append(item);
      });
    }
    place();
  };

  // Python calls this with {word, ok, error} after making a new card (feature 2)
  window.ahNewDone = function (r) {
    pop.querySelectorAll('.ah-new').forEach(function (b) {
      if (b.dataset.word !== r.word) return;
      b.textContent = r.ok ? 'Card made' + (r.deck ? ' → ' + r.deck : '') : r.error || 'Failed';
      b.disabled = r.ok;  // on error the button stays clickable to retry
    });
  };
})();
