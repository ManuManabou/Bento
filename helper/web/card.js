// The Bento back-side layout (rows, audio beside the sentence), same as the card template back.html.
(function () {
  var card = document.querySelector('.e4.back');
  if (!card) return;
  var jp = card.querySelector('.japanese');
  var rows = card.querySelector('.rows');
  var extra = card.querySelector('.extra');
  var LINE = /^(\S+?)\s*[=＝]?\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]\s*[=＝:：]?\s*(.*)$/;
  // no reading (other languages): "pomme = apple", same as PLAIN in notes.py
  // a word may be up to four spaced words of letters (đi bộ, se coucher)
  var PLAIN = /^([^\s=＝()（）]+|[\p{L}\p{M}]+(?: [\p{L}\p{M}]+){1,3})\s+[=＝]()\s+(.+)$/u;
  // a romanised reading (Chinese pinyin, Korean, Russian): "你好 (nǐ hǎo) = hello", same as ROMAN in notes.py
  var ROMAN = /^(\S+?)\s*[（(]\s*([^()（）]+?)\s*[）)]\s*[=＝]\s*(.+)$/;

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
      // the word stays a row, unseen, for the tap popup: it finds the card's own word in the rows
      var vr = rows.insertRow();
      vr.style.display = 'none';
      [hw ? hw[1] : ht, hw ? hw[2] : '', md.textContent.trim()].forEach(function (x, k) {
        var td = vr.insertCell();
        td.className = ['w', 'r', 'm'][k];
        td.textContent = x;
      });
      hd.remove();
      md.remove();
    }
  }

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
    if (!plain(lines[i])) continue;
    var m = text(lines[i]).match(LINE) || text(lines[i]).match(PLAIN) || text(lines[i]).match(ROMAN);
    if (!m) continue;
    var meaning = m[3];
    if (!meaning) {
      var j = i + 1;
      while (j < lines.length && plain(lines[j]) && !text(lines[j])) j++;
      if (j < lines.length && plain(lines[j]) && !LINE.test(text(lines[j])) && !PLAIN.test(text(lines[j])) && !ROMAN.test(text(lines[j]))) {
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
  // a mined card: each word row becomes a tile under the sentence, side by side (one word: full width). The rows stay,
  // unseen, for the tap popup: it finds the card's own words in them. A card with a grammar or note tile too gets its
  // word tiles above it (容疑 with the わ note kept the old row, 20/12/2026)
  var shown = Array.from(rows.rows).filter(function (r) { return r.style.display !== 'none' && r.cells.length === 3; });
  // the card is just that word (影響 with えいきょう over it): its line would repeat the word and reading, so only the meaning shows
  var bare = function (s) { return s.replace(/[\s。、.!?！？「」]/g, ''); };
  if (shown.length === 1 && bare(said) && bare(said) === bare(shown[0].cells[0].textContent)) {
    var only = document.createElement('div');
    only.className = 'only-mean';
    only.textContent = shown[0].cells[2].textContent.trim().replace(/[;,]\s*$/, '');
    // its reading stays, small over the meaning, unless furigana already shows it on the word
    var rd1 = shown[0].cells[1].textContent.trim();
    if (rd1 && !jp.querySelector('rt')) only.insertAdjacentHTML('afterbegin', '<span class="read">' + esc(rd1) + '</span>');
    shown[0].style.display = 'none';
    rows.after(only);
    shown = [];
  }
  if (shown.length) {
    var wrap = document.createElement('div');
    wrap.className = 'tiles';  // a framed Word tile per word, side by side, like a lesson card's (every language, 30/12/2026)
    shown.forEach(function (r) {
      var w = r.cells[0].textContent.trim(), rd = r.cells[1].textContent.trim();
      wrap.appendChild(tileEl('Word', '<b>' + esc(w) + '</b><span class="read">' + esc(rd) + '</span>',  // the reading cell even when empty (pomme, go): the three columns stay lined up
        esc(r.cells[2].textContent.trim().replace(/[;,]\s*$/, '')), ''));
      r.style.display = 'none';
    });
    rows.after(wrap);
  }
  if (!rows.rows.length) rows.remove();
  else if (Array.from(rows.rows).every(function (r) { return r.style.display === 'none'; })) rows.style.display = 'none';  // only the vocab word's unseen row
  if (blank.test(extra.textContent) && !extra.querySelector('img,svg,audio,video')) extra.remove();

  // the card fits the window it is in. The sentence stays where the question had it for as long as it can: first the
  // answer under it steps down in size (to 70%), then the picture moves beside the words, then the sentence moves up,
  // and only then does the whole card step down (never under 70%: then it scrolls)
  function over() {
    return [].some.call(card.children, function (c) { return c.offsetHeight && c.getBoundingClientRect().bottom + scrollY > innerHeight; });
  }
  function fit() {
    var rest = [].filter.call(card.children, function (c) { return c !== jp; });
    card.classList.remove('side');
    card.style.zoom = card.style.minHeight = card.style.paddingTop = '';
    rest.forEach(function (c) { c.style.zoom = ''; });
    if (innerWidth <= 600 || !over()) return;
    for (var z = .95; z >= .7 && over(); z -= .05) rest.forEach(function (c) { c.style.zoom = z; });
    if (!over()) return;
    rest.forEach(function (c) { c.style.zoom = ''; });
    if (innerWidth >= 900 && card.querySelector('.extra img')) card.classList.add('side');
    for (z = .95; z >= .7 && over(); z -= .05) rest.forEach(function (c) { c.style.zoom = z; });
    if (!over()) return;
    card.style.paddingTop = '24px';
    for (z = .95; z >= .7 && over(); z -= .05) {
      card.style.zoom = z;
      card.style.minHeight = 'calc(90vh / var(--card-z, 1) / ' + z + ')';
    }
  }
  fit();
  card.querySelectorAll('.extra img').forEach(function (i) { i.addEventListener('load', fit); });
  if (!window.ahFitOn) { window.ahFitOn = true; addEventListener('resize', function () { window.ahFit(); }); }
  window.ahFit = fit;
})();
