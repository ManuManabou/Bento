// A fitted deck's own card (bento_look: notes.shared, Kaishi and other shared decks): find its sentence by the sentence
// field's letters (window.ahSentText) and wrap it in .sent, so the tap look-up and Bento's sentence size reach it.
// The deck's own layout and fields stay as they are. Runs before lookup.js (bento_look's hook comes first).
(function () {
  var box = document.querySelector('.bento-shared'), want = window.ahSentText;
  if (!box || !want || box.querySelector('.sent')) return;
  var SKIP = 'rt, rp, .replay-button, script, style';
  function bare(n) {  // letters as a reader sees them: no readings, buttons or spaces
    if (n.nodeType === 3) return n.data.replace(/\s+/g, '');
    if (n.nodeType !== 1 || n.matches(SKIP)) return '';
    var c = n.cloneNode(true);
    c.querySelectorAll(SKIP).forEach(function (x) { x.remove(); });
    return c.textContent.replace(/\s+/g, '');
  }
  // the deepest element holding the whole sentence (on a FrontSide back, the first time it shows)
  var at = box, down = true;
  while (down) {
    down = false;
    for (var k = 0; k < at.children.length; k++) {
      if (!at.children[k].matches(SKIP) && bare(at.children[k]).indexOf(want) >= 0) { at = at.children[k]; down = true; break; }
    }
  }
  if (at === box && bare(box).indexOf(want) < 0) return;  // not on this side (a reversed card's front)
  // then the shortest run of its nodes that holds it: a template may put the word and the sentence side by side
  var kids = Array.from(at.childNodes), best = null;
  for (var i = 0; i < kids.length; i++) {
    for (var j = i, t = ''; j < kids.length; j++) {
      t += bare(kids[j]);
      if (t.indexOf(want) >= 0) { if (!best || j - i < best[1] - best[0]) best = [i, j]; break; }
    }
  }
  if (!best) return;
  var span = document.createElement('span');
  span.className = want.length > 60 ? 'sent long' : 'sent';  // a paragraph (a deck's welcome card) stays at reading size
  kids[best[0]].before(span);
  kids.slice(best[0], best[1] + 1).forEach(function (n) { span.appendChild(n); });
  // the rows Add to card wrote into the meaning field (notes.row: "案 (あん) = idea") read as quiet word lines
  var walk = document.createTreeWalker(box, NodeFilter.SHOW_TEXT), rows = [];
  while (walk.nextNode()) if (/^\s*\S+ (\([^()]+\) )?= \S/.test(walk.currentNode.data) && !walk.currentNode.parentElement.closest('.sent')) rows.push(walk.currentNode);
  rows.forEach(function (t) { var r = document.createElement('span'); r.className = 'bento-row'; t.replaceWith(r); r.appendChild(t); });
})();
