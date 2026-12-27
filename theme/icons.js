// Deck icons. The deck list gets a slot before each deck name (faint on hover); clicking it opens a grid of Bento's line icons
// with a None choice. The pick goes to Python as bento:icon:<deck id>:<key> (empty key = none) and is saved in the config's
// "icons" map. The deck page's title shows the same icon. Data comes from the page head (__init__.py): bentoIcons, bentoIconData.
(() => {
  // Bento's words in the language picked (window.bentoWords, from helper/i18n.py); the English is the key and the fallback
  const bt = (s, v) => { s = (globalThis.bentoWords || {})[s] || s; return v ? s.replace(/\{(\w+)\}/g, (m, k) => k in v ? v[k] : m) : s; };
  // the picker's group headings (icons.json, in English): shown in the language picked. The icon names stay English (tooltips only)
  const group = g => ({ "Study": bt("Study"), "Languages": bt("Languages"), "Japan": bt("Japan"), "China": bt("China"), "Korea": bt("Korea"),
    "Russia": bt("Russia"), "France": bt("France"), "Spain": bt("Spain"), "England": bt("England"), "Germany": bt("Germany"), "Italy": bt("Italy"),
    "Portugal": bt("Portugal"), "Science and maths": bt("Science and maths"), "Medicine": bt("Medicine"), "People and the world": bt("People and the world"),
    "Life and hobbies": bt("Life and hobbies") })[g] || g;
  const svg = (key, px) => { const i = (window.bentoIconData || {}).icons || {};
    return i[key] ? `<svg viewBox="0 0 24 24" width="${px}" height="${px}" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${i[key]}</svg>` : ""; };
  const PLUS = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
  let open = null;  // the picker on screen: { box, btn }

  function close(focus) {
    if (!open) return;
    open.box.remove(); open.btn.classList.remove("on"); open.btn.setAttribute("aria-expanded", "false");
    if (focus) open.btn.focus();
    open = null;
  }

  function show(slot, did, name) {
    const D = window.bentoIconData, cur = window.bentoIcons[did] || "";
    const box = document.createElement("div");
    box.className = "sumi-pick"; box.setAttribute("role", "group"); box.setAttribute("aria-label", bt("Pick an icon"));
    const none = `<button type="button" class="none" data-k="" aria-pressed="${!cur}">${bt("None")}</button>`;
    box.innerHTML = none + D.groups.map(([g, keys]) => `<p class="gh">${group(g)}</p>` + keys.map(k =>
      `<button type="button" data-k="${k}" title="${D.names[k]}" aria-label="${D.names[k]}" aria-pressed="${cur === k}">${svg(k, 20)}</button>`).join("")).join("");
    slot.appendChild(box);
    // room: it opens below the slot, or above when the window is shorter than that. --z scales it, so measure in screen px
    const z = box.getBoundingClientRect().width / box.offsetWidth || 1, r = slot.getBoundingClientRect();
    const below = innerHeight - r.bottom - 8, above = r.top - 8, up = below < Math.min(box.offsetHeight * z, 360 * z) && above > below;
    box.classList.toggle("up", up);
    box.style.maxHeight = Math.min(360, (up ? above : below) / z) + "px";
    return box;
  }

  function slotFor(did, name) {
    const slot = document.createElement("span"), btn = document.createElement("button");
    slot.className = "sumi-ic"; btn.type = "button"; btn.setAttribute("aria-haspopup", "true"); btn.setAttribute("aria-expanded", "false");
    const paint = () => { const k = window.bentoIcons[did];
      btn.className = "sumi-icb" + (k && svg(k, 1) ? "" : " empty");
      btn.innerHTML = k && svg(k, 1) ? svg(k, 18) : PLUS;
      btn.setAttribute("aria-label", k ? bt("Change icon for {name}", { name }) : bt("Add an icon for {name}", { name })); };
    paint();
    btn.onclick = e => {
      e.stopPropagation(); e.preventDefault();
      const was = open && open.btn === btn; close();
      if (was) return;
      const box = show(slot, did, name);
      open = { box, btn }; btn.classList.add("on"); btn.setAttribute("aria-expanded", "true");
      (box.querySelector('[aria-pressed="true"]') || box.querySelector("button")).focus();
      box.onclick = ev => {
        const b = ev.target.closest("button"); if (!b) return;
        ev.stopPropagation(); ev.preventDefault();
        const k = b.dataset.k;
        if (k) window.bentoIcons[did] = k; else delete window.bentoIcons[did];
        pycmd("bento:icon:" + did + ":" + k);
        close(true); paint();
      };
    };
    slot.appendChild(btn);
    return slot;
  }

  addEventListener("DOMContentLoaded", () => {
    if (!window.bentoIcons || !window.bentoIconData) return;
    const page = document.documentElement.dataset.sumi;
    if (page === "decks") {
      document.querySelectorAll("tr.deck").forEach(row => {
        const a = row.querySelector("td.decktd a.deck"), did = row.id;
        if (a && /^\d+$/.test(did)) a.before(slotFor(did, a.textContent.trim()));
      });
      document.addEventListener("click", e => { if (open && !e.target.closest(".sumi-pick")) close(); });
      document.addEventListener("keydown", e => {
        if (e.key === "Escape" && open) { e.stopPropagation(); close(true); }  // (Settings has its own Escape; this one only fires with a picker open)
      }, true);
    } else if (page === "overview") {
      const h = document.querySelector("h3"), k = window.bentoIcons[window.bentoDeckId];
      if (h && k && svg(k, 1)) h.insertAdjacentHTML("afterbegin", `<span class="sumi-tic">${svg(k, 32)}</span>`);
    }
  });
})();
