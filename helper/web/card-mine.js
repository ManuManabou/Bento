// A card of the person's own note type on a phone (Sentence Farming, Kaishi...): their layout stays exactly as it is.
// Find the sentence by its letters, as shared.js does on the PC: window.bentoDict.s holds the start of each sentence
// of this note type (helper/phone.py), the longest one on the card wins. Then its grammar marks and word taps
(function () {
  var D = window.bentoDict;
  if (!D || !D.s || !document.querySelector('.mobile') || typeof bentoTaps !== 'function') return;
  document.documentElement.classList.add('bento-mine');  // card-mine.css: the pop-up's look
  var SKIP = 'rt, rp, .replay-button, script, style, template, .ah-pop, .gram-note';
  function bare(n) {  // letters as a reader sees them: no readings, buttons or spaces
    if (n.nodeType === 3) return n.data.replace(/\s+/g, '');
    if (n.nodeType !== 1 || n.matches(SKIP)) return '';
    var c = n.cloneNode(true);
    c.querySelectorAll(SKIP).forEach(function (x) { x.remove(); });
    return c.textContent.replace(/\s+/g, '');
  }
  var all = bare(document.body), want = '';
  D.s.forEach(function (p) { if (p.length > want.length && all.indexOf(p) >= 0) want = p; });
  if (!want) return;  // a card Bento hasn't seen yet (it gets its words after the computer's next sync)
  // the deepest element holding the sentence's start (on a FrontSide back, the first time it shows)
  var at = document.body, down = true;
  while (down) {
    down = false;
    for (var k = 0; k < at.children.length; k++) {
      if (!at.children[k].matches(SKIP) && bare(at.children[k]).indexOf(want) >= 0) { at = at.children[k]; down = true; break; }
    }
  }
  // a sentence all in bold or one ruby: the line it sits on, so the pop-up opens under the line, not mid-line
  while (/^(B|STRONG|I|EM|U|RUBY|RB|A|FONT|SPAN)$/.test(at.tagName) && at.parentElement !== document.body) at = at.parentElement;
  // a container that holds more than the sentence (#qa with a stock Basic card, scripts and styles in it): wrap only
  // the sentence's line, from the nodes that hold its start up to the next line break or block
  if (at === document.body || at.id === 'qa' || at.querySelector('script, style, template, hr')) {
    var BLOCK = /^(BR|HR|DIV|P|SCRIPT|STYLE|TEMPLATE|TABLE|UL|OL|H[1-6])$/;
    var stop = function (n) { return n.nodeType === 1 && BLOCK.test(n.tagName); };
    var kids = Array.from(at.childNodes), best = null;
    for (var i = 0; i < kids.length; i++) {  // the shortest run of nodes holding the start, as shared.js does
      for (var j = i, t = ''; j < kids.length && !stop(kids[j]); j++) {
        t += bare(kids[j]);
        if (t.indexOf(want) >= 0) { if (!best || j - i < best[1] - best[0]) best = [i, j]; break; }
      }
    }
    if (!best) return;
    while (best[1] + 1 < kids.length && !stop(kids[best[1] + 1])) best[1]++;  // then on to the end of its line
    var line = document.createElement('span');
    line.className = 'bento-line';
    kids[best[0]].before(line);
    kids.slice(best[0], best[1] + 1).forEach(function (n) { line.appendChild(n); });
    at = line;
  }
  bentoTaps(document.body, at, at);
})();
