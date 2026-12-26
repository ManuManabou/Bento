// Bento's Kanji Grid: one full-window sheet over the deck page, opened by window.bentoKanji(deckId) (the buttons are in ridge.js).
// Python (__init__.py _kanji, data in kanji.py) answers three messages: bento:kanji:<did> (the deck's kanji and list rows),
// bento:kanji:decks (the Japanese and Chinese decks, for the deck button) and bento:kanji:browse:<did>:<char>.
// The sheet follows settings.js: same fixed layer and blur, same Esc, Tab and backdrop rules. Data goes in with textContent only.

(() => {
  const NAMES = { m: 'Mature', y: 'Young', a: 'Ahead, not studied yet' };
  const CLS = { m: 'kg-m', y: 'kg-y', f: 'kg-f', a: 'kg-a' };
  const chars = s => [...String(s || '')];
  const stateOf = (c, by) => (by.get(c) || [])[1];

  // Pure helpers, no page needed: tests/test_kanji.js loads this file on its own. A kanji is [char, state, leech cards, notes].
  const P = {
    // the look of one tile (a class) and its state in words (the hover text)
    tile(k) {
      const s = CLS[k[1]] ? k[1] : 'a';
      return { cls: CLS[s], title: s === 'f' ? `Keeps failing: ${k[2]} leech card${k[2] === 1 ? '' : 's'}` : NAMES[s] };
    },
    // "96 of 370": learned kanji out of the row's own, or out of the row plus the list's missing ones with the lens on
    label(have, missing, lens, by) {
      const h = chars(have), n = h.filter(c => ['m', 'y'].includes(stateOf(c, by))).length;
      return `${n} of ${h.length + (lens ? chars(missing).length : 0)}`;
    },
    // shares (0 to 1) of the row's own kanji: learned, then failing; whatever is left is ahead
    bar(have, by) {
      const h = chars(have);
      if (!h.length) return { learned: 0, failing: 0 };
      const n = s => h.filter(c => s.includes(stateOf(c, by))).length / h.length;
      return { learned: n(['m', 'y']), failing: n(['f']) };
    },
    // a row with tiles that are all ahead folds shut, so a list you've barely started doesn't bury the ones you have.
    // rows: all of them, when given: if every row is all ahead (a new user) none folds, so the kanji show, greyed
    collapsed(have, by, rows) {
      const ahead = h => { h = chars(h); return h.length > 0 && h.every(c => stateOf(c, by) === 'a'); };
      return ahead(have) && !(rows && rows.every(r => !chars(r.have).length || ahead(r.have)));
    },
    // the failing kanji, most leech cards first
    worst(kanji) { return kanji.filter(k => k[1] === 'f').sort((a, b) => b[2] - a[2]); },
    // the lens folds a row's missing kanji behind one button; null when the row has none
    lens(missing, open) {
      const n = chars(missing).length;
      return n ? { show: open, label: `${open ? 'Hide' : 'Show'} ${n.toLocaleString('en-US')} not in your deck` } : null;
    },
    // the failing strip shows 14; a button opens the rest (label null when there is no rest)
    worstView(w, all) {
      const more = w.length - 14;
      return { shown: all ? w : w.slice(0, 14), label: more > 0 ? (all ? 'Show fewer' : `Show ${more} more`) : null };
    },
  };
  window.bentoKanjiPure = P;
  if (typeof document === 'undefined') return;

  const start = () => {
    if (document.getElementById('bento-kanji')) return;
    const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
    // a button; `on` is its pressed state (null for a plain action), `key` lets focus come back to it after a redraw
    const btn = (text, on, click, key) => {
      const b = el('button', 'kg-btn', text);
      b.type = 'button';
      if (on != null) b.setAttribute('aria-pressed', on);
      if (key) b.dataset.f = key;
      b.onclick = e => { if (e.detail) b.blur(); click(e); };
      return b;
    };
    const sheet = el('main');
    sheet.id = 'bento-kanji'; sheet.hidden = true; sheet.setAttribute('aria-label', 'Kanji Grid');
    document.body.appendChild(sheet);

    let wrap = null, D = null, by = new Map(), did = '', group = 'deck', lens = false, sel = null, opened = new Set(), ghosts = new Set(), allWorst = false;
    let decks = null, pop = false, opener = null, seq = 0, rover = null, note = 'Loading…';

    function tile(k, big) {
      const t = P.tile(k), b = el('button', `kg-t ${t.cls}${big ? ' kg-big' : ''}`, k[0]);
      b.type = 'button'; b.title = t.title; b.tabIndex = -1; b.dataset.f = (big ? 'b:' : 't:') + k[0];
      b.setAttribute('aria-label', `${k[0]}, ${t.title}`);
      b.setAttribute('aria-pressed', sel === k[0]);
      if (sel === k[0]) b.classList.add('kg-sel');
      if (k[1] === 'f') b.dataset.n = k[2];
      b.onclick = e => { if (e.detail) b.blur(); pick(k[0]); };
      return b;
    }
    // a list kanji the deck lacks (the lens)
    function ghost(ch) {
      const b = el('button', 'kg-t kg-x', ch);
      b.type = 'button'; b.title = 'On the list, not in your deck'; b.tabIndex = -1; b.dataset.f = 't:' + ch;
      b.setAttribute('aria-label', `${ch}, on the list, not in your deck`);
      b.setAttribute('aria-pressed', sel === ch);
      if (sel === ch) b.classList.add('kg-sel');
      b.onclick = e => { if (e.detail) b.blur(); pick(ch); };
      return b;
    }
    const pick = ch => { sel = sel === ch ? null : ch; draw(); };

    function row(r, rows) {
      const sec = el('section', 'kg-row'), head = el('div', 'kg-head');
      head.append(el('h2', 'kg-name', r.name), el('span', 'kg-count kg-num', P.label(r.have, r.missing, lens, by)));
      const b = P.bar(r.have, by), bar = el('div', 'kg-bar');
      const a = el('i', 'kg-bl'), f = el('i', 'kg-bf');
      a.style.width = b.learned * 100 + '%'; f.style.width = b.failing * 100 + '%';
      bar.append(a, f);
      sec.append(head, bar);
      if (P.collapsed(r.have, by, rows) && !opened.has(r.name)) {
        const o = btn(`${chars(r.have).length} ahead`, null, () => { opened.add(r.name); draw(); }, 'o:' + r.name);
        o.setAttribute('aria-expanded', 'false');
        sec.append(o);
        return sec;
      }
      const grid = el('div', 'kg-grid');
      chars(r.have).forEach(c => grid.append(tile(by.get(c), false)));
      sec.append(grid);
      const l = lens && P.lens(r.missing, ghosts.has(r.name));
      if (l) {
        if (l.show) chars(r.missing).forEach(c => grid.append(ghost(c)));
        const g = btn(l.label, l.show, () => { l.show ? ghosts.delete(r.name) : ghosts.add(r.name); draw(); }, 'x:' + r.name);
        g.classList.add('kg-fold');
        sec.append(g);
      }
      return sec;
    }

    function top() {
      const h = el('div', 'kg-top'), dw = el('div', 'kg-deckwrap');
      h.append(el('h1', '', D && D.lang === 'zh' ? 'Hanzi Grid' : 'Kanji Grid'));
      const dk = btn(D ? D.deck : 'Pick a deck', null, () => {
        pop = !pop;
        if (pop && !decks) pycmd('bento:kanji:decks', d => { decks = d || []; draw(); });
        draw();
      }, 'deck');
      dk.classList.add('kg-deck'); dk.setAttribute('aria-haspopup', 'true'); dk.setAttribute('aria-expanded', pop);
      dw.append(dk);
      if (pop) {
        const list = el('div', 'kg-pop');
        if (!decks) list.append(el('p', 'kg-empty', 'Loading…'));
        else if (!decks.length) list.append(el('p', 'kg-empty', 'No Japanese or Chinese decks yet. Add one and it’ll show up here.'));
        else decks.forEach(d => list.append(btn(d.name, String(d.did) === did, () => { pop = false; load(d.did); }, 'd:' + d.did)));
        dw.append(list);
      }
      h.append(dw, el('span', 'kg-fill'), btn('Close', null, shut, 'close'));
      wrap.append(h);
    }

    function body() {
      const c = D.counts, what = D.lang === 'zh' ? 'Hanzi' : 'Kanji', stats = el('div', 'kg-stats');
      [['Learned', c.learned], ['Keeps failing', c.failing, 'kg-fail'], ['Ahead', c.ahead], [what, c.total]].forEach(([n, v, x]) => {
        const s = el('div', 'kg-stat' + (x ? ' ' + x : ''));
        s.append(el('b', 'kg-num', v), el('span', '', n));
        stats.append(s);
      });
      wrap.append(stats);
      if (!c.total) { wrap.append(el('p', 'kg-empty', `No ${what.toLowerCase()} in this deck yet.`)); return; }

      const key = el('div', 'kg-key');
      [['kg-m', 'Mature'], ['kg-y', 'Young'], ['kg-f', 'Keeps failing'], ['kg-a', 'Ahead']].concat(lens && group !== 'deck' ? [['kg-x', 'On the list, not in your deck']] : []).forEach(([cls, n]) => {
        const i = el('span', 'kg-keyitem');
        i.append(el('i', 'kg-t kg-sw ' + cls), n);
        key.append(i);
      });
      wrap.append(key);

      const w = P.worst(D.kanji);
      if (w.length) {
        const sec = el('section', 'kg-worst'), grid = el('div', 'kg-grid');
        sec.append(el('h2', 'kg-lab', 'Keeps failing'));
        const v = P.worstView(w, allWorst);
        v.shown.forEach(k => grid.append(tile(k, true)));
        sec.append(grid);
        if (v.label) sec.append(btn(v.label, allWorst, () => { allWorst = !allWorst; draw(); }, 'worst'));
        wrap.append(sec);
      }

      const ctl = el('div', 'kg-ctl'), g = el('div', 'kg-group');
      g.append(el('span', 'kg-lab', 'Group by'));
      [['deck', 'Deck order']].concat(Object.keys(D.lists).map(k => [k, D.lists[k].label])).forEach(([k, n]) =>
        g.append(btn(n, group === k, () => { group = k; opened = new Set(); ghosts = new Set(); draw(); }, 'g:' + k)));
      ctl.append(g);
      if (group !== 'deck') ctl.append(btn(`${what} from the list you don’t have`, lens, () => { lens = !lens; draw(); }, 'lens'));
      wrap.append(ctl);

      const rows = group === 'deck' ? [{ name: 'In deck order', have: D.kanji.map(k => k[0]).join(''), missing: '' }] : D.lists[group].rows;
      rows.forEach(r => { if (r.have || (lens && r.missing)) wrap.append(row(r, rows)); });


      if (sel) {
        const k = by.get(sel), d = el('div', 'kg-detail');
        d.append(el('span', 'kg-big-ch', sel));
        const t = el('div', 'kg-dtext');
        t.append(el('b', '', k ? P.tile(k).title : 'On the list, not in your deck'));
        if (k) t.append(el('span', '', `In ${k[3]} note${k[3] === 1 ? '' : 's'}`));
        d.append(t);
        if (k) d.append(btn('Browse', null, () => pycmd(`bento:kanji:browse:${did}:${sel}`), 'browse'));
        wrap.append(d);
      }
    }

    function draw() {
      const at = document.activeElement, f = sheet.contains(at) && at.dataset.f, y = wrap ? wrap.scrollTop : 0;
      sheet.textContent = '';
      wrap = el('div', 'kg-wrap');
      sheet.append(wrap);
      top();
      if (D) body(); else wrap.append(el('p', 'kg-empty', note));
      wrap.scrollTop = y;
      rover = wrap.querySelector('.kg-sel') || wrap.querySelector('.kg-t');
      if (rover) rover.tabIndex = 0;
      if (f) { const n = [...sheet.querySelectorAll('[data-f]')].find(x => x.dataset.f === f); if (n) n.focus(); }
    }

    function load(id) {
      const mine = ++seq;
      did = String(id); D = null; sel = null; pop = false; opened = new Set(); note = 'Loading…';
      draw();
      pycmd('bento:kanji:' + did, d => {
        if (mine !== seq) return;
        D = d || null;
        if (D) { by = new Map(D.kanji.map(k => [k[0], k])); group = D.start; lens = false; ghosts = new Set(); allWorst = false; } else note = 'Couldn’t read that deck. Try another one, or restart Anki.';
        draw();
      });
    }

    function open(id) {
      if (sheet.hidden) {
        opener = document.activeElement;
        sheet.hidden = false; document.body.classList.add('in-kanji');
        pycmd('bento:kanji:on');
      }
      const first = id || window.bentoDeckId;
      if (first) load(first);
      else {
        seq++; D = null; note = 'Loading…'; draw();
        pycmd('bento:kanji:decks', d => {
          decks = d || [];
          if (decks.length) load(decks[0].did); else { note = 'No Japanese or Chinese decks yet. Add one and it’ll show up here.'; draw(); }
        });
      }
      const c = wrap.querySelector('button');
      if (c) c.focus();
    }

    function shut() {
      if (sheet.hidden) return;
      sheet.hidden = true; document.body.classList.remove('in-kanji');
      seq++; pop = false;
      pycmd('bento:kanji:off');
      if (opener && opener.focus) opener.focus();
      opener = null;
    }

    // Tab stays inside the sheet; tiles are one tab stop and the arrow keys walk them
    function keepIn(e) {
      const f = [...sheet.querySelectorAll('button')].filter(x => !x.disabled && x.tabIndex >= 0 && x.offsetParent);
      if (!f.length) return;
      const a = f[0], z = f[f.length - 1], at = document.activeElement;
      if (!sheet.contains(at) || at === (e.shiftKey ? a : z)) { e.preventDefault(); (e.shiftKey ? z : a).focus(); }
    }
    function walk(e) {
      const all = [...sheet.querySelectorAll('.kg-t:not(.kg-sw)')], i = all.indexOf(e.target);
      const j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: all.length - 1 }[e.key];
      if (j == null || j < 0 || j >= all.length) return;
      e.preventDefault(); all[j].focus();
    }
    document.addEventListener('keydown', e => {
      if (sheet.hidden) return;
      if (e.key === 'Tab') keepIn(e);
      else if (e.key === 'Escape') { e.stopPropagation(); if (pop) { pop = false; draw(); } else shut(); }
      else if (e.target.classList && e.target.classList.contains('kg-t')) walk(e);
    }, true);
    sheet.addEventListener('focusin', e => {
      const t = e.target;
      if (t.classList && t.classList.contains('kg-t') && !t.classList.contains('kg-sw')) { if (rover && rover !== t) rover.tabIndex = -1; t.tabIndex = 0; rover = t; }
    });
    // a click on the blurred backdrop shuts the sheet, but only when the press started there too (not a drag that ended on it)
    let down = null;
    sheet.addEventListener('pointerdown', e => { down = e.target; });
    sheet.addEventListener('click', e => {
      if (pop && !e.target.closest('.kg-deckwrap')) { pop = false; draw(); }
      if (e.target === sheet && down === sheet) shut();
    });

    window.bentoKanji = open;
  };
  if (document.readyState === 'loading') addEventListener('DOMContentLoaded', start); else start();
})();
