// Grammar marks and word taps on a phone, for one sentence: bentoTaps(card, sent, after). card: where taps are
// heard; sent: the sentence's element; after: the pop-up goes after it. The Bento note type calls it from
// card-phone.js, any other note type from card-mine.js. Data: window.bentoDict, BENTO_GRAMMAR (helper/phone.py)
window.bentoTaps = function (card, sent, after) {
  if (!sent || sent.dataset.bentoTaps) return;  // phones can run a template script twice
  sent.dataset.bentoTaps = '1';
  // never inside readings, code or Bento's own parts: a script's or a style's text isn't the sentence
  var OFF = 'rt, rp, script, style, template, textarea, .ah-pop, .gram-note';
    // Grammar not met yet: a dotted line under it; a tap shows its meaning under the sentence.
    // window.BENTO_GRAMMAR comes from tools/phone_cards.py (the PC's unmet list when it last ran).
    (function () {
      var pts = window.BENTO_GRAMMAR || [];
      if (!pts.length || !sent) return;
      var text = '', nodes = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
        return n.parentElement.closest(OFF) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      } });
      while (tw.nextNode()) { nodes.push({ n: tw.currentNode, a: text.length }); text += tw.currentNode.data; }
      if (!/[ぁ-ヺ]/.test(text)) return;  // no kana, no Japanese grammar (Chinese 以外 isn't ～以外)
      var hit = [];  // hit[i]: the points covering character i
      pts.forEach(function (g, k) {
        var rx, m;
        try { rx = new RegExp(g.rx, 'g'); } catch (e) { return; }
        while ((m = rx.exec(text))) {
          if (!m[0]) { rx.lastIndex++; continue; }
          for (var i = m.index; i < m.index + m[0].length; i++) (hit[i] = hit[i] || []).indexOf(k) < 0 && hit[i].push(k);
        }
      });
      if (!hit.length) return;
      // each text node splits into runs with the same points; runs with points get wrapped
      nodes.forEach(function (t) {
        var s = t.n.data, out = [], run = '', key = '';
        for (var i = 0; i < s.length; i++) {
          var k = (hit[t.a + i] || []).join(',');
          if (i && k !== key) { out.push([run, key]); run = ''; }
          run += s[i];
          key = k;
        }
        out.push([run, key]);
        if (out.length === 1 && !key) return;
        t.n.replaceWith.apply(t.n, out.map(function (r) {
          if (!r[1]) return document.createTextNode(r[0]);
          // a link, not a span: AnkiDroid only keeps its tap gestures (show answer, rate) off real links
          var sp = document.createElement('a');
          sp.href = '#';
          sp.className = 'gram';
          sp.dataset.g = r[1];
          sp.textContent = r[0];
          return sp;
        }));
      });
      var note = document.createElement('div');
      note.className = 'gram-note';
      note.hidden = true;
      note.setAttribute('aria-live', 'polite');  // screen readers read the meaning when a tap opens it
      sent.after(note);
      var open = null;
      card.addEventListener('click', function (e) {
        var sp = e.target.closest && e.target.closest('.gram');
        if (!sp) return;
        e.preventDefault();  // a grammar tap inside the Jisho link shows the grammar instead
        e.stopPropagation();
        if (open === sp.dataset.g && !note.hidden) { note.hidden = true; return; }
        open = sp.dataset.g;
        note.textContent = '';
        open.split(',').forEach(function (k) {
          var g = pts[k], row = document.createElement('div'), lab = document.createElement('b'), lv = document.createElement('span');
          lab.textContent = g.label;
          lv.className = 'gram-lv';
          lv.textContent = g.level;
          row.append(lab, ' · ' + g.meaning + ' ', lv);
          note.appendChild(row);
        });
        note.hidden = false;
      }, true);
    })();


    // A tap on a word in the sentence: its reading and meaning, from the words the PC wrote into this template
    // (helper/phone.py: window.bentoDict, and ahDeinflect from lookup.js). Phones only (class mobile): the PC has its own
    (function () {
      var D = window.bentoDict;
      if (!D || !D.k || !sent || !document.querySelector('.mobile') || !(window.Intl && Intl.Segmenter) || typeof ahDeinflect !== 'function') return;
      var ja = true, L = D;  // L: the words of the sentence's language (Japanese: D itself)
      var say = function (s) { return (D.t || {})[s] || s; };
      var el = function (tag, cls, txt) { var x = document.createElement(tag); x.className = cls; if (txt != null) x.textContent = txt; return x; };
      var text = '', map = [], tw = document.createTreeWalker(sent, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
        return n.parentElement.closest(OFF) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT;
      } });
      while (tw.nextNode()) { map.push({ n: tw.currentNode, a: text.length }); text += tw.currentNode.data; }
      // Japanese has kana; any other sentence is the language whose words it has most of (the note type holds them all)
      // a kanji-only Japanese card (影響): Japanese when it has words and there's no Chinese to weigh it against
      if (!/[ぁ-ヺ]/.test(text) && !(/[㐀-鿿]/.test(text) && !(D.o || {}).zh && D.k[text.trim().replace(/[。、！？]$/, '')])) {
        ja = false;
        L = null;
        var best = 0;
        Object.keys(D.o || {}).forEach(function (c) {
          var d = D.o[c], words = c === 'zh' ? [] : Array.from(new Intl.Segmenter(c, { granularity: 'word' }).segment(text));
          var n = c === 'zh' ? (text.match(/[㐀-鿿]/g) || []).filter(function (ch, i, all) { return d.k[ch]; }).length + (/[㐀-鿿]/.test(text) ? 1 : 0)
            : words.filter(function (g) { return g.isWordLike && d.k[g.segment.toLowerCase()]; }).length;
          if (n > best) { best = n; L = d; L.c = c; }
        });
        if (!L) return;  // no words for it: the sentence keeps its taps
      }
      var zh = L.c === 'zh';
      // words in the sentence's script: a Latin word in Japanese, or a number, stays plain text, so AnkiDroid's gestures
      // still work on it
      var segs = Array.from(new Intl.Segmenter(ja ? 'ja' : L.c, { granularity: 'word' }).segment(text)).filter(function (g) {
        return g.isWordLike && (ja ? /[ぁ-ヺ㐀-鿿々]/ : zh ? /[㐀-鿿]/ : /\p{L}/u).test(g.segment);
      });
      // each word a link: AnkiDroid keeps its tap gestures (show answer, rate) off links only. In the bold Jisho link, a span
      map.forEach(function (t) {
        if (t.n.parentElement.closest('.gram')) return;  // grammar keeps its own tap
        var s = t.n.data, end = t.a + s.length, at = t.a, parts = [], link = t.n.parentElement.closest('a');
        segs.forEach(function (g) {
          var a = Math.max(g.index, t.a), b = Math.min(g.index + g.segment.length, end);
          if (a >= b) return;
          if (a > at) parts.push([s.slice(at - t.a, a - t.a)]);
          parts.push([s.slice(a - t.a, b - t.a), g.index, g.segment.length]);
          at = b;
        });
        if (!parts.length) return;
        if (at < end) parts.push([s.slice(at - t.a)]);
        t.n.replaceWith.apply(t.n, parts.map(function (p) {
          if (p.length < 2) return document.createTextNode(p[0]);
          var w = el(link ? 'span' : 'a', 'pw', p[0]);
          if (!link) w.href = '#';
          w.dataset.at = p[1];
          w.dataset.n = p[2];
          return w;
        }));
      });
      // from the tapped word on: the longest text that is a word, or ends like one (飲みます is 飲む)
      function find(a, len) {
        if (!ja && !zh) {  // a word as written, or its end after an apostrophe (l'école is école)
          var w = text.substr(a, len).toLowerCase(), hit = L.k[w] || L.k[w.split(/['’]/).pop()];
          return hit ? { n: len, ids: hit } : null;
        }
        if (zh) {  // the longest word the text from here starts with, as on the PC
          for (var z = Math.min(8, (text.slice(a).match(/^[㐀-鿿]+/) || [''])[0].length); z > 0; z--) if (L.k[text.substr(a, z)]) return { n: z, ids: L.k[text.substr(a, z)] };
          return null;
        }
        var rest = text.slice(a, a + 10), cut = rest.search(/[^ぁ-ゖァ-ヺー㐀-鿿々〆ヵヶ]/);
        rest = cut === 0 ? text.substr(a, len) : cut > 0 ? rest.slice(0, cut) : rest;
        for (var n = rest.length; n > 0; n--) {
          var s = rest.slice(0, n), ids = D.k[s];
          if (!ids) ahDeinflect(s).some(function (b) {
            // JMdict lists a する verb under its noun: 勉強して is 勉強
            ids = D.k[b.base] || (/する$/.test(b.base) && b.base.length > 3 && D.k[b.base.slice(0, -2)]);
            return ids;
          });
          if (ids) return { n: n, ids: ids };
        }
        return null;
      }
      // the reading; with its pitch known, the card's pitch graph instead (the same drawing as the PC's, made smaller):
      // high and low rails, a line through the dots, each mora under its dot. drop: the mora it falls after, 0 none
      function read(r, drop) {
        var mo = r.match(/.[ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ]?/g) || [];
        if (drop == null || !/^[ぁ-ゖァ-ヺー]+$/.test(r) || !mo.length) return el('span', 'ah-read', r);
        // 0 (はな 鼻) and N (はな 花) rise the same way: a hollow dot after them, as on the desktop graph, says what a
        // particle does next: stays high for 0, falls for N
        var N = mo.length, tail = drop === 0 || drop === N ? 1 : 0, S = 34, W = S * (N - 1 + tail) + 34, hi = 9, lo = 33;
        var x = function (i) { return 17 + i * S; };
        var y = function (i) { return (drop === 0 ? i > 0 : drop === 1 ? i === 0 : i > 0 && i < drop) ? hi : lo; };
        var g = '<line x1="3" x2="' + (W - 3) + '" y1="' + hi + '" y2="' + hi + '" stroke="currentColor" stroke-opacity=".18" stroke-dasharray="2 4"/>' +
                '<line x1="3" x2="' + (W - 3) + '" y1="' + lo + '" y2="' + lo + '" stroke="currentColor" stroke-opacity=".18" stroke-dasharray="2 4"/>' +
                '<polyline fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" points="' +
                mo.map(function (m, i) { return x(i) + ',' + y(i); }).join(' ') + '"/>';
        mo.forEach(function (m, i) { g += '<circle cx="' + x(i) + '" cy="' + y(i) + '" r="3.8" fill="currentColor"/><text x="' + x(i) + '" y="60" text-anchor="middle" fill="currentColor"></text>'; });
        if (tail) {
          var py = drop === 0 ? hi : lo;
          g += '<line x1="' + x(N - 1) + '" y1="' + y(N - 1) + '" x2="' + x(N) + '" y2="' + py + '" stroke="currentColor" stroke-width="1.6" stroke-opacity=".45"/>' +
               '<circle cx="' + x(N) + '" cy="' + py + '" r="3.8" fill="none" stroke="currentColor" stroke-width="1.6"/>';
        }
        var svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('class', 'ah-pg');
        svg.setAttribute('width', W); svg.setAttribute('height', 66); svg.setAttribute('viewBox', '0 0 ' + W + ' 66');
        svg.setAttribute('role', 'img'); svg.setAttribute('aria-label', r);
        svg.innerHTML = g;
        svg.querySelectorAll('text').forEach(function (t, i) { t.textContent = mo[i]; });
        return svg;
      }
      // pinyin with each syllable in its tone's colour (tones: a digit each, 5 neutral); the marks stay, so colour is
      // never the only cue
      function tones(r, t) {
        var s = el('span', 'ah-read ah-py');
        r.split(' ').forEach(function (p, i) { if (i) s.append(' '); s.append(el('span', 'ah-t' + (t[i] || 5), p)); });
        return s;
      }
      var pop = el('div', 'ah-pop');
      pop.hidden = true;
      pop.setAttribute('aria-live', 'polite');  // screen readers read the meaning when a tap opens it
      after.after(pop);
      var on = -1;
      sent.addEventListener('click', function (e) {
        var w = e.target.closest && e.target.closest('.pw');
        if (!w) return;
        e.preventDefault();  // not '#', and not Jisho for the bold word: the pop-up links there
        var a = +w.dataset.at, hit = on === a && !pop.hidden ? null : find(a, +w.dataset.n);
        sent.querySelectorAll('.pw.ah-on').forEach(function (x) { x.classList.remove('ah-on'); });
        if (on === a && !pop.hidden) { pop.hidden = true; on = -1; return; }  // a second tap closes it
        on = a;
        var upto = a + (hit ? hit.n : +w.dataset.n);
        sent.querySelectorAll('.pw').forEach(function (x) { if (+x.dataset.at >= a && +x.dataset.at < upto) x.classList.add('ah-on'); });
        pop.textContent = '';
        if (hit) hit.ids.forEach(function (i) {
          var en = L.e[i], item = el('div', 'ah-item'), head = el('div', 'ah-head'), st = el('span', 'ah-stack');
          if (!en) return;
          if (en[5]) st.append(tones(en[1], en[5]));
          else if (en[1] || (ja && en[4] != null)) st.append(read(en[1] || en[0], en[4]));
          st.append(el('span', 'ah-word', en[0]));
          head.append(st);
          if (en[3] & 2) head.append(el('span', 'ah-tag', say('Known')));
          item.append(head);
          if (en[6]) item.append(el('div', 'ah-info', en[6]));  // the form or gender: bebo · 1st person singular present
          item.append(el('div', 'ah-mean', en[2]));
          pop.append(item);
        });
        else pop.append(el('div', 'ah-msg', say('Not in the dictionary.')));
        var word = hit && L.e[hit.ids[0]] ? L.e[hit.ids[0]][0] : text.slice(a, upto);
        // a real link: AnkiDroid and AnkiMobile open it in the browser. Japanese: Jisho; the rest: Wiktionary's section
        var j = el('a', 'ah-jisho', ja ? 'Jisho' : 'Wiktionary');
        j.href = ja ? 'https://jisho.org/search/' + encodeURIComponent(word)
          : 'https://en.wiktionary.org/wiki/' + encodeURIComponent(word) + '#' + encodeURIComponent(L.n.replace(/ /g, '_'));
        j.title = say(ja ? 'Look up on Jisho' : 'More on Wiktionary');
        pop.append(j);
        pop.hidden = false;
      });
    })();
};
