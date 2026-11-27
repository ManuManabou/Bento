// Ink ridge: the deck list's review history as one hill line, with a faint wash under it.
// Hover a day, or focus it and use the arrow keys, to read that day's numbers.
window.sumiRidge = function (root, data) {
  const NS = "http://www.w3.org/2000/svg", W = 640, BASE = 104, H = 86, PAD = 8;
  const el = (p, tag, a) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
  const n = data.days.length, end = new Date(data.end + "T12:00");
  const dayOf = k => { const d = new Date(end); d.setDate(d.getDate() + k - (n - 1)); return d; };
  const list = data.days.map(([r, fresh, secs, again], k) => ({ d: dayOf(k), r, fresh, secs, again }))
    .concat(data.due.map((r, k) => ({ d: dayOf(n + k), r, due: true })));
  const stats = `<div class="sr-stats"><span><b>${data.avg}</b>a day on average</span><span><b>${data.pct}%</b>of days studied</span>
    <span><b>${data.longest}</b>${data.longest === 1 ? "day" : "days"} longest streak</span>
    <span><b>${data.current}</b>${data.current === 1 ? "day" : "days"} current streak</span></div>`;

  if (!data.days.some(x => x[0])) {
    root.innerHTML = `<p class="sr-empty">No reviews yet. Your study days show up here as a hill line.</p>`;
    return;
  }

  // 5-day mean so it reads as hills; history and the due days are smoothed apart
  const sm = list.map((x, i) => { let s = 0, c = 0;
    for (let k = i - 2; k <= i + 2; k++) if (list[k] && !list[k].due === !x.due) { s += list[k].r; c++; } return s / c; });
  const top = Math.max(1, ...sm), step = (W - PAD * 2) / (list.length - 1);
  const X = i => PAD + step * i, Y = i => BASE - H * sm[i] / top;
  const line = (a, b) => { let p = `M${X(a)} ${Y(a)}`;
    for (let i = a + 1; i <= b; i++) p += `Q${X(i - 1)} ${Y(i - 1)} ${(X(i - 1) + X(i)) / 2} ${(Y(i - 1) + Y(i)) / 2}`;
    return p + `L${X(b)} ${Y(b)}`; };

  root.innerHTML = `<div class="sr-tip" aria-live="polite"></div>
    <svg viewBox="0 0 ${W} ${BASE + 24}" tabindex="0" role="img"
      aria-label="Reviews per day. Use the left and right arrow keys to read each day."></svg>${stats}`;
  const svg = root.querySelector("svg"), tip = root.querySelector(".sr-tip"), t = n - 1;
  const lg = el(el(svg, "defs", {}), "linearGradient", { id: "sr-wash", x1: 0, y1: 0, x2: 0, y2: 1 });
  el(lg, "stop", { offset: 0, "stop-color": "currentColor", "stop-opacity": .13 });
  el(lg, "stop", { offset: 1, "stop-color": "currentColor", "stop-opacity": 0 });
  el(svg, "path", { d: line(0, t) + `L${X(t)} ${BASE}L${X(0)} ${BASE}Z`, fill: "url(#sr-wash)" });
  el(svg, "path", { d: line(0, t), class: "sr-line" });
  if (data.due.length) el(svg, "path", { d: line(t, list.length - 1), class: "sr-due" });
  el(svg, "line", { x1: PAD, x2: W - PAD, y1: BASE, y2: BASE, class: "sr-base" });
  list.forEach((x, i) => { if (x.d.getDate() === 1) el(svg, "text", { x: X(i), y: BASE + 18 }).textContent =
    x.d.toLocaleDateString("en-NZ", { month: "short" }); });
  el(svg, "line", { x1: X(t), x2: X(t), y1: Y(t), y2: BASE, class: "sr-now" });
  el(svg, "circle", { cx: X(t), cy: Y(t), r: 3.5, class: "sr-now-dot" });
  const cur = el(svg, "g", { class: "sr-cursor" });
  const cl = el(cur, "line", { y2: BASE }), cd = el(cur, "circle", { r: 3.5 });

  const plural = (v, one, many) => `${v.toLocaleString()} ${v === 1 ? one : many}`;
  const mins = s => s < 60 ? "under a minute" : plural(Math.round(s / 60), "min", "min");
  function show(i) {
    const x = list[i], date = x.d.toLocaleDateString("en-NZ", { weekday: "short", day: "numeric", month: "short" });
    let body;
    if (x.due) body = `<span>${plural(x.r, "card", "cards")} due</span>`;
    else if (!x.r) body = `<span>No reviews</span>`;
    else body = `<span>${plural(x.r, "review", "reviews")} · ${plural(x.fresh, "new card", "new cards")}</span>
      <span>${mins(x.secs)} · ${Math.round(100 * (x.r - x.again) / x.r)}% right</span>`;
    tip.innerHTML = `<b>${date}${i === t ? " (today)" : ""}</b>${body}`;
    // slide the readout to sit over the day, kept inside the frame
    const w = root.clientWidth, px = X(i) / W * svg.getBoundingClientRect().width, half = tip.offsetWidth / 2;
    tip.style.left = Math.min(Math.max(px - half, 0), w - tip.offsetWidth) + "px";
    cl.setAttribute("x1", X(i)); cl.setAttribute("x2", X(i)); cl.setAttribute("y1", Y(i));
    cd.setAttribute("cx", X(i)); cd.setAttribute("cy", Y(i));
    cur.classList.toggle("on", i !== t);
    sel = i;
  }
  let sel = t;
  const at = e => { const b = svg.getBoundingClientRect();
    return Math.min(list.length - 1, Math.max(0, Math.round(((e.clientX - b.left) / b.width * W - PAD) / step))); };
  svg.addEventListener("pointermove", e => show(at(e)));
  svg.addEventListener("pointerleave", () => show(t));
  svg.addEventListener("blur", () => show(t));
  svg.addEventListener("keydown", e => {
    const k = { ArrowLeft: sel - 1, ArrowRight: sel + 1, Home: 0, End: t }[e.key];
    if (k === undefined) return;
    e.preventDefault(); show(Math.min(list.length - 1, Math.max(0, k)));
  });
  show(t);
};
