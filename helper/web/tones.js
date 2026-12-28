// Chinese tone graphs, like Japanese pitch graphs: each syllable's pitch on the five-level scale (1 = 55, 2 = 35,
// 3 = 214, 4 = 51, neutral a short dot), drawn as the word is said. Drawn on the page each time, never kept in a note.
// The pinyin under each contour keeps its dictionary mark; a contour that changed in speech says why on hover.
(function () {
  const bt = (s) => (globalThis.bentoWords || {})[s] || s;
  var SHAPE = { 1: [5, 5], 2: [3, 5], 3: [2, 1, 4], 4: [5, 1] };
  var AFTER = { 1: 2, 2: 3, 3: 4, 4: 1, 5: 2 };  // where a neutral syllable sits, by the tone before it
  var NUM = /[第十百千万零〇两二三四五六七八九]/;  // 一 in a number or 第一 keeps its own tone
  var MARKS = { 1: '\u0304', 2: '\u0301', 3: '\u030c', 4: '\u0300' };
  var W = 60, TOP = 10, STEP = 10, HALF = 16;  // per syllable, as the Japanese graph's 56 per mora

  function tone(s) { return /[1-4]$/.test(s) ? +s.slice(-1) : 5; }

  // numbered pinyin -> tone marks, the same rule as reading.mark in Python: "lu:4" -> "lǜ"
  function mark(syl) {
    var s = syl.toLowerCase().replace(/u:/g, 'ü').replace(/v/g, 'ü'), t = tone(s);
    s = s.replace(/[1-5]$/, '');
    if (MARKS[t]) {
      var i = s.indexOf('a') >= 0 ? s.indexOf('a') : s.indexOf('e') >= 0 ? s.indexOf('e') : s.indexOf('ou') >= 0 ? s.indexOf('o')
        : Math.max(s.lastIndexOf('i'), s.lastIndexOf('o'), s.lastIndexOf('u'), s.lastIndexOf('ü'));
      if (i >= 0) s = s.slice(0, i + 1) + MARKS[t] + s.slice(i + 1);
    }
    return s.normalize('NFC');
  }

  // [{syl, tone (written), said (spoken), why (the hover note, in Bento's language)}]: 不 and 一 first, then 3-3 on what is said
  function spoken(chars, py) {
    var syls = String(py || '').trim().split(/\s+/).filter(Boolean), ch = Array.from(chars || '');
    var out = syls.map(function (s) { var t = tone(s); return { syl: s, tone: t, said: t, why: '' }; });
    out.forEach(function (o, i) {
      var next = out[i + 1];
      if (!next || next.tone === 5) return;
      if (ch[i] === '不' && o.tone === 4 && next.tone === 4) { o.said = 2; o.why = bt('Said as 2nd tone before a 4th tone'); }
      if (ch[i] === '一' && o.tone === 1 && !NUM.test(ch[i - 1] || '')) {
        if (next.tone === 4) { o.said = 2; o.why = bt('Said as 2nd tone before a 4th tone'); }
        else { o.said = 4; o.why = bt('Said as 4th tone before a 1st, 2nd or 3rd tone'); }
      }
    });
    out.forEach(function (o, i) {
      var next = out[i + 1];
      if (next && o.said === 3 && next.said === 3) { o.said = 2; o.why = bt('Said as 2nd tone before another 3rd'); }
    });
    return out;
  }

  // drawn like the Japanese pitch graph (card.js): ink on two dashed rails, a dot where each syllable's pitch starts,
  // turns and ends, the pinyin centred under it. Between syllables only a faint join, so 学习 doesn't read as a dip.
  // Ink, not tone colours: nothing to learn first
  function y(level) { return TOP + (5 - level) * STEP; }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }

  function svg(chars, py) {
    var said = spoken(chars, py), w = Math.max(W * said.length, W), g = '', last = null, LOW = y(1);
    g += '<line class="ah-rail" x1="4" x2="' + (w - 4) + '" y1="' + y(5) + '" y2="' + y(5) + '"/>' +
         '<line class="ah-rail" x1="4" x2="' + (w - 4) + '" y1="' + LOW + '" y2="' + LOW + '"/>';
    said.forEach(function (s, i) {
      var cx = W * i + W / 2, shape = SHAPE[s.said], pts;
      pts = shape ? shape.map(function (lv, k) { return [cx - HALF + 2 * HALF * k / (shape.length - 1), y(lv)]; })
        : [[cx, y(i ? AFTER[said[i - 1].said] : 3)]];
      var join = last ? '<line class="ah-join" x1="' + last[0] + '" y1="' + last[1] + '" x2="' + pts[0][0] + '" y2="' + pts[0][1] + '"/>' : '';
      var line = pts.length > 1 ? '<polyline points="' + pts.map(function (p) { return p[0] + ',' + p[1]; }).join(' ') + '"/>' : '';
      var dots = pts.map(function (p) { return '<circle cx="' + p[0] + '" cy="' + p[1] + '" r="' + (shape ? 4.5 : 3.5) + '"/>'; }).join('');
      g += join + '<g data-tone="' + s.said + '">' + (s.why ? '<title>' + esc(s.why) + '</title>' : '') + line + dots +
           '<text' + (s.why ? ' class="ah-sandhi"' : '') + ' x="' + cx + '" y="' + (LOW + 27) + '">' + esc(mark(s.syl)) + '</text></g>';
      last = pts[pts.length - 1];
    });
    var h = LOW + 36;
    return '<svg class="ah-tone" width="' + w + '" height="' + h + '" viewBox="0 0 ' + w + ' ' + h + '" role="img" aria-label="' +
      esc(said.map(function (s) { return mark(s.syl); }).join(' ')) + '">' + g + '</svg>';
  }

  // one syllable: no graph (null). A lone contour over two bare rails read as a stray row of dots, and the
  // pinyin beside the word already gives the tone (shū)
  function node(chars, py) {
    if (spoken(chars, py).length < 2) return null;
    var d = document.createElement('div');
    d.className = 'ah-tw';
    d.innerHTML = svg(chars, py);
    return d;
  }

  // the card's bold words (window.ahTones from Python): each graph goes in that word's tile, else in one row under the sentence
  function card() {
    var words = window.ahTones || [], box = null;
    words.forEach(function (it) {
      var tile = Array.from(document.querySelectorAll('.tiles .lesson .pat b')).find(function (b) { return b.textContent.trim() === it.w; });
      var one = node(it.w, it.p);
      if (!one) return;  // one syllable: no graph, and no empty row under the sentence either
      if (tile) {  // the graph's pinyin is the reading: the tile's own goes (kept empty, so the columns stay lined up)
        var rd = tile.closest('.lesson').querySelector('.read');
        if (rd) rd.textContent = '';
        tile.closest('.lesson').appendChild(one);
        return;
      }
      if (!box) {
        var sent = document.querySelector('.e4.back .japanese') || Array.from(document.querySelectorAll('b, strong')).find(function (b) {
          var c = b.cloneNode(true);
          c.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
          return c.textContent.trim() === it.w;
        });
        if (!sent) return;
        var block = sent.classList && sent.classList.contains('japanese') ? sent : (sent.closest('div, p, li, td') || sent.parentNode);
        box = document.createElement('div');
        box.className = 'ah-tones';
        block.after(box);
      }
      one.insertAdjacentHTML('afterbegin', '<span class="ah-tw-w">' + esc(it.w) + '</span>');
      box.appendChild(one);
    });
  }

  window.ahTone = { spoken: spoken, svg: svg, mark: mark, node: node, card: card };
  if (typeof document !== 'undefined' && document) card();
})();
