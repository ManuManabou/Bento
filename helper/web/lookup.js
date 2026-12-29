// <deinflect> Undo Japanese verb and adjective endings, Yomitan style: 持っていき → 持つ (て-form + ていく + stem).
// Returns [{base, why:[...]}], fewest steps first. Only dictionary forms (verbs, い-adjectives) come back.
function ahDeinflect(word) {
  // ワカッタ undoes as わかった: the rules are hiragana. Only for all-katakana words: ツラかった keeps its stem as written
  var kata = /^[ァ-ヶー]+$/.test(word);
  if (kata) word = word.replace(/[ァ-ヶ]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0x60); });
  var V1 = 1, V5 = 2, VK = 4, VS = 8, ADJ = 16, TE = 32, STEM = 64, FIN = 128, DICT = 31;
  var R = ahDeinflect.rules;
  if (!R) {
    R = ahDeinflect.rules = [];
    var r = function (i, o, it, ot, why) { R.push([i, o, it, ot, why]); };
    var U = 'うくぐすつぬぶむる', A = 'わかがさたなばまら', I = 'いきぎしちにびみり', E = 'えけげせてねべめれ', O = 'おこごそとのぼもろ';
    // ざる, ねば, ぬ: the written-language negatives (言わざるを得ない, 報いねばならぬ, 気づかぬ)
    var NEG = ['ない', 'ないで', 'なかった', 'なくて', 'なければ', 'ず', 'ざる', 'ざれ', 'ねば', 'ぬ'];
    for (var x = 0; x < 9; x++) {
      r(I[x], U[x], STEM, V5, 'stem');
      NEG.forEach(function (s) { r(A[x] + s, U[x], FIN | TE, V5, 'negative'); });
      r(A[x] + 'れる', U[x], V1, V5, 'passive');
      r(A[x] + 'せる', U[x], V1, V5, 'causative');
      r(E[x] + 'る', U[x], V1, V5, 'potential');
      r(E[x] + 'ば', U[x], FIN, V5, 'if');
      r(O[x] + 'う', U[x], FIN, V5, "let's");
      r(A[x] + 'しめる', U[x], V1, V5, 'made to (classical)');  // 言わしめる
      r(A[x] + 'しむ', U[x], FIN, V5, 'made to (classical)'); r(A[x] + 'しむる', U[x], FIN, V5, 'made to (classical)');
      r(A[x] + 'る', U[x], FIN, V5, 'passive (classical)'); r(A[x] + 'るる', U[x], FIN, V5, 'passive (classical)');  // 許さる
    }
    // 書くまい, 食べまい: won't; せず, せしめる: する's written forms; 命ずる, 存ずる: ずる verbs (命ぜられ, 存じ, 断ぜず)
    r('まい', '', FIN, V1 | V5 | VK | VS, 'surely not'); r('まい', 'る', FIN, V1, 'surely not');
    r('せず', 'する', FIN | TE, VS, 'negative'); r('せしめる', 'する', V1, VS, 'made to (classical)');
    r('ぜず', 'ずる', FIN | TE, VS, 'negative'); r('ぜられる', 'ずる', V1, VS, 'passive');  // 存じ, 命じ: JMdict lists the じる verbs too
    r('ぜよ', 'ずる', FIN, VS, 'command'); r('ぜぬ', 'ずる', FIN, VS, 'negative');
    // 美しき, 遠し, 美しかろう, 多からず: written-language adjective endings
    r('き', 'い', FIN, ADJ, 'classical'); r('し', 'しい', FIN, ADJ, 'classical');
    // ごとき, なき: ごとし, なし. Not し → い (furigana reads 躊躇し|た cut short: 躊躇い) nor から → い (立場から)
    r('き', 'し', FIN, ADJ, 'classical');
    r('ぜらる', 'ずる', FIN, VS, 'passive (classical)'); r('ぜらるる', 'ずる', FIN, VS, 'passive (classical)');
    r('るる', 'れる', FIN, V1, 'classical');  // 流るる
    r('かろう', 'い', FIN, ADJ, 'probably'); r('からず', 'い', FIN, ADJ, 'negative'); r('かれ', 'い', FIN, ADJ, 'classical');
    // Spoken short forms. わかんねえ → わかんない → わからない → わかる
    r('ねえ', 'ない', FIN, FIN | ADJ, 'casual'); r('ねー', 'ない', FIN, FIN | ADJ, 'casual');
    r('んない', 'らない', FIN, FIN | ADJ, 'casual');
    r('なきゃ', 'ない', FIN, FIN | ADJ, 'have to'); r('なくちゃ', 'ない', FIN, FIN | ADJ, 'have to');
    // してんの, 読んでんだ. Only before の/だ/な: してん alone is 支店
    ['の', 'だ', 'な'].forEach(function (s) { r('てん' + s, 'てる', FIN, V1, 'casual'); r('でん' + s, 'でる', FIN, V1, 'casual'); });
    // 知らん, 行かん. Not さん: 高木さん is a name
    for (x = 0; x < 9; x++) if (A[x] !== 'さ') r(A[x] + 'ん', U[x], FIN, V5, 'negative');
    r('', 'る', STEM, V1, 'stem');
    NEG.forEach(function (s) { r(s, 'る', FIN | TE, V1, 'negative'); r('し' + s, 'する', FIN | TE, VS, 'negative'); r('こ' + s, 'くる', FIN | TE, VK, 'negative'); });
    // 読まされる, 待たされる: the short causative-passive (読ませられる)
    for (x = 0; x < 9; x++) r(A[x] + 'される', U[x], V1, V5, 'made to');
    r('られる', 'る', V1, V1, 'passive'); r('させる', 'る', V1, V1, 'causative');
    r('れば', 'る', FIN, V1, 'if'); r('よう', 'る', FIN, V1, "let's");
    r('し', 'する', STEM, VS, 'stem'); r('される', 'する', V1, VS, 'passive'); r('させる', 'する', V1, VS, 'causative');
    r('すれば', 'する', FIN, VS, 'if'); r('しよう', 'する', FIN, VS, "let's");
    r('き', 'くる', STEM, VK, 'stem');
    [['て', 'で', 'て-form', TE], ['た', 'だ', 'past', FIN], ['たら', 'だら', 'if', FIN], ['たり', 'だり', '-tari', FIN]].forEach(function (e) {
      var t = e[0], d = e[1], why = e[2], it = e[3];
      ['う', 'つ', 'る', 'く'].forEach(function (u) { r('っ' + t, u, it, V5, why); });  // く: 行って
      r('い' + t, 'く', it, V5, why); r('い' + d, 'ぐ', it, V5, why); r('し' + t, 'す', it, V5, why);
      ['む', 'ぶ', 'ぬ'].forEach(function (u) { r('ん' + d, u, it, V5, why); });
      r(t, 'る', it, V1, why); r('し' + t, 'する', it, VS, why); r('き' + t, 'くる', it, VK, why);
    });
    // helpers after the て-form: 持って + いく
    [['いる', V1], ['る', V1], ['いく', V5], ['く', V5], ['くる', VK], ['しまう', V5], ['おく', V5], ['ある', V5],
     ['みる', V1], ['あげる', V1], ['くれる', V1], ['もらう', V5], ['いただく', V5], ['おる', V5], ['いらっしゃる', V5]].forEach(function (a) {
      r('て' + a[0], 'て', a[1], TE, 'て' + a[0]); r('で' + a[0], 'で', a[1], TE, 'て' + a[0]);
    });
    r('ちゃう', 'て', V5, TE, 'てしまう'); r('じゃう', 'で', V5, TE, 'てしまう'); r('とく', 'て', V5, TE, 'ておく'); r('どく', 'で', V5, TE, 'ておく');
    // -すぎる: 食べすぎ (verb stem), 図太すぎ (adjective)
    r('すぎる', '', V1, STEM, 'too much'); r('すぎる', 'い', V1, ADJ, 'too much');
    ['ます', 'ました', 'ません', 'ませんでした', 'ましょう', 'まして'].forEach(function (s) { r(s, '', FIN | TE, STEM, 'polite'); });
    ['たい', 'たかった', 'たくない', 'たくて'].forEach(function (s) { r(s, '', FIN | TE, STEM, 'want to'); });
    // -そう: 吐きそう (verb stem), 楽しそう (adjective)
    ['そう', 'そうな', 'そうに'].forEach(function (s) { r(s, '', FIN | TE, STEM, 'looks like'); r(s, 'い', FIN | TE, ADJ, 'looks like'); });
    [['かった', 'past'], ['くない', 'negative'], ['くなかった', 'negative'], ['くて', 'て-form'], ['く', 'adverb'], ['ければ', 'if']].forEach(function (a) {
      r(a[0], 'い', FIN | TE, ADJ, a[1]);
    });
  }
  var out = [], seen = {}, q = [{ w: word, t: 255, why: [] }];
  while (q.length) {
    var c = q.shift();
    if (c.why.length && (c.t & DICT) && !out.some(function (o) { return o.base === c.w; })) out.push({ base: c.w, why: c.why });
    if (c.why.length >= 6) continue;
    R.forEach(function (x) {
      // a rule never eats the whole word, except した and して: those are する
      // a bare し is not する, but し|ました is: once an ending is undone, the whole may go
      var whole = c.w.length === x[0].length && !(x[1] === 'する' && (x[0].length > 1 || c.why.length));
      if (!(c.t & x[2]) || c.w.length < x[0].length || whole || c.w.slice(c.w.length - x[0].length) !== x[0]) return;
      // っ undoes to く only in 行く (行って): 切った is 切る, never 聞く
      if (x[1] === 'く' && x[0][0] === 'っ' && !/(?:行|逝|往|い)$/.test(c.w.slice(0, c.w.length - x[0].length))) return;
      var w = c.w.slice(0, c.w.length - x[0].length) + x[1], key = w + '|' + x[3];
      if (seen[key]) return;
      seen[key] = 1;
      q.push({ w: w, t: x[3], why: c.why.concat(x[4]) });
    });
  }
  return kata ? out.filter(function (o) { return o.why.join() !== 'stem'; }) : out;
}

