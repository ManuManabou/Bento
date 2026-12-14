// The Bento back-side layout (rows, audio beside the sentence), same as the card template back.html.
(function () {
  var card = document.querySelector('.e4.back');
  if (!card) return;
  var jp = card.querySelector('.japanese');
  var rows = card.querySelector('.rows');
  var extra = card.querySelector('.extra');
  var LINE = /^(\S+?)\s*[=＝]?\s*[（(]\s*([ぁ-んァ-ヶー・ ]+?)\s*[）)]\s*[=＝:：]?\s*(.*)$/;
  // no reading (other languages): "pomme = apple", same as PLAIN in notes.py
  var PLAIN = /^([^\s=＝()（）]+)\s+[=＝]()\s+(.+)$/;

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
    a.title = 'Look up on Jisho';
    b.replaceWith(a);
    a.appendChild(b);
  });

  // The first audio button sits beside the sentence
  var play = extra.querySelector('.replay-button');
  if (play && !jp.querySelector('.replay-button')) jp.appendChild(play);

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
    var m = text(lines[i]).match(LINE) || text(lines[i]).match(PLAIN);
    if (!m) continue;
    var meaning = m[3];
    if (!meaning) {
      var j = i + 1;
      while (j < lines.length && plain(lines[j]) && !text(lines[j])) j++;
      if (j < lines.length && plain(lines[j]) && !LINE.test(text(lines[j])) && !PLAIN.test(text(lines[j]))) {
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
  if (!rows.rows.length) rows.remove();
  if (blank.test(extra.textContent) && !extra.querySelector('img,svg,audio,video')) extra.remove();
})();
