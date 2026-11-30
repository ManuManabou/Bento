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

  // Pitch graphs: the add-on draws small kana (ゅ, ょ) as separate text at fixed spots.
  // Join each to the kana before it and centre every mora under its dot.
  card.querySelectorAll('svg.pitch').forEach(function (svg) {
    var dots = svg.querySelectorAll('circle[r="5"]');
    var morae = [];
    svg.querySelectorAll('text').forEach(function (t) {
      if (morae.length && /^[ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ]$/.test(t.textContent.trim())) {
        morae[morae.length - 1].textContent += t.textContent.trim();
        t.remove();
      } else morae.push(t);
    });
    if (morae.length > dots.length) return;
    morae.forEach(function (t, i) {
      t.setAttribute('x', dots[i].getAttribute('cx'));
      t.setAttribute('text-anchor', 'middle');
      t.removeAttribute('style');
    });
  });

  if (!rows.rows.length) rows.remove();
  if (blank.test(extra.textContent) && !extra.querySelector('img,svg,audio,video')) extra.remove();
})();