// Join a kanji word with the kana segments after it when the ending undoes to a dictionary form.
// Cuts at any kana, not just segment edges: the segmenter gives 諦|め|たん|だ, and the word is 諦めた.
// Returns {text, bases, rest} (rest: the kana left over, a lone ん kept with what follows), or null.
// name endings too: 高木さん is 高木, not a verb stem 高木さ(る)
var AH_NOJOIN = ['が', 'を', 'は', 'へ', 'と', 'も', 'の', 'や', 'か', 'から', 'まで', 'より', 'ね', 'よ', 'な', 'に', 'なん', 'として',
  'さん', 'さま', 'ちゃん', 'くん', 'たち',
  // grammar words the segmenter keeps whole: 性|という is not 性とい|う, 局面|において not 局面に|おいて
  'という', 'といった', 'といって', 'において', 'における', 'について', 'による', 'により', 'によって', 'によれば',
  'にとって', 'に対して', 'に対する', 'に関して', 'に関する', 'とか', 'など', 'ほど', 'ので', 'のに', 'けど', 'けれど',
  'ならでは', 'ながら', 'ばかり', 'だけ', 'すら', 'こそ', 'ずつ'];  // not しか, さえ: 話しかける, 押さえる
function ahJoin(word, run) {
  if (word === '何') return null;  // never a verb stem: 何してんの is 何 + してんの, not 何(す)
  // a particle can't start the ending; で/だ only after ん/い (読んで, 泳いだ)
  var first = run[0] || '', tail = run.join('');
  // ご査収|いただけ: an honorific noun takes いただく/いたす, not a verb ending. With ご/お only a する form joins (ご心配|して)
  if (/^[ごお御]/.test(word) ? !/^[しさすせ]/.test(first) : /^[㐀-鿿]{2,}$/.test(word) && /^いた[だしす]/.test(tail)) return null;
  // か is also a verb ending: 聞か|ない, 浮か|んで (not 何か|ある)
  var kaVerb = first === 'か' && /^か(な[いかく]|ん[でだ])/.test(tail);
  var max = (/^[でだ]/.test(first) ? !/[んい]$/.test(word) : !kaVerb && AH_NOJOIN.indexOf(first) >= 0) ? 0 : tail.length;
  var stem = word.replace(/[ぁ-ゖ]+$/, ''), edges = [], at0 = 0;
  run.forEach(function (s) { edges.push(at0 += s.length); });
  for (var n = max; n >= 0; n--) {
    var text = word + tail.slice(0, n);
    if (text === stem) break;  // a bare kanji word has no ending to undo
    if (/^ださ/.test(tail.slice(n))) continue;  // 退いて|ください: that く is ください's, not ていく's
    if (/^[ぁぃぅぇぉっゃゅょゎ]/.test(tail.slice(n))) continue;  // never cut before a small kana: 食べち|ゃ, 寝てば|っかり
    // Cutting inside a segment for a bare stem makes up a verb: 局面に|おいて (局面ぬ), 立場か|らすれば (立場かる),
    // 貴社ます|ます (貴社る). Real stems split like that are kanji + kana (諦|め|たん|だ), not a kanji noun.
    var inside = edges.indexOf(n) < 0;
    var bases = ahDeinflect(text).filter(function (b) {
      if (inside && word === stem && stem.length > 1 && (b.why.join() === 'stem' || b.base === stem + 'る')) return false;
      return b.base.indexOf(stem) === 0 && (b.base.length - stem.length <= 2 || /[えけげせぜてでねべめれ]る$/.test(b.base) && text.indexOf(b.base.slice(0, -1)) === 0 && b.base.length - stem.length === 3) && /^[ぁ-ゖ]*$/.test(b.base.slice(stem.length));
    });
    // 窮する, 屯する: a kanji + する in its dictionary form undoes to nothing, but is still one word
    if (!bases.length && !inside && n > 2 && /する$/.test(text)) bases = [{ base: text, why: [] }];
    if (!bases.length) continue;
    var rest = [], at = 0;
    run.forEach(function (s) {
      var piece = s.slice(Math.max(0, n - at));
      at += s.length;
      if (!piece) return;
      if (rest[rest.length - 1] === 'ん') rest[rest.length - 1] += piece; else rest.push(piece);
    });
    return { text: text, bases: bases, rest: rest };
  }
  return null;
}
// The dictionary forms of s's first n letters. うまっ → うまい: a clipped adjective, only where the kana stops
function ahForms(s, n) {
  if (/[てで]く$/.test(s.slice(0, n)) && /^ださ/.test(s.slice(n))) return [];  // 退いてく|ださい
  var w = s.slice(0, n), out = ahDeinflect(w).map(function (b) { return b.base; });
  if (w.length > 1 && w.slice(-1) === 'っ' && !/だっ$/.test(w) && !/[ぁ-ゖァ-ヺー]/.test(s.charAt(n))) out.unshift(w.slice(0, -1) + 'い');
  return out.slice(0, 12);  // 行っちゃった has 行く tenth
}
// The segmenter chops casual words it doesn't know (う|まっ, さ|みぃ, し|てん|の): should a tap on piece read from prev?
// The read-ahead takes it only when that finds a longer word, so a wrong guess changes nothing.
function ahCut(prev, piece, next) {
  var kana = /^[ぁ-ゖァ-ヺー]+$/, more = /^[ぁ-ゖァ-ヺー]/.test(next || '');
  if (prev === 'し' && piece === 'てん') return /^[のだな]/.test(next || '');
  return kana.test(prev + piece) && /[っぃ]$/.test(piece) && !more;
}
// </deinflect>

