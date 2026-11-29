// The language picker on each deck-list row. window.ahLangs = {deck id: {lang, state: picked|guess|ask|none, quiet}}.
// quiet: shown on row hover or focus only (subdecks that follow a deck above, decks turned off).
// A native <select> (keyboard and screen readers for free). Talks to Python with pycmd("ah:lang:{did, lang}"); "" = not a language deck.
(() => {
  const R = window.ahLangs || {};
  const names = AH_LANGS.filter((l) => l.kind !== 'other').map((l) => l.en);
  const opt = (v, t) => `<option value="${v.replace(/"/g, '&quot;')}">${t.replace(/</g, '&lt;')}</option>`;
  document.querySelectorAll('tr.deck').forEach((tr) => {
    const L = R[tr.id], td = tr.querySelector('td.decktd');
    if (!L || !td || td.querySelector('.ah-lang')) return;
    const send = (lang) => pycmd('ah:lang:' + JSON.stringify({ did: +tr.id, lang }));
    const list = L.lang && !names.includes(L.lang) ? [...names, L.lang] : names;  // one typed in under "Something else"
    const box = document.createElement('span');
    box.className = `ah-lang ${L.state}${L.quiet ? ' quiet' : ''}`;
    box.innerHTML = `<select aria-label="Language of ${tr.querySelector('a.deck')?.textContent.replace(/"/g, '') || 'this deck'}">
        ${L.state === 'ask' ? '<option value="?" disabled>Which language?</option>' : ''}${list.map((n) => opt(n, n)).join('')}
        <option disabled>──────</option>${opt('…', 'Something else…')}${opt('', 'Not a language deck')}</select>
      <input type="text" placeholder="Which language?" aria-label="Your language" maxlength="40" spellcheck="false" hidden>`;
    const sel = box.querySelector('select'), own = box.querySelector('input');
    const reset = () => { sel.value = L.state === 'ask' ? '?' : L.state === 'none' ? '' : L.lang; };
    reset();
    if (L.state === 'guess') sel.title = 'Best guess. Pick one to be sure.';
    sel.onchange = () => {
      if (sel.value !== '…') return send(sel.value);
      own.hidden = false;
      own.focus();
    };
    own.onkeydown = (e) => {
      if (e.key === 'Enter' && own.value.trim()) send(own.value.trim());
      else if (e.key === 'Escape') { own.hidden = true; reset(); sel.focus(); }
    };
    box.onclick = (e) => e.stopPropagation();  // a click here isn't a click on the row
    td.append(box);
  });
})();
