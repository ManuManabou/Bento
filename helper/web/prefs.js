// Bento Helper settings on the page: furigana and the JLPT tile. They're picked in Bento's Settings (theme/settings.js).
// Loaded on the deck list, the deck page and both sides of a review. window.ahCfg holds only the settings that
// fit this page (Python decides: Japanese ones only with a Japanese deck); window.ahKanji is the known kanji.

// <furigana> Smart furigana: a reading steps aside when every kanji under it is known (Kanji Grid's data).
function ahKnownBase(base, known) {
  var k = base.match(/[㐀-鿿]/g);  // 々 just repeats the kanji before it, so it doesn't count
  return !!k && k.every(function (ch) { return known.indexOf(ch) >= 0; });
}
// </furigana>

// Furigana off: no readings; smart: only over kanji not known yet; all (or not a Japanese deck): as written on the note.
// JLPT off hides the tile on the deck page; Next best off hides its line and Study these; Leeches off, that section.
function ahApply() {
  var cfg = window.ahCfg || {}, mode = cfg.furigana || 'all', known = window.ahKanji || '';
  document.documentElement.classList.toggle('ah-furi-off', mode === 'off');
  document.documentElement.classList.toggle('ah-jlpt-off', cfg.jlpt === 'off');
  document.documentElement.classList.toggle('ah-next-off', cfg.nextbest === 'off');
  document.documentElement.classList.toggle('ah-leech-off', cfg.leeches === 'off');
  var ans = document.getElementById('answer');
  document.querySelectorAll('ruby').forEach(function (r) {
    var c = r.cloneNode(true);
    c.querySelectorAll('rt, rp').forEach(function (x) { x.remove(); });
    // Below the answer line of a card Bento can't redraw, a reading stays: on a vocab card it's the answer itself
    var answer = ans && !r.closest('.e4') && (ans.compareDocumentPosition(r) & Node.DOCUMENT_POSITION_FOLLOWING);
    r.classList.toggle('ah-answer', !!answer);  // furigana off leaves these too
    r.classList.toggle('ah-known', mode === 'smart' && !answer && ahKnownBase(c.textContent, known));
  });
}
ahApply();