// Bento Helper: tap a word (or drag over text) in the sentence on the answer side to look it up.
// + Add puts it on the note.
(function () {
  // Bento's words in the language picked (window.bentoWords, from helper/i18n.py); the English is the key and the fallback
  const bt = (s, v) => { s = (globalThis.bentoWords || {})[s] || s; return v ? s.replace(/\{(\w+)\}/g, (m, k) => k in v ? v[k] : m) : s; };
  var sent = document.querySelector('.e4.back .sent');
  if (!sent || sent.dataset.ah || !(window.Intl && Intl.Segmenter)) return;
  sent.dataset.ah = '1';

  // Not a Japanese deck: Jisho is the wrong dictionary, so drop the card template's Jisho links and let the popup have the bold word.
  if (window.ahJa === false) sent.querySelectorAll('a.lookup[href^="https://jisho.org/"]').forEach(function (a) { a.replaceWith.apply(a, a.childNodes); });

  // Wrap each word in a span. Skip readings (rt/rp), Jisho links and audio buttons.
  var seg = new Intl.Segmenter('ja', { granularity: 'word' });
  // Any language: text without kana/kanji splits with the default locale (spaces, apostrophes, hyphens).
  var segAny = new Intl.Segmenter(undefined, { granularity: 'word' });
  var JA = /[぀-ヿ㐀-鿿]/;
  var skip = { acceptNode: function (n) {
    return n.parentElement.closest('rt, rp, a, .replay-button') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
  } };
  var walk = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, skip);
  var texts = [];
  while (walk.nextNode()) texts.push(walk.currentNode);
  texts.forEach(function (t) {
    var f = document.createDocumentFragment();
    for (var s of (JA.test(t.data) ? seg : segAny).segment(t.data)) {
      if (s.isWordLike) {
        var w = f.appendChild(el('span', 'ah-w', s.segment));
        w.tabIndex = 0;  // Tab reaches each word, Enter or Space opens it (below)
        w.setAttribute('role', 'button');
      }
      else f.append(s.segment);
    }
    t.replaceWith(f);
  });

  // Small kana never start a word: the segmenter's 難|しか|っ|た and じ|ゃ become 難|しかっ|た and じゃ.
  // っ only alone: って and っけ are words of their own.
  sent.querySelectorAll('.ah-w').forEach(function (w) {
    var p = w.previousSibling;
    if (/^(?:[ぁぃぅぇぉゃゅょゎ]|っ$)/.test(w.textContent) && p && p.nodeType === 1 && p.classList.contains('ah-w')) {
      p.textContent += w.textContent;
      w.remove();
    }
  });

  sent.querySelectorAll('.ah-w').forEach(function (w) {
    var p = w.previousSibling, n = w.nextSibling;
    if (p && p.nodeType === 1 && p.classList.contains('ah-w') && ahCut(p.textContent, w.textContent, n && n.textContent)) {
      // one letter chopped off (は|やっ, し|てん) is one word: a tapped は or し would stay the particle
      if (p.textContent.length === 1) { p.textContent += w.textContent; w.remove(); }
      else w.ahStart = p;
    }
  });

  // Whole words: the segmenter splits 持っていき into 持|って|いき. Join a kanji word with the kana after it
  // when ahJoin can undo the ending back to a dictionary form (持つ), and keep that form for the lookup.
  // The card's bold word sits in a Jisho link (<a><b>諦め</b></a>たんだ): its ending stays beside it as plain text.
  sent.querySelectorAll('.ah-w, a.lookup').forEach(function (w) {
    if (!w.isConnected || !/[㐀-鿿]/.test(w.textContent)) return;
    var run = [], n = w;
    while (run.length < 5 && (n = n.nextSibling) && n.nodeType === 1 && n.classList.contains('ah-w') && /^[ぁ-ゖ]+$/.test(n.textContent)) run.push(n);
    var kana = run.map(function (x) { return x.textContent; }), j = ahJoin(w.textContent, kana);
    if (!j) return;
    // The segmenter also splits kanji words (図|太|すぎ): offer the whole one (図太い) first on each kanji; the lookup skips it if it isn't a word
    var pre = [w], p = w;
    while (w.tagName !== 'A' && /^[㐀-鿿]/.test(w.textContent) && (p = p.previousSibling) && p.nodeType === 1 && p.classList.contains('ah-w') && /^[㐀-鿿]$/.test(p.textContent)) pre.unshift(p);  // one kanji each (図|太): 案内|申し is two words
    var whole = pre.length > 1 && ahJoin(pre.map(function (x) { return x.textContent; }).join(''), kana);
    if (whole) pre.forEach(function (x) { x.ahBases = whole.bases; x.ahStart = pre[0]; });  // the read-ahead tries from pre[0] too
    if (w.tagName === 'A') w.after(j.text.slice(w.textContent.length));
    else { w.textContent = j.text; w.ahBases = (w.ahBases || []).concat(j.bases); }
    // the leftover kana reuse the old spans in order (they're never more than the spans they came from)
    run.forEach(function (x, i) { if (i < j.rest.length) x.textContent = j.rest[i]; else x.remove(); });
  });

  // Compound verbs the segmenter splits (言い|難い, 追い|込まれる, 恐れ|入り): a stem (kanji + one i- or e-row kana, not て/で)
  // right before a kanji word starts a compound, so a tap on the second half reads from the first and furigana reads
  // the whole (難い in 言い難い is がたい, not かたい). The read-ahead takes it only when the whole is a word.
  sent.querySelectorAll('.ah-w').forEach(function (w) {
    var n = w.nextSibling;
    // not に: 本当に, 特に, 次に are adverbs, not stems
    if ((w.ahStart && w.ahStart !== w) || !/^[㐀-鿿々]+[いきしちひみりぎじびえけせねへめれげべ]$/.test(w.textContent) || !n || n.nodeType !== 1
      || !n.classList.contains('ah-w') || !/^[㐀-鿿]/.test(n.textContent) || n.ahStart) return;
    n.ahStart = w.ahStart || w;
    n.ahPair = true;  // a guess: kana glued on after n (少し恐ろし|かった) read from n, not from the guess
    if (!w.ahStart) w.ahStart = w;
  });

  // Kanji words the segmenter cut (関係|者, 歓迎|会, 臨床|試験): a tap on a later piece also reads from the first, and
  // furigana reads the whole (者 in 関係者 is しゃ, not もの). The read-ahead takes it only when the whole is a word.
  sent.querySelectorAll('.ah-w').forEach(function (w) {
    var n = w.nextSibling;
    if (!/^[㐀-鿿々]+$/.test(w.textContent) || !n || n.nodeType !== 1
      || !n.classList.contains('ah-w') || !/^[㐀-鿿々]/.test(n.textContent) || (n.ahStart && n.ahStart !== n)) return;  // n<n: only the join's guess
    n.ahStart = w.ahStart || w;  // a chain (関係|者|会議) keeps its first piece
    n.ahPair = true;  // kana glued on after n read from n, as for 言い|難い
    if (!w.ahStart) w.ahStart = w;
  });

  // Kana the join left on its own after a kanji word (恐ろし|かっ, 騒|が|しかっ): a tap on it also reads from that word.
  // Python keeps that only when the two together are the word conjugated (恐ろしかった is 恐ろしい), so a tap on けど
  // in 言っとく|けど is still けど. Particles stay particles.
  sent.querySelectorAll('.ah-w').forEach(function (w) {
    if (w.ahStart || !/^[ぁ-ゖ]+$/.test(w.textContent) || AH_NOJOIN.indexOf(w.textContent) >= 0) return;
    for (var k = 0, p = w; k < 3 && (p = p.previousSibling) && p.nodeType === 1 && p.classList.contains('ah-w'); k++) {
      if (/[㐀-鿿]/.test(p.textContent)) { w.ahGlue = (!p.ahPair && p.ahStart) || p; return; }
      if (!/^[ぁ-ゖ]+$/.test(p.textContent)) return;
    }
  });

  // Kana words the segmenter cut (い|け|ない, な|まけ|て): a tap on a later piece also reads from the first. Python
  // keeps that only when the whole is a word, so ねこ|が|すき is still すき, and a particle doesn't read on.
  var kana = function (x) {  // a kana piece that may be inside a word: not a particle (は, が), not glued to a kanji word
    // か, な, よ may start a word (か|え|り|たい, な|まけ|て): Python keeps only a whole word
    return x && x.nodeType === 1 && x.classList.contains('ah-w') && /^[ぁ-ゖ]+$/.test(x.textContent) && !x.ahGlue
      && (AH_NOJOIN.indexOf(x.textContent) < 0 || x.textContent.length === 1 && 'はがをにでへのもと'.indexOf(x.textContent) < 0);
  };
  sent.querySelectorAll('.ah-w').forEach(function (w) {
    // a tapped particle stays one, and お/ご is the prefix of the word after it (つい|お|酒 is not いお)
    if ((w.ahStart && w.ahStart !== w) || !kana(w) || AH_NOJOIN.indexOf(w.textContent) >= 0 || /^[おご]$/.test(w.textContent)) return;
    var first = null;
    for (var k = 0, p = w; k < 3 && kana(p = p.previousSibling); k++) first = p;
    if (!first) return;
    sent.querySelectorAll('.ah-w').forEach(function (x) { if (x.ahStart === w) x.ahStart = first; });  // け|て: て too
    w.ahStart = first;
    if (!first.ahStart) first.ahStart = first;
  });

  // known-words: underline words that aren't on a mature card (needs window.ahKnown from Python). Settings' Underline
  // new words off: none are marked, every word still taps
  (function () {
    var known = window.ahKnown || [];
    if (!known.length || (window.ahCfg || {}).underline === 'off') return;
    var has = new Set(known);
    // Other languages: known holds units (one Han character, or one word), the same split as known.tokens in Python
    var units = window.ahJa === false && has;
    // Known if exact, a form of a known word (見た is 見る, 勉強して is 勉強), or a known word of 2+ letters with only
    // kana after it (本当に, 静かな). Not a known word's bare kanji: 出る doesn't make 出した known (that's 出す).
    function knownWord(w, t) {
      if (has.has(t)) return true;
      var forms = (w.ahBases || []).concat(ahDeinflect(t)).map(function (b) { return b.base; });
      if (forms.some(function (b) { return has.has(b) || (/する$/.test(b) && has.has(b.slice(0, -2))); })) return true;
      for (var i = t.length - 1; i >= 2; i--) if (/^[ぁ-ゖ]+$/.test(t.slice(i)) && has.has(t.slice(0, i))) return true;
      return false;
    }
    sent.querySelectorAll('.ah-w').forEach(function (w) {
      var t = w.textContent;
      if (units) {
        var u = t.toLowerCase().match(/[㐀-鿿]|(?:(?![㐀-鿿])\p{L})+/gu) || [];
        if (!u.every(function (x) { return units.has(x); })) w.classList.add('ah-unk');
        return;
      }
      if (/^[ぁ-ゖァ-ヶー]{1,2}$/.test(t)) return;
      if (!knownWord(w, t)) w.classList.add('ah-unk');
    });
    // most words new (a long N1 sentence): a line under nearly every word says nothing and read like spellcheck, so
    // they go. A hover still shows the word can be tapped (lookup.css)
    // (out of the words that can be marked: one- and two-kana words never are)
    var all = [].filter.call(sent.querySelectorAll('.ah-w'), function (w) { return units || !/^[ぁ-ゖァ-ヶー]{1,2}$/.test(w.textContent); }).length;
    sent.classList.toggle('ah-dense', sent.querySelectorAll('.ah-w.ah-unk').length > all / 2);
  })();

  // grammar: dotted line under grammar not yet met on a mature card (needs window.ahGrammar from Python).
  // The line goes under the grammar's own letters (知らない: only ない), as on the phone; a tap on the word shows it.
  (function () {
    var pts = window.ahGrammar || [];
    if (!pts.length) return;
    // the whole sentence, the card's bold word (a link) too: grammar can sit in it or run across it
    var text = '', map = [], hit = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
      return n.parentElement.closest('rt, rp, .replay-button') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    } });
    while (tw.nextNode()) {
      var n = tw.currentNode;
      map.push({ n: n, a: text.length, b: text.length + n.data.length, w: n.parentElement.closest('.ah-w, a.lookup') });
      text += n.data;
    }
    pts.forEach(function (g, k) {
      var rx, m;
      try { rx = new RegExp(g.rx, 'g'); } catch (e) { return; }
      while ((m = rx.exec(text))) {
        if (!m[0]) { rx.lastIndex++; continue; }
        var a = m.index, b = a + m[0].length;
        for (var i = a; i < b; i++) (hit[i] = hit[i] || []).indexOf(k) < 0 && hit[i].push(k);  // hit[i]: the points on letter i
        map.forEach(function (t) {
          if (!t.w || t.a >= b || t.b <= a) return;
          t.w.classList.add('ah-gram');
          t.w.ahGram = t.w.ahGram || [];
          if (t.w.ahGram.indexOf(g) < 0) t.w.ahGram.push(g);
          t.w.ahGramText = t.w.ahGramText || {};
          if (!t.w.ahGramText[g.label]) t.w.ahGramText[g.label] = m[0];  // text to bold on a grammar card
        });
      }
    });
    // each word's text splits into runs with the same points; runs with points get the line (not the card's bold word, as before)
    map.forEach(function (t) {
      if (!t.w || t.w.tagName === 'A') return;
      var s = t.n.data, parts = [], run = '', key = '';
      for (var i = 0; i < s.length; i++) {
        var k = (hit[t.a + i] || []).join(',');
        if (i && k !== key) { parts.push([run, key]); run = ''; }
        run += s[i];
        key = k;
      }
      parts.push([run, key]);
      if (parts.length === 1 && !key) return;
      var f = document.createDocumentFragment();
      parts.forEach(function (p) {
        if (!p[1]) return f.append(p[0]);
        f.appendChild(el('span', 'ah-gmark', p[0])).ahGram = p[1].split(',').map(function (k) { return pts[k]; });
      });
      t.n.replaceWith(f);
    });
  })();

  // furigana: readings over the kanji of a lesson sentence (NativShark's come without), from the same dictionary match a
  // tap shows. Added last, inside the finished words, so the word split, underlines and grammar marks stay as they are.
  // Each word reads only its own letters (a compound the segmenter cut up: the whole compound): 今日|は is きょう, not こんにちは.
  // first answer in this profile: say once that the words can be tapped (Python sets ahHint until it's shown)
  if (window.ahHint && sent.querySelector('.ah-w')) {
    window.ahHint = false;
    var hint = el('p', 'ah-hint', bt('Tap any word you don’t know. You can add it to the card from there.'));
    (sent.closest('.japanese') || sent).after(hint);
    sent.addEventListener('click', function () { hint.remove(); }, { once: true });
    pycmd('ah:hinted');
  }

  (function () {
    if (window.ahJa === false || !document.querySelector('.e4.back .lesson') || sent.querySelector('ruby')) return;
    var text = '', map = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
      return n.parentElement.closest('rt, rp, .replay-button') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
    } });
    while (tw.nextNode()) { map.push({ n: tw.currentNode, a: text.length }); text += tw.currentNode.data; }
    function span(w) {  // [start, end] of a word in text
      var ts = map.filter(function (t) { return w.contains(t.n); });
      return ts.length ? [ts[0].a, ts[ts.length - 1].a + ts[ts.length - 1].n.data.length] : null;
    }
    function unit(a, b, edges) {  // what scan_lookup reads: every start of text[a:b], longest first, with its dictionary forms
      var s = text.slice(a, Math.min(b, a + 16)), scan = [];
      // a compound's reading stops where one of its words does: 本|症例 is not 本症 + 例
      for (var n = s.length; n > 0; n--) if (!edges || edges.indexOf(a + n) >= 0) scan.push([s.slice(0, n), ahForms(s, n)]);
      // after a kanji or a number, a lone kanji reads as a suffix (法律|上: じょう): Python checks the flag
      var before = a > 0 ? text[a - 1] : '';
      return { a: a, scan: scan, after: /[0-9０-９〇一二三四五六七八九十百千万]/.test(before) ? 'digit' : /[㐀-鿿々]/.test(before) };
    }
    var units = [];
    sent.querySelectorAll('.ah-w, a.lookup').forEach(function (w) {
      var r = span(w), k;
      if (!r || (k = text.slice(r[0], r[1]).search(/[㐀-鿿々]/)) < 0) return;
      if (w.ahStart === w) {  // the whole compound first: it runs to the last word that shares its start
        // it may stop where a piece's kanji do (番|人たる: 番人) or run on over the kana after it (頑|張っ|た: 頑張った)
        var end = r[1], edges = [], last = w;
        sent.querySelectorAll('.ah-w').forEach(function (x) {
          if (x.ahStart !== w) return;
          var sx = span(x);
          end = Math.max(end, sx[1]);
          edges.push(sx[1], sx[0] + x.textContent.match(/^[㐀-鿿々]*/)[0].length);
          last = x;
        });
        for (var k2 = 0, nx = last; k2 < 2 && (nx = nx.nextSibling) && nx.nodeType === 1 && nx.classList.contains('ah-w') && /^[ぁ-ゖ]+$/.test(nx.textContent); k2++) {
          end = span(nx)[1];
          edges.push(end);
        }
        if (end > r[1]) units.push(unit(r[0], end, edges));
      }
      if (w.ahStart && w.ahStart !== w && k === 0) {  // 政府|関係|者: no 政府関係者, so 関係者 from the middle piece too
        var end2 = r[1], edges2 = [];
        sent.querySelectorAll('.ah-w').forEach(function (x) {
          var sx;
          if (x.ahStart !== w.ahStart || !(sx = span(x)) || sx[0] < r[1]) return;
          end2 = Math.max(end2, sx[1]);
          edges2.push(sx[1], sx[0] + x.textContent.match(/^[㐀-鿿々]*/)[0].length);
        });
        if (end2 > r[1]) units.push(unit(r[0], end2, edges2.concat(r[1])));
      }
      units.push(unit(r[0], r[1]));
      if (k) units.push(unit(r[0] + k, r[1]));  // お買い上げ, に応じて: from the kanji too, in case the whole isn't a word
    });
    if (!units.length) return;
    var want = Date.now();
    window.ahFuriDone = function (id, runs) {
      if (id !== want || !sent.isConnected) return;  // a late answer for another card
      var used = [];
      runs.filter(function (r) {  // the first reading over each kanji wins: the compound's, then the word's
        if (used.some(function (u) { return r[0] < u[1] && u[0] < r[0] + r[1]; })) return false;
        used.push([r[0], r[0] + r[1]]);
        return true;
      }).sort(function (x, y) { return y[0] - x[0]; }).forEach(function (r) {  // from the end, so a split doesn't move what's left
        var t = map.find(function (t) { return t.a <= r[0] && r[0] + r[1] <= t.a + t.n.data.length; });
        if (!t) return;  // ponytail: a kanji run cut across two words (金|額) gets no reading; split it per word if one shows up
        var mid = r[0] > t.a ? t.n.splitText(r[0] - t.a) : t.n;
        if (mid.data.length > r[1]) mid.splitText(r[1]);
        var rb = el('ruby', 'ah-furi');
        mid.replaceWith(rb);
        rb.append(mid, el('rt', '', r[2]));
      });
      if (window.ahApply) ahApply();  // smart furigana: these came after prefs.js hid the known kanji's readings
    };
    pycmd('ah:furi:' + JSON.stringify({ id: want, units: units }));
  })();

  document.querySelectorAll('.ah-pop').forEach(function (e) { e.remove(); });  // left from the last redraw
  var pop = el('div', 'ah-pop');
  pop.hidden = true;
  document.body.append(pop);
  var cur = null;  // {text, rect(), span}
  var subs = window.ahSubs || {};  // subdeck names from Python, null when not routed
  function newLabel(sub) { return sub ? bt('New card → {sub}', { sub: sub }) : bt('New card'); }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    e.className = cls;
    if (text) e.textContent = text;
    return e;
  }
  // the buttons under an entry, on one row
  function btns() {
    var r = el('div', 'ah-btns');
    r.append.apply(r, arguments);
    return r;
  }
  // One entry's buttons at a time (three entries made nine): the first shows them, a click or Enter on another moves them
  function pickable(items) {
    if (items.length < 2) return;
    function pick(it) {
      items.forEach(function (x) { x.classList.toggle('ah-sel', x === it); });
      place();
      var b = it.querySelector('.ah-btns button:not(:disabled)');
      if (b) b.focus();
    }
    // the first word entry opens with its buttons, not the grammar point above it: on 気づいた, Add to card shows at once
    var first = [].find.call(items, function (x) { return !x.classList.contains('ah-gitem'); }) || items[0];
    items.forEach(function (it) {
      it.classList.add('ah-alt');
      it.classList.toggle('ah-sel', it === first);
      it.tabIndex = 0;
      it.onclick = function (e) {
        e.stopPropagation();
        if (!it.classList.contains('ah-sel') && !e.target.closest('button, a')) pick(it);
      };
      it.onkeydown = function (e) {
        if (e.target !== it || (e.key !== 'Enter' && e.key !== ' ')) return;
        e.preventDefault();
        e.stopPropagation();
        pick(it);
      };
    });
  }
  // text without ruby readings
  function bare(n) {
    var c = n.cloneNode(true);
    c.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
    return c.textContent.trim();
  }
  // Last bits on every popup: a Jisho button for the card's own word, and the "Added" note with Undo
  function finish() {
    if (!cur) return;
    if (cur.link && !pop.querySelector('.ah-jisho')) {
      var j = el('a', 'ah-jisho', 'Jisho');
      j.href = cur.link;
      j.title = bt('Look up on Jisho');
      var last = pop.querySelector('.ah-item:last-child .ah-btns');
      if (last) last.append(j); else pop.append(btns(j));
    }
    // the card's own word: take it off, then tap another word and Add to card to make that the focus
    if (cur.link && !cur.done && !pop.querySelector('.ah-remove')) {
      var words = cur.words || [], items = pop.querySelectorAll('.ah-item:not(.ah-gitem)');
      // touching bold words share one link, so each of the card's words gets its own button
      // (no entries: an error replaced them, so there's nothing to put the buttons on)
      if (words.length > 1) words.forEach(function (w, i) { var b = items[i] && items[i].querySelector('.ah-btns'); if (b) b.prepend(removeButton(w, [w])); });
      else {
        // with several entries only the picked one shows its buttons, so it gets its own row above them
        var x = removeButton(cur.text, words), only = items.length === 1 && !items[0].classList.contains('ah-alt') && items[0].querySelector('.ah-btns');
        if (only) only.prepend(x);
        else { var row = btns(x); row.classList.add('ah-top'); if (items[0]) items[0].before(row); else pop.append(row); }
      }
    }
    if (cur.done && !pop.querySelector('.ah-done')) pop.append(doneNote(cur.done));
  }
  function removeButton(surface, words) {
    var x = el('button', 'ah-remove', bt('Remove from card'));
    x.onclick = function (e) {
      e.stopPropagation();
      x.disabled = true;
      x.textContent = bt('Removing…');
      window.ahAfter = { surface: surface, t: Date.now(), removed: true };
      cur.text = surface;  // so an error from Python lands in this popup
      pycmd('ah:remove:' + JSON.stringify({ surface: surface, words: words }));
    };
    return x;
  }
  // After Add to card, Remove from card or New card. Python undoes it only while it's still the last change.
  function doneNote(what) {
    var n = el('div', 'ah-done'), u = el('button', 'ah-undo', bt('Undo'));
    n.append(el('span', '', what), u);
    u.onclick = function (e) {
      e.stopPropagation();
      u.disabled = true;
      cur.done = window.ahAfter = null;
      pycmd('ah:undo');
    };
    return n;
  }
  window.ahUndone = function (ok) {
    var n = pop.querySelector('.ah-done');
    if (n) n.replaceChildren(el('span', '', ok ? bt('Undone.') : bt('Can’t undo. Something else has changed since.')));
    if (ok) pop.querySelectorAll('.ah-new:disabled').forEach(function (b) { b.disabled = false; b.textContent = b.dataset.label; });
  };
  // The card's own word (bold in the sentence): its row on this card, without a lookup. No matching row: look it up.
  function openTarget(a, done, want) {
    var text = want || bare(a), stem = text.replace(/[ぁ-ゖ]+$/, '');
    var rows = Array.from(document.querySelectorAll('.rows tr')).map(function (tr) {
      var c = function (k) { var td = tr.querySelector('.' + k); return td ? td.textContent.trim() : ''; };
      return { word: c('w'), reading: c('r'), meaning: c('m') };
    }).filter(function (r) { return r.word && r.meaning; });
    // 諦めた finds 諦める: the same kanji start, kana after
    var hits = rows.filter(function (r) { return r.word === text; });
    if (!hits.length) hits = rows.filter(function (r) { return stem && r.word.indexOf(stem) === 0 && /^[ぁ-ゖ]*$/.test(r.word.slice(stem.length)); }).slice(0, 1);
    // touching bold words join into one link (もう諦め): show each of the card's words in it
    if (!hits.length && !want) hits = rows.filter(function (r) { return text.indexOf(r.word) >= 0; });
    var c = { text: text, span: a, link: a.href, done: done, words: hits.map(function (r) { return r.word; }), rect: function () { return a.getBoundingClientRect(); } };
    if (!hits.length) return open(c);
    close();
    cur = c;
    a.classList.add('ah-on');
    pop.replaceChildren.apply(pop, gramNodes(c).concat(hits.map(function (row) {
      var item = el('div', 'ah-item');
      item.append(wordHead(row.word, row.reading), el('div', 'ah-mean', row.meaning), btns());
      return item;
    })));
    pop.hidden = false;
    finish();
    place();
  }
  // reading above the word, the word big
  function wordHead(word, reading) {
    var h = el('div', 'ah-head'), s = el('span', 'ah-stack');
    if (reading && reading !== word) s.append(el('span', 'ah-read', reading));
    s.append(el('span', 'ah-word', word));
    h.append(s);
    return h;
  }
  // a word with its own line under the sentence (a mined card): the pop-up takes that line's place in the card, so the
  // word doesn't show twice and the picture moves down under it (Manu's pick, 29/12/2026)
  var inTile = null;
  function tileFor(c) {
    // the tapped form or the dictionary form the pop-up shows (歩いて is 歩く's line, caminando is caminar's)
    var want = [c.text].concat(c.words || [], (c.bases || []).map(function (b) { return b.base; }),
      [].map.call(pop.querySelectorAll('.ah-item:not(.ah-gitem) .ah-word'), function (w) { return w.textContent.trim(); }));
    return Array.from(document.querySelectorAll('.e4 .tiles.dict .lesson')).find(function (t) {
      var b = t.querySelector('.pat b');
      return b && want.indexOf(b.textContent.trim()) >= 0;
    });
  }
  function unTile() {
    if (!inTile) return;
    inTile.style.display = '';
    inTile.parentNode.style.display = '';
    pop.classList.remove('ah-in');
    document.body.append(pop);
    inTile = null;
    if (window.ahFit) window.ahFit();
  }
  function close() {
    clearTimeout(closeTimer);
    unTile();
    pop.hidden = true;
    if (cur && cur.span) cur.span.classList.remove('ah-on');
    cur = null;
  }
  // After a word is added the pop-up shows "Added" with Undo for a moment, then closes by itself.
  // Not while the pointer is on it; moving off starts the count again.
  var closeTimer;
  function autoClose() {
    clearTimeout(closeTimer);
    closeTimer = setTimeout(function () {
      if (cur && cur.done && !pop.matches(':hover')) close();
    }, 1600);
  }
  pop.addEventListener('mouseleave', function () { if (cur && cur.done) autoClose(); });
  // docked, centred, just above Fail/Pass: the sentence you're reading stays in view (it covered the rest of it, 27/12/2026).
  // When the sentence itself runs down into that spot, above the sentence instead, if there's room
  // When neither fits (a long sentence), right under the sentence, shorter, its readings scrolling inside
  // A tall window: the card and the pop-up under its word lines go to the middle together, so nothing sits at the top
  // with a gap to the pop-up at the bottom (Manu's pick B, 27/12/2026). The card stays moved until the next card.
  var GAP = 32;
  // dry: only whether a pop-up this tall fits in the middle, nothing moved
  function centre(h, dry) {
    var e4 = document.querySelector('.e4.back');
    if (!e4) return null;
    // where the card is right now, mid-slide too (a second place() lands while it moves); z: Settings > Text's zoom
    var t = getComputedStyle(e4).transform, z = e4.getBoundingClientRect().height / e4.offsetHeight || 1;
    var was = (t && t !== 'none' ? new DOMMatrixReadOnly(t).m42 : 0) * z, top = Infinity, bottom = -Infinity;
    Array.from(e4.children).forEach(function (c) {
      var b = c.getBoundingClientRect();
      if (b.height && getComputedStyle(c).display !== 'none') { top = Math.min(top, b.top - was); bottom = Math.max(bottom, b.bottom - was); }
    });
    var block = bottom - top + GAP + h;
    if (dry) return isFinite(block) && block <= innerHeight - 24;
    if (!isFinite(block) || block > innerHeight - 24) {  // too tall: the docking below, from where the card really is
      e4.style.transition = e4.style.transform = e4.style.minHeight = '';
      e4.dataset.shift = 0;
      return null;
    }
    // up as well as down: a card that sits low with a tall pop-up (a tone graph, two entries) moves up so both fit
    var shift = Math.round((innerHeight - block) / 2 - top);
    if (e4.dataset.shift != shift) {
      e4.style.transition = matchMedia('(prefers-reduced-motion: reduce)').matches ? '' : 'transform .3s cubic-bezier(.2, .7, .2, 1)';
      e4.style.transform = shift ? 'translateY(' + shift / z + 'px)' : '';
      // the same amount off its height (card.css: 90vh), so the moved card doesn't hang below the window with a scroll bar
      e4.style.minHeight = shift > 0 ? 'calc(90vh / var(--card-z, 1) - ' + shift / z + 'px)' : '';
      e4.dataset.shift = shift;
    }
    return bottom + shift + GAP;
  }
  function place() {
    pop.style.maxHeight = '';
    var tile = cur && tileFor(cur);
    if (tile) {
      if (inTile !== tile) {
        unTile();
        var wrap = tile.parentNode, e4 = document.querySelector('.e4.back');
        tile.style.display = 'none';
        if (![].some.call(wrap.children, function (t) { return t.style.display !== 'none'; })) wrap.style.display = 'none';
        wrap.before(pop);
        pop.classList.add('ah-in');
        pop.style.left = pop.style.top = '';
        if (e4) { e4.style.transition = e4.style.transform = e4.style.minHeight = ''; e4.dataset.shift = 0; }  // in the card: no docking move
        inTile = tile;
        if (window.ahFit) window.ahFit();
      }
      return;
    }
    unTile();
    var w = pop.offsetWidth, h = pop.offsetHeight, full = pop.scrollHeight + h - pop.clientHeight;
    // in the middle the whole pop-up shows when it fits: the 45vh cap (lookup.css) is for the docked one, and it cut
    // Korean 저는's second entry through its buttons
    if (full > h && centre(full, true)) { pop.style.maxHeight = 'none'; h = full; }
    var below = centre(h);
    if (below !== null) {
      pop.style.left = Math.max(8, (innerWidth - w) / 2) + scrollX + 'px';
      pop.style.top = below + scrollY + 'px';
      return;
    }
    var r = cur.rect();
    var line = (cur.span && cur.span.closest('.sent')) || document.querySelector('.e4 .sent'), sr = line ? line.getBoundingClientRect() : r;
    var sb = Math.max(sr.bottom, r.bottom), st = Math.min(sr.top, r.top), top = innerHeight - h - 12, room = innerHeight - 12 - (sb + 8);
    if (top < sb + 8) {
      if (st - h - 12 >= 4) top = st - h - 12;
      else if (room >= 140) { top = sb + 8; pop.style.maxHeight = room + 'px'; }
    }
    pop.style.left = Math.max(8, (innerWidth - w) / 2) + scrollX + 'px';
    pop.style.top = Math.max(4, top) + scrollY + 'px';
  }
  function open(c) {
    close();
    cur = c;
    if (c.span) c.span.classList.add('ah-on');
    pop.replaceChildren.apply(pop, gramNodes(c).concat(el('div', 'ah-msg', bt('Looking up…'))));
    pop.hidden = false;
    finish();
    place();
    // a drag has no word span: its own text is read the same way, with its dictionary forms (食べた is 食べる, not 食)
    var dragJa = !c.span && JA.test(c.text);
    if (dragJa && !c.bases) c.bases = ahDeinflect(c.text);
    var from = c.span && (c.span.ahStart || c.span.ahGlue);
    pycmd('ah:lookup:' + JSON.stringify({ surface: c.text, tail: c.tail || '', bases: (c.bases || []).map(function (b) { return b.base; }).slice(0, 6),
      scan: c.span ? scanFrom(c.span) : dragJa ? scanText(c.text) : [], scan0: from ? scanFrom(from, c.span) : [],
      skip: from ? letters(from).length - letters(c.span).length : 0, glue: !!(c.span && !c.span.ahStart && c.span.ahGlue),
      cuts: from ? cutsOf(from, c.span) : [],
      // the words after a tapped one, so a word of spaced syllables (Vietnamese học sinh) is found whole
      after: c.span && !JA.test(c.text) ? textFrom(c.span, true).split('\n')[0].slice(0, 60) : '',
      // and the words before it: after a pronoun (Je bois) the verb goes first
      before: c.span && !JA.test(c.text) ? textBefore(c.span).slice(-60) : null }));  // null: not known (a drag)
  }
  // every start of a dragged text, longest first: the letters up to the first space or mark, at most 16
  function scanText(t) {
    var s = (t.match(/^[ぁ-ゖァ-ヺー㐀-鿿々〆ヶ]+/) || [''])[0].slice(0, 16), out = [];
    for (var n = s.length; n > 0; n--) out.push([s.slice(0, n), ahForms(s, n)]);
    return out;
  }
  // Read ahead from the tapped word, Yomitan style: every start of the next few letters, longest first, each with its
  // dictionary forms (持ってる → 持つ). Python takes the longest that is a word, so a word the segmenter cut up
  // (ちょ|ろか|った) or glued to the next one (婚約にあたって) still comes out whole.
  // from: the start of a compound (心|細かった): read past the tapped word w by up to 12 letters
  function scanFrom(from, w) {
    var s = letters(from), out = [];
    s = s.slice(0, Math.min(16, (w ? s.length - letters(w).length : 0) + 12));  // Python reads 16 at most
    for (var n = s.length; n > 0; n--) out.push([s.slice(0, n), ahForms(s, n)]);
    return out;
  }
  // where each piece between from and w starts, counted from from (政府|関係|者: [2, 4]): Python reads on from these
  function cutsOf(from, w) {  // letters(x) runs from x to the end, as for skip
    var out = [], all = letters(from).length;
    for (var x = from.nextSibling; x && x !== w; x = x.nextSibling) if (x.nodeType === 1) out.push(all - letters(x).length);
    return out.filter(function (k) { return k > 0; });
  }
  // Grammar items for the tapped word: shown first, straight from local data (no lookup)
  function gramNodes(c) {
    return ((c && (c.gram || (c.span && c.span.ahGram))) || []).filter(function (g) { return !g.known; }).map(function (g) {
      var head = el('div', 'ah-head');
      head.append(el('span', 'ah-word', g.label), el('span', 'ah-freq ah-gtag', bt('grammar · {level}', { level: g.level })));
      var kb = el('button', 'ah-know', bt('I know this'));
      kb.onclick = function (e) {
        e.stopPropagation();
        kb.disabled = true;
        kb.textContent = bt('Known');
        g.known = true;
        sent.querySelectorAll('.ah-gram').forEach(function (w) {
          if (w.ahGram.every(function (x) { return x.known; })) w.classList.remove('ah-gram');
        });
        sent.querySelectorAll('.ah-gmark').forEach(function (m) {
          if (m.ahGram.every(function (x) { return x.known; })) m.classList.remove('ah-gmark');
        });
        pycmd('ah:knowgram:' + JSON.stringify({ label: g.label }));
      };
      var nb = el('button', 'ah-new', newLabel(subs.grammar));
      nb.dataset.word = g.label;
      nb.title = nb.dataset.label = nb.textContent;
      nb.onclick = function (e) {
        e.stopPropagation();
        nb.disabled = true;
        nb.textContent = bt('Making…');
        var match = (c.gramText || (c.span && c.span.ahGramText) || {})[g.label] || c.text;
        pycmd('ah:newgram:' + JSON.stringify({ label: g.label, meaning: g.meaning, match: match }));
      };
      var item = el('div', 'ah-item ah-gitem');
      item.append(head, el('div', 'ah-mean', g.meaning), btns(nb, kb));
      return item;
    });
  }
  // The sentence's text from a node on (before it, or after it), readings left out; a line break ends it
  function textFrom(w, after) {
    var r = document.createRange();
    if (after) r.setStartAfter(w); else r.setStartBefore(w);
    r.setEnd(sent, sent.childNodes.length);
    var f = r.cloneContents();
    f.querySelectorAll('rt, rp, .replay-button').forEach(function (x) { x.remove(); });
    // a line ends at <br> and at the end of a <div>/<p> (the clone opens with the tapped word's own <div>: not before it)
    f.querySelectorAll('br').forEach(function (x) { x.before('\n'); });
    f.querySelectorAll('div, p').forEach(function (x) { x.after('\n'); });
    return f.textContent;
  }
  // the tapped word's line up to it
  function textBefore(w) {
    var r = document.createRange();
    r.setStart(sent, 0);
    r.setEndBefore(w);
    var f = r.cloneContents();
    f.querySelectorAll('rt, rp, .replay-button').forEach(function (x) { x.remove(); });
    f.querySelectorAll('br').forEach(function (x) { x.before('\n'); });
    f.querySelectorAll('div, p').forEach(function (x) { x.after('\n'); });
    return f.textContent.split('\n').pop();
  }
  function letters(w) { return (textFrom(w).match(/^[ぁ-ゖァ-ヺー㐀-鿿々〆ヶ]+/) || [''])[0]; }
  // Kana straight after a tapped word (見|ました), so the dictionary can find 見る
  function tailAfter(w) {
    return (textFrom(w, true).match(/^[ぁ-ゖ]+/) || [''])[0].slice(0, 4);
  }
  // Selected text, without ruby readings
  function picked() {
    var s = getSelection();
    if (s.isCollapsed || !s.rangeCount) return null;
    // a drag may start or end past the sentence's edge (right to left from beyond the last word): keep the part inside it
    var range = s.getRangeAt(0).cloneRange(), all = document.createRange();
    all.selectNodeContents(sent);
    if (!range.intersectsNode(sent)) return null;
    if (range.compareBoundaryPoints(Range.START_TO_START, all) < 0) range.setStart(all.startContainer, all.startOffset);
    if (range.compareBoundaryPoints(Range.END_TO_END, all) > 0) range.setEnd(all.endContainer, all.endOffset);
    var frag = range.cloneContents();
    frag.querySelectorAll('rt, rp').forEach(function (r) { r.remove(); });
    var text = frag.textContent.trim();
    if (!text) return text;
    var gram = [], gramText = {};
    sent.querySelectorAll('.ah-gram').forEach(function (w) {
      if (!range.intersectsNode(w)) return;
      // some of the word's text is selected (intersectsNode is also true for a drag that only touches its edge)
      var part = range.cloneRange(), whole = document.createRange();
      whole.selectNodeContents(w);
      if (part.compareBoundaryPoints(Range.START_TO_START, whole) < 0) part.setStart(whole.startContainer, whole.startOffset);
      if (part.compareBoundaryPoints(Range.END_TO_END, whole) > 0) part.setEnd(whole.endContainer, whole.endOffset);
      if (!part.toString()) return;
      w.ahGram.forEach(function (g) { if (gram.indexOf(g) < 0) gram.push(g); gramText[g.label] = w.ahGramText[g.label]; });
    });
    return { text: text, gram: gram, gramText: gramText, rect: function () { return range.getBoundingClientRect(); } };
  }

  // Tap a word, or drag over any part of the sentence when the split is wrong
  var fromDrag = false;
  // on the page, not the sentence: a drag often ends outside it
  function onUp(e) {
    if (pop.contains(e.target)) return;
    var p = picked();
    fromDrag = !!p;
    if (p) open(p);
  }
  function openWord(w) {
    open({ text: bare(w), tail: tailAfter(w), span: w, bases: w.ahBases, rect: function () { return w.getBoundingClientRect(); } });
  }
  // the card's own word is a Jisho link from the template: it opens the popup too (Jisho is a button in there)
  function tap(w) {
    if (w.matches('a.lookup')) openTarget(w); else openWord(w);
  }
  sent.addEventListener('click', function (e) {
    var w = e.target.closest('.ah-w, a.lookup');
    if (fromDrag || !w) return;
    e.preventDefault();
    e.stopPropagation();
    if (!pop.hidden && cur && cur.span === w) close();  // a second tap on the same word closes it
    else tap(w);
  });
  // Hold Shift and point at a word, or press Shift while on one: the same popup, no tap
  var hovered = null;
  function hoverOpen(shift) {
    if (shift && hovered && !(cur && cur.span === hovered)) openWord(hovered);
  }
  sent.addEventListener('mousemove', function (e) {
    hovered = e.target.closest('.ah-w');
    hoverOpen(e.shiftKey);
  });
  sent.addEventListener('mouseleave', function () { hovered = null; });
  // keyboard: stop the key here so the card doesn't also take it as show-answer or a grade
  sent.addEventListener('keydown', function (e) {
    var w = e.target.closest && e.target.closest('.ah-w, a.lookup');
    if (!w || (e.key !== 'Enter' && e.key !== ' ')) return;
    e.preventDefault();
    e.stopPropagation();
    tap(w);
  });
  // Page-wide listeners: this script runs again on every answer, so drop the last run's first
  function onDoc(e) {
    if (fromDrag) { fromDrag = false; return; }
    if (!pop.hidden && !pop.contains(e.target)) close();
  }
  function onKey(e) {
    if (e.key === 'Escape' && !pop.hidden) close();
    if (e.key === 'Shift') hoverOpen(true);
  }
  if (window.ahOff) window.ahOff();
  document.addEventListener('click', onDoc);
  document.addEventListener('keydown', onKey);
  document.addEventListener('mouseup', onUp);
  window.ahOff = function () {
    document.removeEventListener('mouseup', onUp);
    document.removeEventListener('click', onDoc);
    document.removeEventListener('keydown', onKey);
    window.ahOff = null;
  };

  // Python calls this with {surface, items:[{word, reading, meaning, exists}]} or {surface, error}; surface null = any open word
  window.ahShow = function (res) {
    if (!cur || (res.surface != null && res.surface !== cur.text)) return;
    if (res.match) cur.text = res.match;  // the word the read-ahead found (ちょ → ちょろかった): what Add to card bolds
    if (res.error) {
      window.ahAfter = null;  // Add to card failed: nothing to undo after a redraw
      pop.replaceChildren.apply(pop, gramNodes(cur).concat(el('div', 'ah-msg', res.error)));
    } else {
      // a grammar point that is also the word listed (～ざるを得ない and ざるを得ない): its meaning shows once, on the word
      var said = res.items.map(function (it) { return it.word; });
      pop.replaceChildren.apply(pop, gramNodes(cur).map(function (g) {
        var m = g.querySelector('.ah-mean');
        if (m && said.indexOf(g.querySelector('.ah-word').textContent.replace(/^[～〜~]/, '')) >= 0) m.remove();
        return g;
      }));
      // which form this is: 持つ · て-form + ていく + stem
      var form;  // of the first entry listed: 行っちゃった is 行く (listed first), not 行う
      res.items.some(function (it) { return (form = (cur.bases || []).filter(function (b) { return b.base === it.word; })[0]); });
      if (form && form.why.length) pop.append(el('div', 'ah-form', form.base + ' · ' + form.why.slice().reverse().join(' + ')));
      res.items.forEach(function (it) {
        // Chinese: the word's tone graph, as it is said (tones.js, on Chinese cards). Its pinyin under each syllable is the
        // reading, so the head doesn't repeat it (shuì jiào twice, Manu 29/12/2026)
        var tg = it.py && window.ahTone && ahTone.node(it.word, it.py);  // none for one syllable
        var head = wordHead((window.ahCfg || {}).stress !== 'off' && it.shown || it.word, tg ? '' : it.reading);  // shown: Russian with its stress mark (Settings' Stress marks)
        var BAND = { 'top 1k': bt('top 1k'), 'top 5k': bt('top 5k'), 'top 10k': bt('top 10k'), 'top 20k': bt('top 20k'), 'less common': bt('less common') };
        if (typeof it.freq === 'number' && it.band && (window.ahCfg || {}).freq !== 'off') head.append(el('span', 'ah-freq', BAND[it.band] || it.band));  // frequency tag
        var b = el('button', 'ah-add', it.exists ? bt('On card') : bt('Add to card'));
        b.disabled = !!it.exists;
        b.onclick = function (e) {
          e.stopPropagation();
          b.disabled = true;
          b.textContent = bt('Adding…');
          // the card redraws with the new row: the next run opens this word again with the Added note
          window.ahAfter = { surface: cur.text, t: Date.now() };
          pycmd('ah:add:' + JSON.stringify({ surface: cur.text, word: it.word, reading: it.reading, meaning: it.meaning }));
        };
        // or make a new card for the word
        var nb = el('button', 'ah-new', newLabel(it.particle && subs.particle));
        nb.title = nb.dataset.label = nb.textContent;
        nb.onclick = function (e) {
          e.stopPropagation();
          nb.disabled = true;
          nb.textContent = bt('Making…');
          nb.dataset.word = it.word;
          pycmd('ah:new:' + JSON.stringify({ surface: cur.text, word: it.word, reading: it.reading, meaning: it.meaning, particle: !!it.particle }));
        };
        // I know this: remembered in Python, underline goes at once. Known already: says so, and a tap takes it back
        var kb = el('button', 'ah-know' + (it.known ? ' ah-on' : ''), it.known ? bt('Known') : bt('I know this'));
        kb.onclick = function (e) {
          e.stopPropagation();
          var was = kb.classList.contains('ah-on');
          kb.classList.toggle('ah-on', !was);
          kb.textContent = was ? bt('I know this') : bt('Known');
          if (!was && cur && cur.span) {
            cur.span.classList.remove('ah-unk');
            var tint = cur.span.closest('.ah-g');
            if (tint) tint.className = '';  // known now: the gender tint goes too
          }
          pycmd((was ? 'ah:unknow:' : 'ah:know:') + JSON.stringify({ word: it.word }));
        };
        var item = el('div', 'ah-item');
        item.append(head);
        // an inflected word: what it is, under its dictionary form (hablo · 1st person singular present)
        if (it.form) item.append(el('div', 'ah-form ah-of', it.form));
        if (tg) item.append(tg);
        // das · neuter · [haʊ̯s] (from Wiktionary, when it has them)
        // the gender word wears its card tint, so the pop-up is the colour legend
        var g = { masculine: 'm', feminine: 'f', neuter: 'n', common: 'c' }[it.gender];
        var said = { masculine: bt('masculine'), feminine: bt('feminine'), neuter: bt('neuter'), common: bt('common') }[it.gender] || it.gender;
        var bits = [it.article, it.gender && el('span', g ? 'ah-g ah-g-' + g : '', said), it.ipa].filter(Boolean);
        if (bits.length) {
          var info = el('div', 'ah-info');
          bits.forEach(function (x, i) { info.append(i ? ' · ' : '', x); });
          item.append(info);
        }
        item.append(el('div', 'ah-mean', it.meaning), btns(b, nb, kb));
        pop.append(item);
      });
      // meanings from a file (CC-CEDICT, or another language's own): Wiktionary has the rest (opens in the browser)
      var sec = res.more || (res.items.length && res.items[0].py ? 'Chinese' : '');
      if (res.items.length && sec) {
        var more = el('a', 'ah-more', bt('More on Wiktionary'));
        more.href = 'https://en.wiktionary.org/wiki/' + encodeURIComponent(res.items[0].word) + '#' + encodeURIComponent(sec);
        pop.append(more);
      }
      pickable(pop.querySelectorAll('.ah-item'));
    }
    finish();
    place();
  };

  // Python calls this with {word, ok, error} after making a new card (feature 2)
  window.ahNewDone = function (r) {
    pop.querySelectorAll('.ah-new').forEach(function (b) {
      if (b.dataset.word !== r.word) return;
      b.textContent = r.ok ? bt('Card made') : r.error || bt('Couldn’t make the card. Try again.');
      b.title = r.ok ? '' : b.textContent;
      b.disabled = r.ok;  // on error the button stays clickable to retry
    });
    if (r.ok && cur) {
      cur.done = r.deck ? bt('Added to {deck}.', { deck: r.deck }) : bt('Added to a new card.');
      var old = pop.querySelector('.ah-done');
      if (old) old.remove();
      finish();
      place();
      autoClose();
    }
  };

  // Add to card redraws the card and this runs again: open the word once more, with the Added note.
  // Add bolds the word, so it's usually the card's own word (a.lookup) now.
  var after = window.ahAfter;
  window.ahAfter = null;
  if (after && Date.now() - after.t < 10000) {
    var all = Array.from(sent.querySelectorAll('a.lookup, .ah-w'));
    var note = after.removed ? bt('Removed from this card.') : bt('Added to this card.');
    var hit = all.filter(function (x) { return bare(x) === after.surface; })[0] ||
      // học sinh, bolded as two word spans: the first one the found text starts at
      all.filter(function (x) { return x.matches('.ah-w') && (bare(x) + textFrom(x, true)).replace(/\s+/g, ' ').indexOf(after.surface) === 0; })[0] ||
      all.filter(function (x) { return x.matches('a') && bare(x).indexOf(after.surface) >= 0; })[0];
    if (hit && hit.matches('a')) openTarget(hit, note, after.surface);
    else if (hit) { openWord(hit); cur.done = note; finish(); place(); }
    if (cur && cur.done) autoClose();
  }
})();
