// Furigana as picked on the PC (window.bentoFuri, helper/phone.py), as prefs.js does there: smart hides a reading
// when every kanji under it is known, off hides them all. Front and back (starter.look). Phones only: the PC has its own
(function () {
  var F = window.bentoFuri;
  if (!F || !document.querySelector('.mobile')) return;
  document.documentElement.classList.toggle('ah-furi-off', F.mode === 'off');
  if (F.mode !== 'smart') return;
  document.querySelectorAll('.e4 ruby').forEach(function (r) {
    var c = r.cloneNode(true);
    c.querySelectorAll('rt, rp').forEach(function (x) { x.remove(); });
    var k = c.textContent.match(/[㐀-鿿]/g);  // 々 repeats the kanji before it, so it doesn't count
    r.classList.toggle('ah-known', !!k && k.every(function (ch) { return F.kanji.indexOf(ch) >= 0; }));
  });
})();
