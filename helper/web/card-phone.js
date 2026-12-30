// Bento back-side layout for the Bento note type on AnkiMobile and AnkiDroid: card.js with no add-on needed.
// It only reshapes the card's own HTML (rows, audio beside the sentence, Jisho links, pitch graph kana).
(function () {
  var card = document.querySelector('.e4.back');
  if (!card || card.dataset.bento) return;  // phones can run a template script twice on one card
  card.dataset.bento = '1';
  var jp = card.querySelector('.japanese');
  var rows = card.querySelector('.rows');
  var extra = card.querySelector('.extra');
  if (!jp || !rows || !extra) return;  // an edited template without these parts keeps its plain look
  var LINE = /^(\S+?)\s*[=＝]?\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]\s*[=＝:：]?\s*(.*)$/;
  // no reading (other languages): "pomme = apple", same as PLAIN in notes.py
  // a word may be up to four spaced words of letters (đi bộ, se coucher)
  var PLAIN = /^([^\s=＝()（）]+|[\p{L}\p{M}]+(?: [\p{L}\p{M}]+){1,3})\s+[=＝]()\s+(.+)$/u;
  // a romanised reading (Chinese pinyin, Korean, Russian): "你好 (nǐ hǎo) = hello", same as ROMAN in notes.py
  var ROMAN = /^(\S+?)\s*[（(]\s*([^()（）]+?)\s*[）)]\s*[=＝]\s*(.+)$/;
  var BARE = /^(\S*?[ぁ-んァ-ヶ一-鿿]\S*?)\s*[=＝]\s*(\S.*)$/;

  // Bold words in the sentence open Jisho (ruby readings ignored).
  // Touching bolds (<b>眺</b><b>め</b>) count as one word.
  jp.querySelectorAll('b').forEach(function (b) {
    var n;
    while ((n = b.nextSibling) && n.nodeName === 'B') { b.append(...n.childNodes); n.remove(); }
  });
  jp.querySelectorAll('b').forEach(function (b) {
    var c = b.cloneNode(true);
    c.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
    var a = document.createElement('a');
    a.href = 'https://jisho.org/search/' + encodeURIComponent(c.textContent.trim());
    a.className = 'lookup';
    a.title = (globalThis.bentoWords || {})['Look up on Jisho'] || 'Look up on Jisho';  // Bento's language on the desktop
    b.replaceWith(a);
    a.appendChild(b);
  });

  // Grammar not met yet: a dotted line under it; a tap shows its meaning under the sentence.
  // window.BENTO_GRAMMAR comes from tools/phone_cards.py (the PC's unmet list when it last ran).
  (function () {
    var pts = window.BENTO_GRAMMAR || [], sent = jp.querySelector('.sent');
    if (!pts.length || !sent) return;
    var text = '', nodes = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
      return n.parentElement.closest('rt, rp') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    } });
    while (tw.nextNode()) { nodes.push({ n: tw.currentNode, a: text.length }); text += tw.currentNode.data; }
    if (!/[ぁ-ヺ]/.test(text)) return;  // no kana, no Japanese grammar (Chinese 以外 isn't ～以外)
    var hit = [];  // hit[i]: the points covering character i
    pts.forEach(function (g, k) {
      var rx, m;
      try { rx = new RegExp(g.rx, 'g'); } catch (e) { return; }
      while ((m = rx.exec(text))) {
        if (!m[0]) { rx.lastIndex++; continue; }
        for (var i = m.index; i < m.index + m[0].length; i++) (hit[i] = hit[i] || []).indexOf(k) < 0 && hit[i].push(k);
      }
    });
    if (!hit.length) return;
    // each text node splits into runs with the same points; runs with points get wrapped
    nodes.forEach(function (t) {
      var s = t.n.data, out = [], run = '', key = '';
      for (var i = 0; i < s.length; i++) {
        var k = (hit[t.a + i] || []).join(',');
        if (i && k !== key) { out.push([run, key]); run = ''; }
        run += s[i];
        key = k;
      }
      out.push([run, key]);
      if (out.length === 1 && !key) return;
      t.n.replaceWith.apply(t.n, out.map(function (r) {
        if (!r[1]) return document.createTextNode(r[0]);
        // a link, not a span: AnkiDroid only keeps its tap gestures (show answer, rate) off real links
        var sp = document.createElement('a');
        sp.href = '#';
        sp.className = 'gram';
        sp.dataset.g = r[1];
        sp.textContent = r[0];
        return sp;
      }));
    });
    var note = document.createElement('div');
    note.className = 'gram-note';
    note.hidden = true;
    note.setAttribute('aria-live', 'polite');  // screen readers read the meaning when a tap opens it
    sent.after(note);
    var open = null;
    card.addEventListener('click', function (e) {
      var sp = e.target.closest && e.target.closest('.gram');
      if (!sp) return;
      e.preventDefault();  // a grammar tap inside the Jisho link shows the grammar instead
      e.stopPropagation();
      if (open === sp.dataset.g && !note.hidden) { note.hidden = true; return; }
      open = sp.dataset.g;
      note.textContent = '';
      open.split(',').forEach(function (k) {
        var g = pts[k], row = document.createElement('div'), lab = document.createElement('b'), lv = document.createElement('span');
        lab.textContent = g.label;
        lv.className = 'gram-lv';
        lv.textContent = g.level;
        row.append(lab, ' · ' + g.meaning + ' ', lv);
        note.appendChild(row);
      });
      note.hidden = false;
    }, true);
  })();

  // The first audio button sits beside the sentence
  var play = extra.querySelector('.replay-button');
  if (play && !jp.querySelector('.replay-button')) jp.appendChild(play);

  // Lesson and vocab cards (NativShark) share one look: a tile under the sentence (the grammar point, or the card's
  // word), the English last at reading size, and the tile's English words in the accent in both
  var esc = function (s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); };
  var box = Array.from(extra.querySelectorAll(':scope > div')).find(function (d) { return /36,\s*64,\s*122/.test(d.getAttribute('style') || ''); });
  var en = Array.from(extra.querySelectorAll(':scope > div')).find(function (d) { return d !== box && /opacity/.test(d.getAttribute('style') || ''); });
  function tileEl(label, pat, mean, ex) {  // mean: html
    var tile = document.createElement('div');
    tile.className = 'lesson';
    tile.innerHTML = '<div class="label">' + label + '</div>' + (pat ? '<div class="pat">' + pat + '</div>' : '') +
      (mean ? '<div class="mean">' + mean + '</div>' : '') + (ex ? '<div class="ex">' + esc(ex) + '</div>' : '');
    return tile;
  }
  function lessonTile(label, pat, mean, ex) {
    var enText = en ? en.textContent.replace(/\s+/g, ' ').trim() : '';
    // the meaning's words ("depending on N" → "depending on") found in the English, longest first
    var hit = mean.replace(/\([^)]*\)/g, '').split(/\s*[\/,;]\s*|\s+or\s+/).map(function (g) {
      return g.replace(/[~～〜"]/g, '').replace(/\b(N|V|A|S|X|Y|Adj)\b/g, '').replace(/\s+/g, ' ').trim();
    }).filter(function (g) { return g.length >= 3 && /^[A-Za-z' ]+$/.test(g); })
      .sort(function (a, b) { return b.length - a.length; })
      .find(function (g) { return new RegExp('\\b' + g + '\\b', 'i').test(enText); });
    var mark = function (s) { return hit ? esc(s).replace(new RegExp('\\b(' + hit + ')\\b', 'i'), '<em>$1</em>') : esc(s); };
    extra.before(tileEl(label, pat, mark(mean), ex));
    if (en) {
      var line = document.createElement('div');
      line.className = 'lesson-en';
      line.innerHTML = mark(enText);
      en.remove();
      extra.before(line);
    }
  }
  if (box) {  // a lesson card: NativShark's grammar box, marked by its blue tint
    var all = box.textContent.replace(/\s+/g, ' ').trim();
    var hm = all.match(/^(.{1,60}?)\s*(?:[=＝]|[:：](?=\s))\s*(.*)$/);
    var head = hm && /[ぁ-ゖァ-ヺ一-龯～〜]/.test(hm[1]) ? hm[1] : '';
    var body = head ? hm[2] : all, mean = body, ex = '', sm;
    if (head && (sm = body.match(/^"([^"]+)"\.?\s*(.*)$/) || body.match(/^(.+?)[.!?](?:\s+(.*)|$)/))) { mean = sm[1]; ex = sm[2] || ''; }
    var bold = box.querySelector('b'), bt = bold ? bold.textContent.trim() : '';
    lessonTile(head && (/^"/.test(body) || /[=＝]/.test(all.slice(head.length, head.length + 3))) ? 'Grammar' : 'Note',
      head ? (bt && head.indexOf(bt) >= 0 ? esc(head).replace(esc(bt), '<b>' + esc(bt) + '</b>') : esc(head)) : '', mean, ex);
    box.remove();
  } else {  // a vocab card: NativShark's headword line, "word (reading)", with the meaning under it
    var hd = extra.querySelector(':scope > div[style*="1.25em"]'), md = hd && hd.nextElementSibling;
    if (hd && md && md.tagName === 'DIV' && !md.getAttribute('style')) {
      var hc = hd.cloneNode(true);
      hc.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
      var ht = hc.textContent.replace(/^\s*•\s*/, '').trim(), hw = ht.match(/^(.*?)\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]$/);
      lessonTile('Word', '<b>' + esc(hw ? hw[1] : ht) + '</b>' + (hw ? '<span class="read">' + esc(hw[2]) + '</span>' : ''), md.textContent.trim(), '');
      hd.remove();
      md.remove();
    }
  }

  // NativShark backs: the headword and its meaning become a row like every other card, kana-only words too
  extra.querySelectorAll(':scope > div[style*="1.25em"]').forEach(function (head) {
    var mean = head.nextElementSibling, c = head.cloneNode(true);
    if (!mean || mean.tagName !== 'DIV' || mean.getAttribute('style')) return;
    c.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
    var t = c.textContent.replace(/^\s*•\s*/, '').trim();
    var w = t.match(/^(.*?)\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]$/);
    var tr = rows.insertRow();
    [w ? w[1] : t, w ? w[2] : '', mean.textContent.trim()].forEach(function (x, k) {
      var td = tr.insertCell();
      td.className = ['w', 'r', 'm'][k];
      td.textContent = x;
    });
    head.remove();
    mean.remove();
  });


  // The translation line gets a label, and stays one piece
  extra.querySelectorAll(':scope > div[style*="opacity:.75"]').forEach(function (d) {
    var s = document.createElement('span'), k = document.createElement('span');
    s.className = 'tl';
    k.className = 'tl-k';
    k.textContent = '英語の翻訳';
    s.append(k, ...d.childNodes);
    d.replaceWith(document.createElement('br'), s, document.createElement('br'));
  });
  function isTl(l) { return l.some(function (n) { return n.nodeType === 1 && n.classList.contains('tl'); }); }

  // <div> lines become <br> lines
  var d;
  while ((d = extra.querySelector(':scope > div'))) {
    // text right before the div is its own line too ("a = b<div>c</div>" is two lines, not "a = bc")
    var p = d.previousSibling;
    while (p && p.nodeType === 3 && !p.textContent.trim()) p = p.previousSibling;
    if (p && p.nodeName !== 'BR') d.before(document.createElement('br'));
    d.after(document.createElement('br'));
    d.replaceWith(...d.childNodes);
  }

  // Split into lines at <br>
  var lines = [[]];
  Array.from(extra.childNodes).forEach(function (n) {
    if (n.nodeName === 'BR') { lines[lines.length - 1].br = n; lines.push([]); }
    else lines[lines.length - 1].push(n);
  });
  // A line is plain text unless it holds media or a real link (pasted <a> without href is fine)
  var MEDIA = 'img,svg,audio,video,a[href]';
  function plain(l) {
    return l.every(function (n) {
      return n.nodeType === 3 || (n.nodeType === 1 && !n.matches(MEDIA) && !n.querySelector(MEDIA));
    });
  }
  function text(l) {
    return l.map(function (n) {
      if (n.nodeType !== 1) return n.textContent;
      var c = n.cloneNode(true);
      c.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
      return c.matches('rt, rp') ? '' : c.textContent;
    }).join('').replace(/[​ ]/g, ' ').trim();
  }
  function drop(l) {
    l.forEach(function (n) { n.remove(); });
    if (l.br) l.br.remove();
  }

  // "word （reading）= meaning" lines become rows
  for (var i = 0; i < lines.length; i++) {
    if (!plain(lines[i]) || isTl(lines[i])) continue;
    var m = text(lines[i]).match(LINE) || text(lines[i]).match(PLAIN) || text(lines[i]).match(ROMAN);
    if (!m) {  // "word=meaning" with no reading and no spaces: a row with the reading left empty
      var b = text(lines[i]).match(BARE);
      if (!b) continue;
      m = [b[0], b[1], '', b[2]];
    }
    // NativShark's note box repeats its headword row ("X = meaning"): a line whose word and meaning a row already
    // holds goes. Same word, other meaning (辛い からい / つらい, a second sense) still gets its own row.
    if (m[3] && Array.from(rows.rows).some(function (r) {
      return r.cells[0].textContent === m[1] && r.cells[2].textContent.indexOf(m[3]) >= 0;
    })) { drop(lines[i]); continue; }
    var meaning = m[3];
    if (!meaning) {
      var j = i + 1;
      while (j < lines.length && plain(lines[j]) && !text(lines[j])) j++;
      if (j < lines.length && plain(lines[j]) && !isTl(lines[j]) && !LINE.test(text(lines[j])) && !PLAIN.test(text(lines[j])) && !ROMAN.test(text(lines[j]))) {
        meaning = text(lines[j]);
        drop(lines[j]);
      }
    }
    meaning = meaning.replace(/^(英語|英訳|意味|English)\s*[:：]\s*/, '');
    var tr = rows.insertRow();
    [m[1], m[2], meaning].forEach(function (t, k) {
      var td = tr.insertCell();
      td.className = ['w', 'r', 'm'][k];
      td.textContent = t;
    });
    drop(lines[i]);
  }

  // Screenshot goes last; the rows already draw the rules, so drop <hr>
  extra.querySelectorAll('hr').forEach(function (h) { h.remove(); });
  extra.querySelectorAll(':scope > img').forEach(function (im) { extra.appendChild(im); });

  // Tidy leftover breaks: no runs, none at the start or end
  var blank = /^[\s​ ]*$/;
  var lastWasBr = true;
  Array.from(extra.childNodes).forEach(function (n) {
    if (n.nodeType === 8 || (n.nodeType === 3 && blank.test(n.textContent))) return;
    if (n.nodeName === 'BR') { if (lastWasBr) n.remove(); lastWasBr = true; }
    else lastWasBr = false;
  });
  var end = extra.lastChild;
  while (end && (end.nodeName === 'BR' || end.nodeType === 8 || (end.nodeType === 3 && blank.test(end.textContent)))) {
    var prev = end.previousSibling;
    if (end.nodeName === 'BR') end.remove();
    end = prev;
  }

  // Pitch graphs: the add-on draws small kana (ゅ, ょ) as separate text at fixed spots, adds the
  // particle after the word (an open dot and a kana), and packs it all tight. Join each small kana
  // to the one before it, drop the particle, and redraw the line roomier: high and low rails, a
  // line through the dots, each mora centred under its dot.
  card.querySelectorAll('svg.pitch').forEach(function (svg) {
    var hollow = function (c) { var f = (c.getAttribute('fill') || '').toLowerCase(); return f === 'none' || f === 'transparent' || f === '#fff' || f === '#ffffff' || f === 'white'; };
    var dots = Array.from(svg.querySelectorAll('circle')).filter(function (c) { return !hollow(c); });
    var morae = [];
    svg.querySelectorAll('text').forEach(function (t) {
      var s = t.textContent.trim();
      if (morae.length && /^[ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ]$/.test(s)) morae[morae.length - 1] += s;
      else morae.push(s);
    });
    if (!dots.length || morae.length < dots.length) return;
    morae.length = dots.length;
    var ys = dots.map(function (c) { return parseFloat(c.getAttribute('cy')); });
    var mid = (Math.min.apply(null, ys) + Math.max.apply(null, ys)) / 2;
    var N = dots.length, S = 56, W = S * (N - 1) + 56, hi = 16, lo = 58, x = function (i) { return 28 + i * S; };
    var y = function (i) { return ys[i] > mid ? lo : hi; };
    var g = '<line x1="6" x2="' + (W - 6) + '" y1="' + hi + '" y2="' + hi + '" stroke="#000" stroke-opacity=".10" stroke-dasharray="2 5"/>' +
            '<line x1="6" x2="' + (W - 6) + '" y1="' + lo + '" y2="' + lo + '" stroke="#000" stroke-opacity=".10" stroke-dasharray="2 5"/>' +
            '<polyline fill="none" stroke="#000" stroke-width="2" stroke-linejoin="round" points="' + morae.map(function (m, i) { return x(i) + ',' + y(i); }).join(' ') + '"/>';
    morae.forEach(function (m, i) {
      g += '<circle cx="' + x(i) + '" cy="' + y(i) + '" r="5.5" fill="#000"/><text x="' + x(i) + '" y="102" text-anchor="middle" fill="#000"></text>';
    });
    svg.setAttribute('width', W); svg.setAttribute('height', 116); svg.setAttribute('viewBox', '0 0 ' + W + ' 116');
    svg.style.cssText = 'display:block;margin:0 auto';
    svg.innerHTML = g;
    svg.querySelectorAll('text').forEach(function (t, i) { t.textContent = morae[i]; });
  });

  // the word rows follow the sentence (状態 after 壊滅 in 壊滅状態); a word not in it stays at the end
  var said = text(Array.from(jp.childNodes));
  function at(tr) {
    var w = tr.cells[0].textContent, i = said.indexOf(w), stem = w.replace(/[ぁ-ゖ]+$/, '');
    if (i < 0 && stem) i = said.indexOf(stem);
    return i < 0 ? said.length : i;
  }
  Array.from(rows.rows).sort(function (a, b) { return at(a) - at(b); }).forEach(function (tr) { tr.parentNode.appendChild(tr); });
  // a mined card: each word row becomes a tile under the sentence, side by side (one word: full width). A card with a
  // grammar or note tile too gets them as well, the same as card.js on the computer (容疑 kept the old row)
  // the card is just that word (影響 with えいきょう over it): its line would repeat the word and reading, so only the meaning shows
  var bare = function (s) { return s.replace(/[\s。、.!?！？「」]/g, ''); };
  if (rows.rows.length === 1 && rows.rows[0].cells.length === 3 && bare(said) && bare(said) === bare(rows.rows[0].cells[0].textContent)) {
    var only = document.createElement('div');
    only.className = 'only-mean';
    only.textContent = rows.rows[0].cells[2].textContent.trim().replace(/[;,]\s*$/, '');
    // its reading stays, small over the meaning, unless furigana already shows it on the word
    var rd1 = rows.rows[0].cells[1].textContent.trim();
    if (rd1 && !jp.querySelector('rt')) only.insertAdjacentHTML('afterbegin', '<span class="read">' + esc(rd1) + '</span>');
    rows.rows[0].remove();
    rows.after(only);
  }
  if (rows.rows.length) {
    var wrap = document.createElement('div');
    wrap.className = 'tiles dict';  // one quiet line per word (card-phone.css), not a boxed tile
    Array.from(rows.rows).forEach(function (r) {
      if (r.cells.length !== 3) return;
      var w = r.cells[0].textContent.trim(), rd = r.cells[1].textContent.trim();
      wrap.appendChild(tileEl('Word', '<b>' + esc(w) + '</b><span class="read">' + esc(rd) + '</span>',  // the reading cell even when empty (pomme, go): the three columns stay lined up
        esc(r.cells[2].textContent.trim().replace(/[;,]\s*$/, '')), ''));
      r.remove();
    });
    if (wrap.childNodes.length) rows.after(wrap);
  }
  if (!rows.rows.length) rows.remove();
  if (blank.test(extra.textContent) && !extra.querySelector('img,svg,audio,video')) extra.remove();

  // Furigana as picked on the PC: card-furi.js, which runs before this on both sides

  // A tap on a word in the sentence: its reading and meaning, from the words the PC wrote into this template
  // (helper/phone.py: window.bentoDict, and ahDeinflect from lookup.js). Phones only (class mobile): the PC has its own
  (function () {
    var D = window.bentoDict, sent = jp.querySelector('.sent');
    if (!D || !D.k || !sent || !document.querySelector('.mobile') || !(window.Intl && Intl.Segmenter) || typeof ahDeinflect !== 'function') return;
    var ja = true, L = D;  // L: the words of the sentence's language (Japanese: D itself)
    var say = function (s) { return (D.t || {})[s] || s; };
    var el = function (tag, cls, txt) { var x = document.createElement(tag); x.className = cls; if (txt != null) x.textContent = txt; return x; };
    var text = '', map = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
      return n.parentElement.closest('rt, rp') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    } });
    while (tw.nextNode()) { map.push({ n: tw.currentNode, a: text.length }); text += tw.currentNode.data; }
    // Japanese has kana; any other sentence is the language whose words it has most of (the note type holds them all)
    // a kanji-only Japanese card (影響): Japanese when it has words and there's no Chinese to weigh it against
    if (!/[ぁ-ヺ]/.test(text) && !(/[㐀-鿿]/.test(text) && !(D.o || {}).zh && D.k[text.trim().replace(/[。、！？]$/, '')])) {
      ja = false;
      L = null;
      var best = 0;
      Object.keys(D.o || {}).forEach(function (c) {
        var d = D.o[c], words = c === 'zh' ? [] : Array.from(new Intl.Segmenter(c, { granularity: 'word' }).segment(text));
        var n = c === 'zh' ? (text.match(/[㐀-鿿]/g) || []).filter(function (ch, i, all) { return d.k[ch]; }).length + (/[㐀-鿿]/.test(text) ? 1 : 0)
          : words.filter(function (g) { return g.isWordLike && d.k[g.segment.toLowerCase()]; }).length;
        if (n > best) { best = n; L = d; L.c = c; }
      });
      if (!L) return;  // no words for it: the sentence keeps its taps
    }
    var zh = L.c === 'zh';
    // words in the sentence's script: a Latin word in Japanese, or a number, stays plain text, so AnkiDroid's gestures
    // still work on it
    var segs = Array.from(new Intl.Segmenter(ja ? 'ja' : L.c, { granularity: 'word' }).segment(text)).filter(function (g) {
      return g.isWordLike && (ja ? /[ぁ-ヺ㐀-鿿々]/ : zh ? /[㐀-鿿]/ : /\p{L}/u).test(g.segment);
    });
    // each word a link: AnkiDroid keeps its tap gestures (show answer, rate) off links only. In the bold Jisho link, a span
    map.forEach(function (t) {
      if (t.n.parentElement.closest('.gram')) return;  // grammar keeps its own tap
      var s = t.n.data, end = t.a + s.length, at = t.a, parts = [], link = t.n.parentElement.closest('a');
      segs.forEach(function (g) {
        var a = Math.max(g.index, t.a), b = Math.min(g.index + g.segment.length, end);
        if (a >= b) return;
        if (a > at) parts.push([s.slice(at - t.a, a - t.a)]);
        parts.push([s.slice(a - t.a, b - t.a), g.index, g.segment.length]);
        at = b;
      });
      if (!parts.length) return;
      if (at < end) parts.push([s.slice(at - t.a)]);
      t.n.replaceWith.apply(t.n, parts.map(function (p) {
        if (p.length < 2) return document.createTextNode(p[0]);
        var w = el(link ? 'span' : 'a', 'pw', p[0]);
        if (!link) w.href = '#';
        w.dataset.at = p[1];
        w.dataset.n = p[2];
        return w;
      }));
    });
    // from the tapped word on: the longest text that is a word, or ends like one (飲みます is 飲む)
    function find(a, len) {
      if (!ja && !zh) {  // a word as written, or its end after an apostrophe (l'école is école)
        var w = text.substr(a, len).toLowerCase(), hit = L.k[w] || L.k[w.split(/['’]/).pop()];
        return hit ? { n: len, ids: hit } : null;
      }
      if (zh) {  // the longest word the text from here starts with, as on the PC
        for (var z = Math.min(8, (text.slice(a).match(/^[㐀-鿿]+/) || [''])[0].length); z > 0; z--) if (L.k[text.substr(a, z)]) return { n: z, ids: L.k[text.substr(a, z)] };
        return null;
      }
      var rest = text.slice(a, a + 10), cut = rest.search(/[^ぁ-ゖァ-ヺー㐀-鿿々〆ヵヶ]/);
      rest = cut === 0 ? text.substr(a, len) : cut > 0 ? rest.slice(0, cut) : rest;
      for (var n = rest.length; n > 0; n--) {
        var s = rest.slice(0, n), ids = D.k[s];
        if (!ids) ahDeinflect(s).some(function (b) {
          // JMdict lists a する verb under its noun: 勉強して is 勉強
          ids = D.k[b.base] || (/する$/.test(b.base) && b.base.length > 3 && D.k[b.base.slice(0, -2)]);
          return ids;
        });
        if (ids) return { n: n, ids: ids };
      }
      return null;
    }
    // the reading; with its pitch known, the card's pitch graph instead (the same drawing as the PC's, made smaller):
    // high and low rails, a line through the dots, each mora under its dot. drop: the mora it falls after, 0 none
    function read(r, drop) {
      var mo = r.match(/.[ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ]?/g) || [];
      if (drop == null || !/^[ぁ-ゖァ-ヺー]+$/.test(r) || !mo.length) return el('span', 'ah-read', r);
      // 0 (はな 鼻) and N (はな 花) rise the same way: a hollow dot after them, as on the desktop graph, says what a
      // particle does next: stays high for 0, falls for N
      var N = mo.length, tail = drop === 0 || drop === N ? 1 : 0, S = 34, W = S * (N - 1 + tail) + 34, hi = 9, lo = 33;
      var x = function (i) { return 17 + i * S; };
      var y = function (i) { return (drop === 0 ? i > 0 : drop === 1 ? i === 0 : i > 0 && i < drop) ? hi : lo; };
      var g = '<line x1="3" x2="' + (W - 3) + '" y1="' + hi + '" y2="' + hi + '" stroke="currentColor" stroke-opacity=".18" stroke-dasharray="2 4"/>' +
              '<line x1="3" x2="' + (W - 3) + '" y1="' + lo + '" y2="' + lo + '" stroke="currentColor" stroke-opacity=".18" stroke-dasharray="2 4"/>' +
              '<polyline fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" points="' +
              mo.map(function (m, i) { return x(i) + ',' + y(i); }).join(' ') + '"/>';
      mo.forEach(function (m, i) { g += '<circle cx="' + x(i) + '" cy="' + y(i) + '" r="3.8" fill="currentColor"/><text x="' + x(i) + '" y="60" text-anchor="middle" fill="currentColor"></text>'; });
      if (tail) {
        var py = drop === 0 ? hi : lo;
        g += '<line x1="' + x(N - 1) + '" y1="' + y(N - 1) + '" x2="' + x(N) + '" y2="' + py + '" stroke="currentColor" stroke-width="1.6" stroke-opacity=".45"/>' +
             '<circle cx="' + x(N) + '" cy="' + py + '" r="3.8" fill="none" stroke="currentColor" stroke-width="1.6"/>';
      }
      var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('class', 'ah-pg');
      svg.setAttribute('width', W); svg.setAttribute('height', 66); svg.setAttribute('viewBox', '0 0 ' + W + ' 66');
      svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', r);
      svg.innerHTML = g;
      svg.querySelectorAll('text').forEach(function (t, i) { t.textContent = mo[i]; });
      return svg;
    }
    // pinyin with each syllable in its tone's colour (tones: a digit each, 5 neutral); the marks stay, so colour is
    // never the only cue
    function tones(r, t) {
      var s = el('span', 'ah-read ah-py');
      r.split(' ').forEach(function (p, i) { if (i) s.append(' '); s.append(el('span', 'ah-t' + (t[i] || 5), p)); });
      return s;
    }
    var pop = el('div', 'ah-pop');
    pop.hidden = true;
    pop.setAttribute('aria-live', 'polite');  // screen readers read the meaning when a tap opens it
    jp.after(pop);
    var on = -1;
    sent.addEventListener('click', function (e) {
      var w = e.target.closest && e.target.closest('.pw');
      if (!w) return;
      e.preventDefault();  // not '#', and not Jisho for the bold word: the pop-up links there
      var a = +w.dataset.at, hit = on === a && !pop.hidden ? null : find(a, +w.dataset.n);
      sent.querySelectorAll('.pw.ah-on').forEach(function (x) { x.classList.remove('ah-on'); });
      if (on === a && !pop.hidden) { pop.hidden = true; on = -1; return; }  // a second tap closes it
      on = a;
      var upto = a + (hit ? hit.n : +w.dataset.n);
      sent.querySelectorAll('.pw').forEach(function (x) { if (+x.dataset.at >= a && +x.dataset.at < upto) x.classList.add('ah-on'); });
      pop.textContent = '';
      if (hit) hit.ids.forEach(function (i) {
        var en = L.e[i], item = el('div', 'ah-item'), head = el('div', 'ah-head'), st = el('span', 'ah-stack');
        if (!en) return;
        if (en[5]) st.append(tones(en[1], en[5]));
        else if (en[1] || (ja && en[4] != null)) st.append(read(en[1] || en[0], en[4]));
        st.append(el('span', 'ah-word', en[0]));
        head.append(st);
        if (en[3] & 2) head.append(el('span', 'ah-tag', say('Known')));
        item.append(head);
        if (en[6]) item.append(el('div', 'ah-info', en[6]));  // the form or gender: bebo · 1st person singular present
        item.append(el('div', 'ah-mean', en[2]));
        pop.append(item);
      });
      else pop.append(el('div', 'ah-msg', say('Not in the dictionary.')));
      var word = hit && L.e[hit.ids[0]] ? L.e[hit.ids[0]][0] : text.slice(a, upto);
      // a real link: AnkiDroid and AnkiMobile open it in the browser. Japanese: Jisho; the rest: Wiktionary's section
      var j = el('a', 'ah-jisho', ja ? 'Jisho' : 'Wiktionary');
      j.href = ja ? 'https://jisho.org/search/' + encodeURIComponent(word)
        : 'https://en.wiktionary.org/wiki/' + encodeURIComponent(word) + '#' + encodeURIComponent(L.n.replace(/ /g, '_'));
      j.title = say(ja ? 'Look up on Jisho' : 'More on Wiktionary');
      pop.append(j);
      pop.hidden = false;
    });
  })();
  // phrase breaks where Safari has no auto-phrase: card-clauses.js, which runs before this on both sides
})();
