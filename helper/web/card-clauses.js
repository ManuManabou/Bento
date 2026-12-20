// One clause per line on AnkiMobile and AnkiDroid, front and back (Manu, 20/12/2026). Same rule as clause_lines() in
// notes.py, which does it for Anki on PC: a new line after 、 or ， and after ！？。 when more text follows; a tiny
// opener (あ、 うん、) stays with the next clause; the author's own lines (<br>, <div>) are kept. --n (the longest
// clause in letters, ASCII half, furigana not measured) lets card-phone.css size the text so that clause fits a line.
(function () {
  var END = '、，！？。!?', CLOSE = END + '」』）)…ー〜～ 　';
  var strip = function (s) { var a = 0, b = s.length; while (a < b && CLOSE.indexOf(s[a]) >= 0) a++; while (b > a && CLOSE.indexOf(s[b - 1]) >= 0) b--; return s.slice(a, b); };
  document.querySelectorAll('.e4 .japanese[lang="ja"] .sent').forEach(function (sent) {
    if (sent.dataset.cl || sent.querySelector('br, div')) return;
    sent.dataset.cl = '1';
    var vis = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
      return n.parentElement.closest('rt, rp') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    } });
    while (tw.nextNode()) for (var k = 0; k < tw.currentNode.data.length; k++) vis.push([tw.currentNode, k]);
    var text = vis.map(function (v) { return v[0].data[v[1]]; }).join(''), cuts = [], start = 0;
    for (var j = 0; j < text.length; j++) {
      if (END.indexOf(text[j]) >= 0 && j + 1 < text.length && CLOSE.indexOf(text[j + 1]) < 0 &&
          strip(text.slice(start, j)).length > 2 && strip(text.slice(j + 1))) { cuts.push(j); start = j + 1; }
    }
    if (!cuts.length) return;
    var edges = [0].concat(cuts.map(function (c) { return c + 1; }), [text.length]), n = 0;
    for (var e = 1; e < edges.length; e++) {
      var w = 0, s = text.slice(edges[e - 1], edges[e]).trim();
      for (var c = 0; c < s.length; c++) w += s.charCodeAt(c) < 128 ? .55 : 1;
      n = Math.max(n, Math.ceil(w - 1e-9));
    }
    cuts.reverse().forEach(function (j) {  // back to front, so the earlier positions still hold
      var node = vis[j][0], rest = node.splitText(vis[j][1] + 1), br = document.createElement('br');
      br.className = 'cl';
      node.parentNode.insertBefore(br, rest);
    });
    // shrink only when that makes the longest clause fit (CSS caps it at 15% smaller); a phone too narrow for it keeps
    // the normal size, and the long clause wraps at a phrase
    var base = parseFloat(getComputedStyle(sent.parentElement).fontSize), room = Math.min(1500, innerWidth * .94) - 32;
    if (room / n >= .85 * base) sent.style.setProperty('--n', n);
  });
})();
