// One clause per line on AnkiMobile and AnkiDroid, front and back (20/12/2026). Same rule as clause_lines() in
// notes.py, which does it for Anki on PC: a new line after 、 or ， and after ！？。 when more text follows; a tiny
// opener (あ、 うん、) stays with the next clause; the author's own lines (<br>, <div>) are kept. --n (the longest
// clause in letters, ASCII half, furigana not measured) lets card-phone.css size the text so that clause fits a line.
// Then phrase breaks where Safari has no auto-phrase, so a clause that still wraps breaks between words.
(function () {
  var END = '、，！？。!?', CLOSE = END + '」』）)…ー〜～ 　';
  var strip = function (s) { var a = 0, b = s.length; while (a < b && CLOSE.indexOf(s[a]) >= 0) a++; while (b > a && CLOSE.indexOf(s[b - 1]) >= 0) b--; return s.slice(a, b); };
  var texts = function (el) {  // the text nodes a reader sees: furigana (<rt>) left out
    var out = [], tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
      return n.parentElement.closest('rt, rp') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    } });
    while (tw.nextNode()) out.push(tw.currentNode);
    return out;
  };

  function clauses(sent) {
    var vis = [];
    texts(sent).forEach(function (t) { for (var k = 0; k < t.data.length; k++) vis.push([t, k]); });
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
  }

  // Phrase breaks where the browser has no word-break: auto-phrase (AnkiMobile's Safari broke なる|わ, されそ|う): a <wbr>
  // before each word that starts with a kanji, katakana or letter, and keep-all (CSS) keeps the rest whole. Hiragana words
  // (particles, endings) stay with the word before. A phrase wider than the screen still breaks (overflow-wrap: anywhere).
  function phrases(sent) {
    if (!window.Intl || !Intl.Segmenter || (window.CSS && CSS.supports('word-break', 'auto-phrase'))) return;
    var seg = new Intl.Segmenter('ja', { granularity: 'word' }), prev = '', carry = '';
    var KAN = /^[\u4e00-\u9fff\u3005]/, STEM = /[\u4e00-\u9fff\u3005][いきしちひみりぎじびえけせねめれげぜべ]$/;
    // て after a stem kana or straight after one kanji (見て, 来て); で only after a stem kana (読んで), since after a
    // kanji it's the particle (容疑で)
    var TE = /(?:[っんいきしちにひみりぎじびえけせねへめれげぜべ]|[\u4e00-\u9fff])て$|[っんいきしちにひみりぎじびえけせねへめれげぜべ]で$/;
    var AUX = /^(しま|い[るたまな]|お[いくきこ]|み[るたまな]|く[るれ]|き[たまて]|あ[るげ]|もら|ほし)/;
    texts(sent).forEach(function (t) {
      var out = [];
      Array.from(seg.segment(t.data)).forEach(function (s) {
        // the segmenter cuts small (話|し|込|んで), so look at the letters around each piece, across tags too
        var before = (carry + t.data.slice(0, s.index)).slice(-3), after = t.data.slice(s.index), kan = KAN.test(s.segment);
        // ponytail: a kanji word after a hiragana one can split a compound (びしょ|濡れ); a real phrase splitter if it matters
        // kanji straight after kanji is one compound the segmenter split (自画|自賛), and a kanji and one stem kana
        // before more kanji is a compound verb (話し|込む): no break there (the segmenter cuts a verb stem's kana off on
        // its own, 話|し|込; an adjective comes whole, 高い|山, and keeps its break). After a て-form a helper verb (しまう,
        // いる, おく) starts the next phrase, so a long clause breaks there, not at its last letter (が、 alone, 24/12/2026)
        if (prev && (/^[\u4e00-\u9fff\u3005\u30a1-\u30faA-Za-z0-9]/.test(s.segment) && !/^[おご]$/.test(prev) &&
            !(kan && /[\u4e00-\u9fff\u3005]$/.test(before)) && !(kan && prev.length === 1 && STEM.test(before)) ||
            TE.test(before) && AUX.test(after))) out.push(document.createElement('wbr'));
        out.push(document.createTextNode(s.segment));
        prev = s.segment;
      });
      carry = (carry + t.data).slice(-3);
      if (out.some(function (n) { return n.nodeName === 'WBR'; })) t.replaceWith.apply(t, out);
    });
    sent.parentElement.classList.add('phrases');
  }

  // Bento's own note type has no lang (one note type for every language): a sentence with kana is Japanese, so it gets
  // lang="ja" here, for Japanese glyphs and auto-phrase where the browser has it. Chinese (no kana) is left alone.
  // ponytail: an all-kanji Japanese sentence stays unmarked; ask the deck's language if that ever matters
  document.querySelectorAll('.e4 .japanese:not([lang])').forEach(function (j) {
    if (/[\u3041-\u3096\u30a1-\u30fa]/.test(j.textContent)) j.lang = 'ja';
  });
  document.querySelectorAll('.e4 .japanese[lang="ja"] .sent').forEach(function (sent) {
    if (sent.dataset.cl) return;  // phones can run a template script twice on one card
    sent.dataset.cl = '1';
    // a long sentence takes at most about 45% of the window's height (2.2: a line with its furigana), so the meanings
    // under it stay in view (a 160-letter one pushed them off a PC window, 24/12/2026). card-phone.css caps the size
    var len = texts(sent).reduce(function (n, t) { return n + t.data.replace(/\s/g, '').length; }, 0);
    // Settings > Text zooms the card on the PC (--card-z): the size is in the card's own pixels, so divide by it
    var z = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--card-z')) || 1;
    if (len && innerHeight) sent.style.setProperty('--fit', Math.round(Math.sqrt(.45 * innerHeight * (sent.parentElement.clientWidth || innerWidth) / (2.2 * len)) / z) + 'px');
    if (!sent.querySelector('br, div')) clauses(sent);
    phrases(sent);
  });
})();
