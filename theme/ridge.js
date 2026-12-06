// Sumi charts: the deck list chart (heatmap or momentum) and the All stats page. Numbers come from ridge.py.
(() => {
const NS = "http://www.w3.org/2000/svg", W = 680;
const RANGE = { 90: "3 months", 182: "6 months", 365: "1 year" };
const el = (p, tag, a) => { const e = document.createElementNS(NS, tag); for (const k in a) e.setAttribute(k, a[k]); p.appendChild(e); return e; };
const num = v => v.toLocaleString("en-NZ");
const plural = (v, one, many) => `${num(v)} ${v === 1 ? one : many}`;
const fmt = d => d.toLocaleDateString("en-NZ", { weekday: "short", day: "numeric", month: "short" });
const mon = d => d.toLocaleDateString("en-NZ", { month: "short" });
const monthName = d => d.toLocaleDateString("en-NZ", { month: "long", year: "numeric" });
const nice = v => { v = Math.max(1, v); const p = 10 ** Math.floor(Math.log10(v)); return [1, 2, 2.5, 5, 10].map(m => m * p).find(m => m >= v); };
const mean = a => a.length ? a.reduce((s, v) => s + v, 0) / a.length : 0;
const sum = (a, k) => a.reduce((s, x) => s + x[k], 0);
const pct = (part, all) => all ? Math.round(100 * part / all) : 0;
const esc = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
const time = s => s < 3600 ? `${Math.round(s / 60)} min` : `${num(+(s / 3600).toFixed(s < 36000 ? 1 : 0))} h`;
const store = {  // the picked range and view, kept between visits
  get(k, d) { try { const v = JSON.parse(localStorage.getItem("sumi:" + k)); return v ?? d; } catch (e) { return d; } },
  set(k, v) { try { localStorage.setItem("sumi:" + k, JSON.stringify(v)); } catch (e) { } },
};
const ALL = 9999;  // All time: the deck list chart only (All stats sums by these fixed windows)
const SHORT = { 90: "3M", 182: "6M", 365: "1Y", [ALL]: "All" };  // the deck list's tight labels; the full name stays for screen readers
const rangeNav = all => `<nav class="range" aria-label="How far back">${Object.entries(all ? { ...RANGE, [ALL]: "All time" } : RANGE)
  .map(([v, t]) => all ? `<button class="btn" data-r="${v}" aria-label="${t}" title="${t}">${SHORT[v]}</button>`
    : `<button class="btn" data-r="${v}">${t}</button>`).join("")}</nav>`;

// ridge.py's history -> days (oldest first, the last one is today) and the days ahead with cards due
function unpack(h) {
  const end = new Date(h.end + "T12:00"), n = h.days.length;
  const at = k => { const d = new Date(end); d.setDate(d.getDate() + k); return d; };
  return {
    days: h.days.map(([r, fresh, secs, again], i) => ({ d: at(i - n + 1), r, fresh, secs, again, today: i === n - 1 })),
    due: h.due.map((r, k) => ({ d: at(k + 1), r, due: true })),
  };
}

// what the readout says for one day
function dayText(x) {
  const head = `<b>${fmt(x.d)}${x.today ? " (today)" : ""}</b>`;
  if (x.due) return head + `<span>${plural(x.r, "card", "cards")} due</span>`;
  if (!x.r) return head + `<span>No reviews</span>`;
  const m = x.secs < 60 ? "under a minute" : `${Math.round(x.secs / 60)} min`;
  return head + `<span>${plural(x.r, "review", "reviews")} · ${plural(x.fresh, "new card", "new cards")}</span>
    <span>${m} · ${pct(x.r - x.again, x.r)}% right</span>`;
}

// the deck list's click card: a heading with a small tag, a few figures, and a thin bar for % right
function card(head, tag, rows, right, off) {
  return `<div class="ch"><b>${head}</b>${tag ? `<em${off ? ' class="off"' : ""}>${tag}</em>` : ""}</div>`
    + `<dl>${rows.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("")}</dl>`
    + (right == null ? "" : `<div class="acc"><i style="width:${right}%"></i></div><div class="accl"><span>Right</span><span>${right}%</span></div>`);
}
const dayHead = x => fmt(x.d) + (x.today ? " (today)" : "");
const dayRows = x => x.due ? [["Due", num(x.r)]] : x.r ? [["Reviews", num(x.r)], ["New cards", num(x.fresh)], ["Time", dur(x.secs)]] : [["No reviews", ""]];
const dayRight = x => x.due || !x.r ? null : pct(x.r - x.again, x.r);

// slide a readout so it sits over px (in the box's own pixels), kept inside the box
function place(tip, box, px) {
  tip.style.left = Math.min(Math.max(px - tip.offsetWidth / 2, 0), box.clientWidth - tip.offsetWidth) + "px";
}
const boxes = new Set();  // each chart box sets box.reshow; re-place the readouts when the window changes size
addEventListener("resize", () => boxes.forEach(b => b.reshow && b.reshow()));
// a press anywhere outside a chart closes its pinned card. Pointerdown runs before click, so a day click elsewhere can still open one
addEventListener("pointerdown", e => boxes.forEach(b => b.close && !b.contains(e.target) && b.close()));

// ---------------- the deck list chart ----------------
const x0 = 52, x1 = 566, rx = x1 + 26, TOP = 34, BASE = 160, H = 184, MISS = 2;  // MISS: a day off, the same small ring in every view
const dur = s => s < 60 ? `${Math.round(s)}s` : time(s);  // 4s, 12 min, 3.5 h
const ICON = d => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"
  stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
const CHEVRON = ICON("M9 6l6 6-6 6"), BACK = ICON("M15 6l-6 6 6 6");
// the deck list's sections, and what each one is, in plain words. Settings shows and hides them (window.sumiSecs)
const SECTIONS = [
  ["chart", "Chart", "Heatmap or Momentum, over the range you pick."],
  ["row", "Stats row", "Today, this week, your streak and daily average."],
  ["mom", "Momentum", "Your score out of 100, and what moves it."],
];
const weekday = d => d.toLocaleDateString("en-NZ", { weekday: "long" });
const zone = v => v >= 70 ? "Strong" : v >= 40 ? "Steady" : "Slipping";
// a week's cards against the week before, as a count (a percentage blows up after a quiet week). past: a day you point at
const weekSay = (wr, pr, past) => { const d = wr - pr, w = past ? "the week before" : "last week";
  return d > 0 ? `${num(d)} more than ${w}` : d < 0 ? `${num(-d)} fewer than ${w}` : `Same as ${w}`; };
// one day against your usual day, as a count
const daySay = (r, avg) => { const a = Math.round(avg);
  return !r ? "Day off" : r === a ? "Your usual day" : r > a ? `${num(r - a)} over your usual day` : `${num(a - r)} under your usual day`; };
// the streak at the end of day i. live: today, which doesn't break it until it's over
const streakAt = (days, i, live) => { let j = live && !days[i].r ? i - 1 : i, n = 0; while (j >= 0 && days[j].r) { n++; j--; } return n; };
// four gold levels: cuts at the 25th, 50th and 80th percentile of the studied days. 0 is a day off
const levels = counts => { const s = counts.filter(Boolean).sort((a, b) => a - b), q = p => s[Math.floor(p * (s.length - 1))];
  if (!s.length) return r => r ? 4 : 0;
  const c = [q(.25), q(.5), q(.8)]; return r => !r ? 0 : r <= c[0] ? 1 : r <= c[1] ? 2 : r <= c[2] ? 3 : 4; };
// a typed date: "1 Sept 2025" (any month name of 3+ letters) or 2025-09-01. null when it isn't a real day
const MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"];
function parseDay(s) {
  s = String(s || "").trim().toLowerCase(); let m, y, mo, d;
  if ((m = s.match(/^(\d{4})-(\d{1,2})-(\d{1,2})$/))) [y, mo, d] = [+m[1], +m[2], +m[3]];
  else if ((m = s.match(/^(\d{1,2})\s+([a-z]{3,})\.?,?\s+(\d{4})$/))) [d, mo, y] = [+m[1], MONTHS.findIndex(n => n.startsWith(m[2])) + 1, +m[3]];
  else return null;
  const t = new Date(y, mo - 1, d, 12);
  return mo && t.getMonth() === mo - 1 && t.getDate() === d ? t.toLocaleDateString("en-CA") : null;
}
// All time as year strips: a square per week (in its Monday's year), each year's total summed by day.
// i: the week's last day (the row follows it). When the span ends today the rest of this year waits as dashed squares (fut)
function yearWeeks(days, a, b) {
  const ys = new Map(), year = y => ys.get(y) || ys.set(y, { y, total: 0, weeks: [] }).get(y);
  for (let k = a; k <= b; k++) year(new Date(days[k].d).getFullYear()).total += days[k].r;
  const d0 = new Date(days[a].d), back = (d0.getDay() + 6) % 7, end = new Date(days[b].d).getFullYear(), now = b === days.length - 1;
  for (let w = 0; ; w++) {
    const m = a - back + 7 * w, md = new Date(d0.getFullYear(), d0.getMonth(), d0.getDate() - back + 7 * w, 12), y = md.getFullYear();
    if (m > b && (!now || y > end)) break;
    let r = 0; for (let k = Math.max(a, m); k <= Math.min(b, m + 6); k++) r += days[k].r;
    year(y).weeks.push({ w: Math.min(52, Math.floor((md - new Date(y, 0, 1, 12)) / 6048e5)), d: md, r, i: Math.min(b, m + 6), fut: m > b });
  }
  return [...ys.values()].sort((p, q) => p.y - q.y);
}
// the six-cell row's numbers for day i. c: avg, waiting, goal, current, longest, ifToday, momNow (today's settled score), first, done
function rowData(days, mom, i, c) {
  const live = i === days.length - 1, x = days[i], avg = Math.round(c.avg) || 1, rs = k => k >= 0 ? days[k].r : 0;
  const span = (a, b) => { const o = []; for (let k = a; k <= b; k++) o.push(rs(k)); return o; };
  const add = (s, v) => s + v, wk = span(i - 6, i), prev = span(i - 13, i - 7), ws = wk.reduce(add, 0), ps = prev.reduce(add, 0);
  const mark = c.goal || avg, year = days.slice(-365), on = year.filter(d => d.r).length;
  let upto = 0, all = 0; days.forEach((d, k) => { all += d.r; if (k <= i) upto += d.r; });
  const m = live ? Math.round(c.momNow) : Math.round(mom[i]), seg = mom.slice(Math.max(0, i - 59), i + 1).map(Math.round);
  if (live) seg[seg.length - 1] = m;
  const long = d => new Date(d).toLocaleDateString("en-NZ", { day: "numeric", month: "short", year: "numeric" });
  return { live,
    day: { n: x.r, mark, top: Math.max(2 * mark, x.r), sub: !live ? daySay(x.r, avg) : c.waiting ? `of ${num(c.waiting)} waiting` : "Nothing waiting" },
    week: { n: ws, wk, prev, cap: live ? "This week" : "That week", sub: weekSay(ws, ps, !live) },
    mom: { n: m, zone: zone(m), ifToday: live && c.ifToday > m ? c.ifToday : 0, when: c.done ? "tomorrow" : "today", seg },
    usual: { n: avg, pct: pct(on, year.length - year.findIndex(d => d.r)) },
    streak: { n: live ? c.current : streakAt(days, i, false), sub: `longest ${num(c.longest)}`,
      last: span(i - 13, i).map((r, k) => ({ r, today: i - 13 + k === days.length - 1 })) },
    all: { n: upto, frac: all ? upto / all : 0, sub: c.first < 0 ? "No reviews yet"
      : live ? "since " + new Date(days[c.first].d).toLocaleDateString("en-NZ", { month: "short", year: "numeric" }) : "by " + long(x.d) } };
}
window.sumiDaySay = daySay; window.sumiStreakAt = streakAt; window.sumiLevels = levels; window.sumiParseDay = parseDay;
window.sumiLevelOf = (counts, rs) => rs.map(levels(counts)); window.sumiYearWeeks = yearWeeks; window.sumiRowData = rowData;
// the momentum dial: now as the arc, the number and its zone in the middle
function dial(now, z) {
  const cx = 95, cy = 92, r = 78, pt = v => { const a = Math.PI * (1 - v / 100); return [cx + r * Math.cos(a), cy - r * Math.sin(a)]; };
  const arc = v => { const [x, y] = pt(v); return `M${cx - r} ${cy}A${r} ${r} 0 0 1 ${x.toFixed(1)} ${y.toFixed(1)}`; };
  return `<path class="track" d="${arc(100)}"/>${now ? `<path class="fill" d="${arc(now)}"/>` : ""}
    <text class="n" x="${cx}" y="${cy - 8}" text-anchor="middle">${now}</text><text class="z" x="${cx}" y="${cy + 12}" text-anchor="middle">${z}</text>
    <text class="ends" x="${cx - r}" y="${cy + 14}" text-anchor="middle">0</text><text class="ends" x="${cx + r}" y="${cy + 14}" text-anchor="middle">100</text>`;
}
// Momentum, 0 to 100: your recent pace against your usual. Pace is cards a day with older days counting less (it halves
// every 4 days), in usual days: 1 is your average. Momentum is 100 x/(x+.3), so 70 (Strong) is 70% of your usual pace,
// your usual pace is 77 and double it is 87. One day counts at most 3x your average. Studying never costs you momentum; a day off does.
const PACE = 1 - Math.pow(.5, 1 / 4), K = .3;
const momOf = x => 100 * x / (x + K), paceOf = m => K * m / (100 - m);
const momStep = (m, r, avg) => { const x = paceOf(m);
  return r ? Math.max(m, momOf(x + PACE * (Math.min(r, 3 * avg) / avg - x))) : momOf(x * (1 - PACE)); };
// usual days of study (r = avg) from this momentum until Strong
const daysToStrong = m => { let n = 0; while (m < 70 && n < 99) { m = momStep(m, 1, 1); n++; } return n; };
window.sumiMomRun = (avg, days) => { let m = 0; return days.map(r => (m = momStep(m, r, avg))); };
window.sumiDaysToStrong = daysToStrong;
// momentum: the streak in words, then the dial (now and its zone) beside where it goes next. Figures out of 100, no +0 or −24
function momSay(now, next, miss, streak, done, extra = "", toStrong = 0) {
  const run = streak > 1 ? `${num(streak)} days in a row.` : streak ? "Day one of a new run." : "Study today to start a run.";
  const row = (n, say) => `<b>${n}</b><span>${say}</span>`;
  return `<p class="mline">${run}</p><div class="optA"><svg class="dial" viewBox="0 0 190 112" role="button" tabindex="0"
    aria-label="Momentum ${now} out of 100, ${zone(now)}. Show the momentum chart">${dial(now, zone(now))}</svg><div class="rows">`
    + (next > now ? row(next, done ? "if you study tomorrow" : "if you study today") : "")
    + row(miss, "after a day off") + (toStrong ? row(plural(toStrong, "day", "days"), "of your usual to reach Strong") : "") + extra + `</div></div>`;
}
// the span's name on the Dates button and the card: the years only when it crosses one
function spanLabel(a, b) {
  const [x, y] = [a, b].map(v => new Date(v + "T12:00")), yr = x.getFullYear() !== y.getFullYear();
  const say = d => d.getDate() + " " + mon(d) + (yr ? " " + d.getFullYear() : "");
  return say(x) + " – " + say(y);
}
// the summary card's numbers for those days. right is null with no reviews, so it never says 0%
const spanSum = days => { const r = sum(days, "r"), again = sum(days, "again");
  return { n: days.length, on: days.filter(x => x.r).length, r, right: r ? Math.round(100 * (r - again) / r) : null, secs: sum(days, "secs") }; };
// a short span has few or no 1sts of the month, so the momentum line gets a date every few days. 0: month names
const dayStep = len => len < 62 ? Math.ceil(len / 6) : 0;
// up to a year the heatmap is one row of days; a longer span is the month grid
const byMonth = len => len > 400;
window.sumiByMonth = byMonth;
window.sumiWeek = weekSay; window.sumiMom = momSay;  // the tests call them straight
window.sumiSpanSum = spanSum; window.sumiDayStep = dayStep; window.sumiSpanLabel = spanLabel;
// a typed date before the first review or after today snaps to that edge (ISO strings sort as dates). Blank: none
const pickDay = (v, first, last) => !v ? null : v < first ? first : v > last ? last : v;
window.sumiPickDay = pickDay;
const motion = matchMedia("(prefers-reduced-motion: no-preference)").matches && !("still" in document.documentElement.dataset);
// smooth curve through every point (Catmull-Rom)
const curve = P => P.reduce((d, c, i) => {
  if (!i) return `M${c[0]} ${c[1]}`;
  const a = P[i - 2] || P[i - 1], b = P[i - 1], e = P[i + 1] || c;
  return d + `C${b[0] + (c[0] - a[0]) / 6} ${b[1] + (c[1] - a[1]) / 6} ${c[0] - (e[0] - b[0]) / 6} ${c[1] - (e[1] - b[1]) / 6} ${c[0]} ${c[1]}`;
}, "");

// ---- the four small charts in the stats row, all 150 x 28. data-tip is the hover readout, data-day jumps the heatmap ----
const GW = 150, GH = 28, short = d => d.toLocaleDateString("en-NZ", { weekday: "short", day: "numeric", month: "short" });
const mini = (body, label) => `<svg class="g" viewBox="0 0 ${GW} ${GH}" role="img" aria-label="${label}">${body}</svg>`;
const tipOf = (x, more = "") => esc(`${short(x.d)} · ${x.r ? plural(x.r, "card", "cards") : "no reviews"}${more}`);
// today: one bar, ink for right and red for wrong, a tick at your average (or your goal, when you've set one).
// Reaching the goal puts an accent cap just past the bar's end (past, so the red end stays seen). Click a part to browse those cards
function gToday(x, avg, goal) {
  const mark = goal || avg, top = Math.max(x.r, mark, 1) * 1.15, X = v => GW * v / top, ok = x.r - x.again;
  return mini(`<rect x="0" y="11" width="${GW}" height="6" rx="1" class="g-base"/>
    <rect x="0" y="9" width="${X(ok)}" height="10" class="g-hit" data-browse="today" data-tip="${plural(ok, "right", "right")} · click to see today's cards"/>
    <rect x="0" y="11" width="${X(ok)}" height="6" rx="1" class="g-ink" pointer-events="none"/>
    ${x.again ? `<rect x="${X(ok)}" y="9" width="${X(x.again)}" height="10" class="g-hit" data-browse="again" data-tip="${plural(x.again, "wrong", "wrong")} · click to see them"/>
    <rect x="${X(ok) + 1}" y="11" width="${Math.max(0, X(x.again) - 1)}" height="6" rx="1" class="g-warn" pointer-events="none"/>` : ""}
    ${goal && x.r >= goal ? `<rect x="${X(x.r) + 1}" y="11" width="3" height="6" rx="1" class="g-acc" pointer-events="none"/>` : ""}
    <line x1="${X(mark)}" x2="${X(mark)}" y1="6" y2="22" class="g-tick"/>
    <text x="${X(mark)}" y="${GH}" class="g-lab" text-anchor="middle">${goal ? "goal" : "avg"}</text>`,
    goal ? "Today's cards, right and wrong, against your goal" : "Today's cards, right and wrong, against your average");
}
// a stats row cell: caption, big number with its unit, a small chart, a line under it
const cell = (cap, n, unit, chart, sub, act = "") =>
  `<div${act}><span class="cap">${cap}</span><b>${num(n)}<small>${unit}</small></b>${chart}<p>${sub}</p></div>`;
// the Today cell. goal: 1 to 999 reviews a day, anything else is off. The deck list's stats row only (deck pages don't pass one)
function todayCell(x, avg, goal, waiting) {
  goal = Number.isInteger(goal) && goal >= 1 && goal <= 999 ? goal : 0;
  return cell("Today", x.r, goal ? `/ ${goal}` : x.r === 1 ? "card" : "cards", gToday(x, avg, goal),
    x.r ? `${dur(x.secs)} · ${pct(x.r - x.again, x.r)}% right` : waiting ? `${plural(waiting, "card", "cards")} waiting` : "Nothing due",
    x.r ? ` class="act" data-browse="today" role="button" tabindex="0" aria-label="See today's cards in Browse"` : "");
}
window.sumiToday = todayCell;  // the tests call it straight
// this week: seven bars, last week as faint ghosts behind
function gWeek(wk, prev, at) {
  const top = Math.max(1, ...wk.map(x => x.r), ...prev.map(x => x.r)), bw = 14, gap = (GW - 7 * bw) / 6;
  const h = v => Math.max(v ? 2 : 0, (GH - 2) * v / top);
  return mini(wk.map((x, i) => { const X = i * (bw + gap);
    return `<rect x="${X}" y="${GH - h(prev[i].r)}" width="${bw}" height="${h(prev[i].r)}" class="g-ghost"/>
      <rect x="${X + 3}" y="${GH - h(x.r)}" width="${bw - 6}" height="${h(x.r)}" class="g-ink"/>
      <rect x="${X - gap / 2}" y="0" width="${bw + gap}" height="${GH}" class="g-hit" data-day="${at + i}" data-tip="${tipOf(x, ` (last week ${num(prev[i].r)})`)}"/>`; }).join(""),
    "Cards each day this week, with last week behind");
}
// streak: the last 14 days as squares, the current run in ink, today in the accent (an outline until you study)
function gStreak(days, at, run) {
  const s = 8, gap = (GW - 14 * s) / 13;
  return mini(days.map((x, i) => `<rect x="${i * (s + gap)}" y="${(GH - s) / 2}" width="${s}" height="${s}" rx="1.5"
    class="${x.today ? (x.r ? "g-acc" : "g-accw") : !x.r ? "g-miss" : run(at + i) ? "g-ink" : "g-old"}"/>
    <rect x="${i * (s + gap) - gap / 2}" y="0" width="${s + gap}" height="${GH}" class="g-hit" data-day="${at + i}" data-tip="${tipOf(x)}"/>`).join(""),
    "The last 14 days, studied or missed");
}
// average: the last 30 days as slim bars, the same as this week's, your average dashed
function gAvg(days, at, avg) {
  const top = Math.max(1, avg, ...days.map(x => x.r)), w = GW / 30, h = v => Math.max(v ? 2 : 0, (GH - 2) * v / top);
  return mini(`${days.map((x, i) => `<rect x="${i * w + .75}" y="${GH - h(x.r)}" width="${w - 1.5}" height="${h(x.r)}" class="g-ink"/>
    <rect x="${i * w}" y="0" width="${w}" height="${GH}" class="g-hit" data-day="${at + i}" data-tip="${tipOf(x)}"/>`).join("")}
    <line x1="0" x2="${GW}" y1="${GH - h(avg)}" y2="${GH - h(avg)}" class="g-avg"/>`,
    "Cards each day for the last 30 days, with your average");
}

window.sumiRidge = (root, data, mini) => {
  const { days: DAYS, due: DUE } = unpack(data), N = DAYS.length;
  const YEAR = DAYS.slice(-365), AVG = mean(YEAR.filter(x => x.r).map(x => x.r)) || 1;  // one average everywhere: the last year's
  const step1 = (m, r) => momStep(m, r, AVG);  // the maths is at the top of the file
  const MOM = [], STREAK = [];
  // history before the first day shown is unknown, so warm up as if it looked like the first four weeks
  const seed = DAYS.slice(0, 28).reduce((m, x) => step1(m, x.r), 0);
  DAYS.reduce(([m, s], x) => { m = step1(m, x.r); s = x.r ? s + 1 : 0; MOM.push(m); STREAK.push(s); return [m, s]; }, [seed, 0]);
  let span = null, range = store.get("range", 182), view = store.get("view", "heat"), first = true, heatAt = i => i;  // heatAt: a day's place on the heatmap
  if (!RANGE[range] && range !== ALL) range = 182;
  if (!["heat", "mom"].includes(view)) view = "heat";
  // stats hidden: one quiet button to bring them back. The class also hides Bento Helper's numbers
  // the swap cross-fades (a view transition), unless motion is reduced (checked live: Settings can change it)
  // returns when the new block is in, so Settings redraws its rows from the new window.sumiSecs (not the old "Hidden")
  const on = store.get("stats", true), redraw = v => { store.set("stats", v); const go = () => sumiRidge(root, data, mini);
    return document.startViewTransition && motion && !("still" in document.documentElement.dataset) ? document.startViewTransition(go).updateCallbackDone : go(); };
  document.documentElement.classList.toggle("sumi-nostats", !on);
  const ALLROW = ["stats", "Stats block", "The whole block. Hidden, one button brings it back."];
  if (!mini) window.sumiSecs = { rows: () => [[...ALLROW, on]], set: (k, v) => k === "stats" && redraw(v) };
  if (!on) { root._drag?.abort(); root.innerHTML = `<button class="btn" data-show>Show stats</button>`; root.firstChild.onclick = () => redraw(true); return; }

  if (mini) {  // the deck overview: just this deck's Days chart, 6 months, no controls
    root.innerHTML = `<span class="cap">Last 6 months</span><div class="chart heat"><div class="tip" aria-live="polite"></div>
      <svg tabindex="0" role="img" aria-label="Cards studied in this deck each day. Use the arrow keys to move between days."></svg></div>
      <div class="ctrl"><span class="grow"></span>${window.sumiKanji ? `<button class="btn" data-kanji>${window.sumiKanji}</button>` : ""}<button class="btn" data-hide>Hide stats</button></div>`;
    root.querySelector("[data-hide]").onclick = () => redraw(false);
    const kg = root.querySelector("[data-kanji]"); if (kg) kg.onclick = () => window.bentoKanji && window.bentoKanji();
    const box = root.querySelector(".chart"), days = DAYS.slice(-182), list = days.concat(DUE.slice(0, 14));
    const t = days.length - 1, p = days[t].r ? t : t - 1;
    return mount(box, heatView({ svg: box.querySelector("svg"), days, list, t, p, off: N - days.length }), p);
  }

  // view 1: momentum as a brush stroke. Thick ink when you're strong, a thin dry line when you're slipping
  // All time passes months (mo): each point is that month's average, the last one is now
  function momentumView({ svg, list, p, m, mo }) {
    // 1 year and All time get a taller stroke, so the long line keeps its ups and downs
    const BASE = list.length > 200 || mo ? 280 : 160, H = BASE + 24;
    svg.querySelector("#sumi-wash").setAttribute("y2", BASE);
    const L = 2, step = (x1 - L) / list.length, X = i => L + step * (i + .5), Y = v => BASE - (BASE - TOP) * v / 100;
    const cursor = el(svg, "line", { class: "cursor" });
    el(svg, "line", { x1: L, x2: x1, y1: BASE, y2: BASE, class: "base" });
    const P = m.map((v, i) => [X(i), Y(v)]), past = P.slice(0, p + 1);
    const ink = el(svg, "g");
    if (first && motion) {  // the stroke paints itself in, left to right
      const clip = el(el(svg, "clipPath", { id: "sumi-reveal" }), "rect", { x: 0, y: 0, width: 0, height: H });
      const a = el(clip, "animate", { attributeName: "width", from: 0, to: W, dur: "1.3s", begin: "indefinite", fill: "freeze",
        calcMode: "spline", keyTimes: "0;1", keySplines: ".3 .6 .2 1" });
      ink.setAttribute("clip-path", "url(#sumi-reveal)"); requestAnimationFrame(() => a.beginElement());
    }
    el(ink, "path", { d: curve(past) + `L${P[p][0]} ${BASE}L${P[0][0]} ${BASE}Z`, fill: "url(#sumi-wash)" });
    const w = v => .45 + 1.9 * v / 100;
    const up = past.map(([x, y], i) => [x, y - w(m[i])]), lo = past.map(([x, y], i) => [x, y + w(m[i])]).reverse();
    el(ink, "path", { d: curve(up) + curve(lo).replace(/^M/, "L") + "Z", class: "brush" });
    el(svg, "path", { d: curve(P.slice(p)), class: "keep" + (first && motion ? " fade" : "") });  // if you keep going

    const many = mo || list.length > 550;  // years of history: just the years, month names would crowd
    const every = mo ? 0 : dayStep(list.length);
    let named = false;
    list.forEach((x, i) => { const d = x.d; if (every ? i % every : d.getDate() !== 1 || many && d.getMonth() || mo && !i) return;
      el(svg, "line", { x1: X(i), x2: X(i), y1: BASE, y2: BASE + 4, class: "base" });
      el(svg, "text", { x: X(i), y: BASE + 17, "text-anchor": "middle" }).textContent = every ? d.getDate() + " " + mon(d) : many ? d.getFullYear()
        : mon(d) + (list.length > 200 && (!named || !d.getMonth()) ? " " + d.getFullYear() : "");
      named = true; });
    el(svg, "circle", { cx: P[p][0], cy: P[p][1], r: 8, class: "halo" });
    el(svg, "circle", { cx: P[p][0], cy: P[p][1], r: 3.5, class: "now" });

    // the range rail: best, now, lowest. Labels stack downwards so close values don't overlap; ticks stay true
    const shown = m.slice(0, p + 1), marks = [["Best", Math.max(...shown)], [span && span[1] < N - 1 ? "End" : "Now", m[p]], ["Lowest", Math.min(...shown)]];
    el(svg, "line", { x1: rx, x2: rx, y1: Y(marks[0][1]), y2: Y(marks[2][1]), class: "rail" });
    let last = -99;
    marks.forEach(([label, v]) => {
      const y = Y(v), ty = Math.max(y, last + 28); last = ty;
      el(svg, "line", { x1: rx - 4, x2: rx + 4, y1: y, y2: y, class: "rail" });
      el(svg, "text", { x: rx + 10, y: ty + 2, class: "big" }).textContent = Math.round(v);
      el(svg, "text", { x: rx + 10, y: ty + 14 }).textContent = label;
    });

    const pts = list.map((x, i) => {
      const v = Math.round(m[i]), dv = i ? v - Math.round(m[i - 1]) : 0;
      return { x: P[i][0], y: P[i][1], c: [X(i), TOP - 8, X(i), BASE], r: 3.5, hide: i === p,
        card: mo ? card(monthName(x.d), "", [[i === p ? "Momentum now" : "Average momentum", v]])
          : card(dayHead(x), "", [...dayRows(x), i > p ? ["Momentum if you study", v]
            : ["Momentum", `${v} · ${dv > 0 ? "+" : dv < 0 ? "−" : "±"}${Math.abs(dv)}`]], dayRight(x)) };
    });
    return { h: H, pts, cursor, at: fx => Math.floor((fx - L) / step), keys: { ArrowLeft: -1, ArrowRight: 1 } };
  }

  // view 2: the heatmap, a gold square a day. Four levels of gold by the range's own quartiles, a faint square for a day off,
  // a dashed outline for the days ahead, a gold edge on today. One row of weeks, up to a year (longer spans use stripView)
  function heatView({ svg, days, list, t, p, off }) {
    const long = list.length > 200, gap = (a, b) => Math.round((b - a) / 864e5), dow = d => (d.getDay() + 6) % 7;
    const segs = [[0, list[0].d]];
    const rows = segs.map(([s, d], k) => ({ s, e: k + 1 < segs.length ? segs[k + 1][0] - 1 : list.length - 1,
      a: new Date(d.getFullYear(), d.getMonth(), d.getDate() - dow(d), 12) }));  // a: the Monday each row lines up from
    const per = Math.max(...rows.map(r => Math.floor(gap(r.a, list[r.e].d) / 7) + 1));
    const cell = Math.min(28, (W - 8 - x0) / per), sq = cell - Math.max(2, cell * .16), gy = 24, band = 7 * cell + 30, h = gy + rows.length * band + 20;
    const rowOf = i => rows.findIndex(r => i <= r.e);
    const at = i => { const k = rowOf(i), d = list[i].d;
      return [x0 + cell * (Math.floor(gap(rows[k].a, d) / 7) + .5), gy + k * band + cell * (dow(d) + .5)]; };
    const lvl = levels(days.map(x => x.r));

    rows.forEach((_, k) => [["Mon", 0], ["Wed", 2], ["Fri", 4]].forEach(([d, r]) =>
      el(svg, "text", { x: 0, y: gy + k * band + cell * (r + .5) + 4 }).textContent = d));
    let named = false, end = [];  // the first month and each January carry the year; a name that would overlap the last one is skipped
    list.forEach((x, i) => {
      const [cx, cy] = at(i), d = x.d, k = rowOf(i), lx = cx - cell / 2 + 2;
      if ((d.getDate() === 1 || i === rows[k].s && (d.getDate() < 20 || span)) && lx > (end[k] || 0)) {  // each month's name sits under its first day
        const tx = el(svg, "text", { x: lx, y: gy + k * band + 7 * cell + 16 });
        tx.textContent = mon(d) + (long && (!named || !d.getMonth()) ? " " + d.getFullYear() : "");
        end[k] = lx + (tx.getComputedTextLength?.() || tx.textContent.length * 6) + 6;
        named = true;
      }
      const cls = i > t ? "h-fut" : x.r ? "h-l" + lvl(x.r) : "h-off";
      el(svg, "rect", { x: cx - sq / 2, y: cy - sq / 2, width: sq, height: sq, rx: 2, "data-i": i, class: cls + (off + i === N - 1 ? " h-today" : "") });
    });

    // the key: less to more in the four golds, the best day on the right
    const studied = days.filter(x => x.r).map(x => x.r);
    if (studied.length) {
      const ly = h - 6, kx = x0 + 34;
      el(svg, "text", { x: x0, y: ly + 4 }).textContent = "Less";
      [1, 2, 3, 4].forEach(v => el(svg, "rect", { x: kx + (v - 1) * 14, y: ly - 5, width: 10, height: 10, rx: 2, class: "h-l" + v }));
      el(svg, "text", { x: kx + 4 * 14 + 4, y: ly + 4 }).textContent = "More";
      el(svg, "text", { x: x0 + per * cell, y: ly + 4, "text-anchor": "end" }).textContent = `Best day ${num(Math.max(...studied))}`;
    }

    const pts = list.map((x, i) => {
      // a streak is yours, not a deck's: the deck page (mini) counts one deck's days, so it says nothing about streaks
      const [cx, cy] = at(i), s = STREAK[off + i], say = mini || i > p ? "" : s ? `Day ${s}` : "Streak broken";
      return { x: cx, y: cy, sq, fut: i > t,
        html: dayText(x) + (!say ? "" : s ? `<span>Day ${s} of a streak</span>` : `<span>${say}</span>`),
        card: card(dayHead(x), say, dayRows(x), dayRight(x), !!say && !s) };
    });
    const clamp = (v, hi) => Math.max(0, Math.min(hi, Math.floor(v)));
    return { h, pts, day: k => off + k, at: (fx, fy) => { const k = clamp((fy - gy) / band, rows.length - 1), r = rows[k];
        const i = r.s + gap(list[r.s].d, r.a) + clamp((fx - x0) / cell, per - 1) * 7 + clamp((fy - gy - k * band) / cell, 6);
        return Math.max(r.s, Math.min(r.e, i)); },
      keys: { ArrowLeft: -7, ArrowRight: 7, ArrowUp: -1, ArrowDown: 1 } };
  }

  // view 2 for All time and spans over 400 days: a strip of weekly squares per year, the year's total on the right
  // (summed by day), and the whole total at the foot. A square's day (for the row) is its week's last day
  function stripView({ svg, a, b }) {
    const ys = yearWeeks(DAYS, a, b), R = 64, pitch = (W - x0 - R) / 53, sq = pitch - 2.4, gy = 20, rh = sq + 14;
    const lvl = levels(ys.flatMap(y => y.weeks.filter(w => !w.fut).map(w => w.r)));
    const grid = {}, pts = [], last = ys.length - 1;
    ["Jan", "Apr", "Jul", "Oct"].forEach((m, k) => el(svg, "text", { x: x0 + 13 * k * pitch, y: 11 }).textContent = m);
    ys.forEach((Y, row) => { const top = gy + row * rh, now = row === last ? " now" : "";
      el(svg, "text", { x: 0, y: top + sq, class: "big" + now }).textContent = Y.y;
      el(svg, "text", { x: W, y: top + sq, "text-anchor": "end", class: "big" + now }).textContent = num(Y.total);
      Y.weeks.forEach(w => { const x = x0 + w.w * pitch, k = pts.length;
        el(svg, "rect", { x, y: top, width: sq, height: sq, rx: 2, "data-i": k,
          class: (w.fut ? "h-fut" : w.r ? "h-l" + lvl(w.r) : "h-off") + (!w.fut && w.i === N - 1 ? " h-today" : "") });
        grid[row * 53 + w.w] = k;
        pts.push({ x: x + sq / 2, y: top + sq / 2, sq, fut: w.fut, i: w.i, row, col: w.w,
          card: card("Week of " + w.d.toLocaleDateString("en-NZ", { day: "numeric", month: "short", year: "numeric" }), w.fut ? "To come" : "",
            w.fut ? [["Not yet", ""]] : [["Reviews", num(w.r)]]) }); });
    });
    const h = gy + ys.length * rh + 26, ly = h - 6;
    el(svg, "line", { x1: x0, x2: W, y1: h - 22, y2: h - 22, class: "base" });
    el(svg, "text", { x: x0, y: ly }).textContent = "One square a week";
    if (range === ALL && !span) {
      const first = DAYS.findIndex(x => x.r), t = el(svg, "text", { x: W, y: ly, "text-anchor": "end" });
      t.textContent = first < 0 ? "No reviews yet" : `All time since ${DAYS[first].d.toLocaleDateString("en-NZ", { month: "short", year: "numeric" })}  `;
      if (first >= 0) el(t, "tspan", { class: "acc" }).textContent = num(sum(DAYS, "r"));
    }
    const clamp = (v, hi) => Math.max(0, Math.min(hi, Math.floor(v)));
    const start = Math.max(0, pts.findIndex(q => q.i === N - 1 && !q.fut), pts.filter(q => !q.fut).length - 1);
    return { h, pts, start, day: k => pts[k].i,
      at: (fx, fy) => { const row = clamp((fy - gy) / rh, last), col = clamp((fx - x0) / pitch, 52);
        if (grid[row * 53 + col] !== undefined) return grid[row * 53 + col];
        let best = 0, bd = 1e9; pts.forEach((q, k) => { const dd = Math.abs(q.row - row) * 99 + Math.abs(q.col - col); if (dd < bd) { bd = dd; best = k; } });
        return best; },
      keys: { ArrowLeft: -1, ArrowRight: 1 } };
  }

  // the stats row: today, this week, streak, average. These don't change with the range
  function glance() {
    const x = DAYS[N - 1], wk = DAYS.slice(-7), prev = DAYS.slice(-14, -7), wr = sum(wk, "r"), pr = sum(prev, "r");
    const studied = YEAR.filter(x => x.r), avg = Math.round(AVG);
    const cur = data.current, best = data.longest;
    // the current run: back from today (or yesterday, if today isn't done yet) to the last day off
    let e = x.r ? N - 1 : N - 2, s = e; while (s >= 0 && DAYS[s].r) s--;
    const run = i => i > s && i <= e;
    return todayCell(x, avg, data.goal, data.due_today)
      + cell("This week", wr, wr === 1 ? "card" : "cards", gWeek(wk, prev, N - 7),
        !wr ? "Nothing yet this week" : pr ? weekSay(wr, pr) : dur(sum(wk, "secs")))
      + cell("Streak", cur, cur === 1 ? "day" : "days", gStreak(DAYS.slice(-14), N - 14, run),
        !cur ? "Study today to start one" : cur >= best ? "Your longest yet" : `longest ${best} · ${best - cur + 1} to beat it`)
      + cell("Average", avg, "a day", gAvg(DAYS.slice(-30), N - 30, avg), `studied ${pct(studied.length, YEAR.length - YEAR.findIndex(x => x.r))}% of days`,
        ` class="act" data-stats role="button" tabindex="0" aria-label="Open All stats"`);
  }

  // the momentum section: one plain line, a few numbers and a nudge. Reads the whole history, so the range doesn't change it
  function momentum() {
    const t = N - 1, done = DAYS[t].r > 0, p = done ? t : t - 1, streak = data.current;
    const now = Math.round(MOM[p]);
    const next = Math.round(done ? step1(MOM[t], DUE[0]?.r || Math.round(AVG)) : step1(MOM[p], Math.round(AVG)));
    const miss = Math.round(step1(MOM[p], 0)), from = Math.max(0, N - 365);
    const shown = MOM.slice(from, p + 1), bi = shown.indexOf(Math.max(...shown)), best = DAYS[from + bi].d, top = Math.round(shown[bi]);
    const d1 = DUE[0]?.r || 0, d2 = DUE[1]?.r || 0, waiting = data.due_today;
    const nudge = done
      ? (d1 ? `<b>Today's done.</b> ${plural(d1, "review is", "reviews are")} due tomorrow. Skip it and they roll into ${weekday(DUE[1].d)}`
          + (d2 ? `, on top of ${num(d2)} more.` : ".") : `<b>Today's done.</b> Nothing's due tomorrow.`)
      : waiting ? `<b>${plural(waiting, "review is", "reviews are")} waiting today.</b> Skip today and they roll into tomorrow`
          + (streak ? `, and your ${streak}-day streak ends.` : ".")
      : `<b>Nothing's due today.</b>` + (streak ? ` A few new cards keep your ${streak}-day streak going.` : "");
    return `<div class="mhead"><span class="cap">Momentum</span>${window.sumiKanji ? `<button class="btn" data-kanji>${window.sumiKanji}</button>` : ""}</div>
      ${momSay(now, next, miss, streak, done, top > now ? `<b>${top}</b><span>your best, ${best.getDate()} ${mon(best)}</span>` : "", daysToStrong(now))}
      <p class="mnudge">${nudge}</p>`;
  }
  root.innerHTML = `<div class="ctrl"><nav class="range views" aria-label="Chart">${[["heat", "Heatmap"], ["mom", "Momentum"]].map(([v, t]) =>
      `<button class="btn" data-v="${v}">${t}</button>`).join("")}</nav><span class="grow"></span>
      ${rangeNav(true)}<span class="dates"><input type="date" class="from" aria-label="From"> – <input type="date" class="to" aria-label="To"></span><button class="btn ico" data-stats aria-label="All stats" title="All stats">${CHEVRON}</button></div>
    <div class="chart heat"><div class="tip" aria-live="polite"></div><svg tabindex="0" role="img"
      aria-label="Cards studied each day, one ink drop per day. Use the arrow keys to move between days."></svg></div>
    <div class="chart mom"><div class="tip" aria-live="polite"></div><svg tabindex="0" role="img"
      aria-label="Your study momentum each day. Use the left and right arrow keys to read each day."></svg></div>
    <div class="sum" hidden></div>
    <div class="glance">${glance()}</div><section class="msec">${momentum()}</section>`;
  const q = s => root.querySelector(s);
  // each section on or off from Settings, kept between visits. Hidden sections are a class on the root
  const secs = { chart: true, row: true, mom: true, ...store.get("sections", {}) };
  // with every section off the control row goes too (no-all), so nothing is left behind
  const sync = () => { SECTIONS.forEach(([k]) => root.classList.toggle("no-" + k, !secs[k])); root.classList.toggle("no-all", SECTIONS.every(([k]) => !secs[k])); };
  const setSec = (k, v) => { secs[k] = v; folding(); store.set("sections", secs); sync(); if (k === "chart") showView(); };
  window.sumiSecs = { rows: () => [...SECTIONS.map(([k, n, say]) => [k, n, say, secs[k]]), [...ALLROW, true]],
    set: (k, v) => k === "stats" ? redraw(v) : k in secs && setSec(k, v) };
  // .anim lets a toggled section fold in (sumi.css). Only for the fold: left on, a chart shown by the view switch would fold in too
  let foldT; const folding = () => { root.classList.add("anim"); clearTimeout(foldT); foldT = setTimeout(() => root.classList.remove("anim"), 400); };
  sync();
  // one chart slot: the Days / Momentum toggle picks which one shows
  function showView(fade) {
    root.querySelectorAll("[data-v]").forEach(b => b.setAttribute("aria-pressed", b.dataset.v === view));
    ["heat", "mom"].forEach(k => { q(".chart." + k).hidden = k !== view; });
    const box = q(".chart." + view);
    if (box.reshow) box.reshow();
    if (fade && motion) box.animate([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 260, easing: "ease-out" });
  }

  // hover, arrow keys and the readout for one chart
  function mount(box, v, start) {
    const svg = box.querySelector(":scope > svg"), tip = box.querySelector(".tip"), hdot = el(svg, "circle", { class: "hdot" }), hsq = el(svg, "rect", { class: "hsq", rx: 3 });
    svg.setAttribute("viewBox", `0 0 ${W} ${v.h}`);
    boxes.add(box);
    let sel, open = null;  // open: the drop whose card is showing. The deck list's card only opens on a click
    function pin() {  // the card sits beside its drop: to the right, or to the left near the edge
      tip.hidden = open === null;
      if (open === null) return;
      // z: the page's zoom on wide windows. Screen sizes are divided by it, the card's left and top are unzoomed
      const bb = box.getBoundingClientRect(), z = bb.width / box.offsetWidth || 1;
      const pt = v.pts[open], b = svg.getBoundingClientRect(), sc = b.width / z / W, gap = pt.r * sc + 12;
      const x = pt.x * sc, y = (b.top - bb.top) / z + pt.y * sc;
      tip.innerHTML = pt.card;
      const w = tip.offsetWidth, h = tip.offsetHeight;
      tip.style.left = (x + gap + w <= box.clientWidth ? x + gap : x - gap - w) + "px";
      tip.style.top = Math.max(-8, Math.min(box.clientHeight - h + 8, y - h / 2)) + "px";
    }
    function show(i, pick) {
      sel = Math.min(v.pts.length - 1, Math.max(0, i));
      const pt = v.pts[sel];
      if (!pt) return;
      if (v.cursor) ["x1", "y1", "x2", "y2"].forEach((k, j) => v.cursor.setAttribute(k, pt.c[j]));
      hsq.setAttribute("visibility", pt.sq ? "visible" : "hidden");  // a square: an ink frame around it
      if (pt.sq) { const z = pt.sq + 4; hsq.setAttribute("x", pt.x - z / 2); hsq.setAttribute("y", pt.y - z / 2); hsq.setAttribute("width", z); hsq.setAttribute("height", z); }
      hdot.setAttribute("class", pt.ring ? "hring" : "hdot");
      hdot.setAttribute("visibility", pt.hide || pt.sq ? "hidden" : "visible");
      hdot.setAttribute("r", pt.r); hdot.setAttribute("cx", pt.x); hdot.setAttribute("cy", pt.y);
      if (mini) { tip.innerHTML = pt.html; place(tip, box, pt.x / W * svg.getBoundingClientRect().width); return; }
      if (pick) open = pick === "toggle" && open === sel ? null : sel;
      pin();
    }
    svg.onpointermove = e => { const b = svg.getBoundingClientRect(), k = W / b.width;
      show(v.at((e.clientX - b.left) * k, (e.clientY - b.top) * k)); };
    svg.onpointerleave = () => show(open ?? start);
    svg.onblur = () => { open = null; show(start); };
    svg.onclick = () => show(sel, "toggle");
    svg.onkeydown = e => { const d = v.keys[e.key], k = d !== undefined ? sel + d : { Home: 0, End: start }[e.key];
      if (k !== undefined) { e.preventDefault(); show(k, open !== null); }
      else if (e.key === "Enter" || e.key === " ") { e.preventDefault(); show(sel, "toggle"); }
      else if (e.key === "Escape" && open !== null) { open = null; show(sel); } };
    box.reshow = () => show(sel);
    box.len = v.pts.length;
    box.at = e => { const b = svg.getBoundingClientRect(), k = W / b.width;
      return Math.max(0, Math.min(v.pts.length - 1, v.at((e.clientX - b.left) * k, (e.clientY - b.top) * k))); };
    box.show = show;
    box.close = () => { if (open !== null) { open = null; show(start); } };
    show(start);
  }

  function draw() {
    root.querySelectorAll("[data-r]").forEach(b => b.setAttribute("aria-pressed", !span && +b.dataset.r === range));
    // a picked span shows just its days: no days ahead, and a past span is all settled
    const days = span ? DAYS.slice(span[0], span[1] + 1) : DAYS.slice(-range), list = span ? days : days.concat(DUE.slice(0, range > 200 ? 30 : 14));
    const t = days.length - 1, off = span ? span[0] : N - days.length, done = days[t].r > 0 || off + t < N - 1, p = done ? t : Math.max(0, t - 1);  // p: the last day that's settled
    // past momentum, then where you'll be if you keep going
    const m = list.map((_, i) => i <= p ? MOM[off + i] : null);
    for (let i = p + 1; i < list.length; i++) m[i] = step1(m[i - 1], i === t || !list[i].r ? Math.round(AVG) : list[i].r);  // nothing due: assume a usual day

    // All time and spans over 400 days: the heatmap is year strips, a square a week. All time's momentum goes by month
    const all = range === ALL && !span, long = all || byMonth(days.length), hs = q(".chart.heat > svg");
    const byDay = k => Math.min(N - 1, off + k);  // a point's first (or last) day, for drag-to-pick
    let heat = () => heatView({ svg: hs, days, list, t, p, off }), mom = () => momentumView({ svg: q(".chart.mom > svg"), list, p, m }), byMon = byDay;
    if (long) heat = () => stripView({ svg: hs, a: off, b: off + t });
    hs.setAttribute("aria-label", long ? "Reviews each week, one gold square per week and a row per year. Use the arrow keys to move between weeks."
      : "Cards studied each day, one gold square per day. Use the arrow keys to move between days.");
    if (all) {
      const ms = [];
      days.forEach((x, j) => { const i = off + j, d = x.d, k = d.getFullYear() * 12 + d.getMonth(), c = ms.at(-1);
        if (c && c.k === k) { c.r += x.r; c.n += x.r ? 1 : 0; c.secs += x.secs; c.again += x.again; c.mom += MOM[i]; c.len++; c.e = i; }
        else ms.push({ k, d: new Date(d.getFullYear(), d.getMonth(), 1, 12), r: x.r, n: x.r ? 1 : 0, secs: x.secs, again: x.again, mom: MOM[i], len: 1, e: i }); });
      const mm = ms.map(c => c.mom / c.len); mm[mm.length - 1] = m[p];  // the line ends on today's momentum
      mom = () => momentumView({ svg: q(".chart.mom > svg"), list: ms, p: ms.length - 1, m: mm, mo: true, ms });
      byMon = (k, end) => end ? ms[k].e : ms[k].e - ms[k].len + 1;
    }
    [["heat", heat], ["mom", mom]].forEach(([k, view]) => {
      const box = q(".chart." + k), svg = box.querySelector(":scope > svg");
      svg.innerHTML = k === "heat" ? "" : `<defs><linearGradient id="sumi-wash" x1="0" x2="0" y1="${TOP}" y2="${BASE}" gradientUnits="userSpaceOnUse">
        <stop offset="0" stop-color="var(--ink)" stop-opacity=".16"/><stop offset="1" stop-color="var(--ink)" stop-opacity="0"/></linearGradient></defs>`;
      const v = view();
      if (k === "heat") heatAt = long ? i => { const j = v.pts.findIndex(x => x.i >= i); return j < 0 ? v.pts.length - 1 : j; } : i => i - off;
      box.toDay = k === "mom" ? (all ? byMon : byDay) : long ? (j, end) => end ? v.pts[j].i : Math.max(off, v.pts[j].i - 6) : byDay;
      mount(box, v, k === "heat" ? (long ? v.start : p) : all ? v.pts.length - 1 : p);
      if (!first && motion) svg.animate([{ opacity: .2 }, { opacity: 1 }], { duration: 280, easing: "ease-out" });  // a new range fades in
    });

    first = false;
  }

  // the stats row: hover a part of a small chart and the line under it says what it is
  const cells = [...q(".glance").children];
  cells.forEach(c => { c.lastElementChild._def = c.lastElementChild.innerHTML; });
  q(".glance").onpointerover = e => { const c = e.target.closest(".glance > div"); if (!c) return;
    const t = e.target.closest("[data-tip]"), p = c.lastElementChild;
    p.innerHTML = t ? t.dataset.tip : p._def; };
  q(".glance").onpointerleave = () => cells.forEach(c => { c.lastElementChild.innerHTML = c.lastElementChild._def; });
  // a new goal from Settings: the Today tile redraws at once, behind the open sheet (theme/__init__.py _set)
  window.sumiGoal = g => {
    const t = document.createElement("template");
    t.innerHTML = todayCell(DAYS[N - 1], Math.round(AVG), data.goal = g, data.due_today);
    const c = t.content.firstElementChild;
    c.lastElementChild._def = c.lastElementChild.innerHTML;
    cells[0].replaceWith(c); cells[0] = c;
  };

  const setView = v => { if (v !== view) { view = v; store.set("view", view); showView(true); } };
  function act(t) {
    const b = t.closest("button"), d = b ? b.dataset : {};
    if (d.r && (+d.r !== range || span)) { span = null; range = +d.r; store.set("range", range); draw(); paint(); return; }
    if ("clear" in d) return setSpan(null);
    if (d.v) return setView(d.v);
    if ("kanji" in d) return window.bentoKanji && window.bentoKanji();
    if (t.closest(".dial")) { if (!secs.chart) setSec("chart", true); setView("mom"); showView(); return; }
    if (t.closest("[data-stats]")) return openStats();  // before days: the Average cell's whole box, chart too, opens All stats
    const day = t.closest("[data-day]");  // a day in a small chart: show it on the heatmap
    if (day) { setView("heat"); q(".chart.heat").show(heatAt(+day.dataset.day), true); return; }
    const br = t.closest("[data-browse]");
    if (br) return pycmd("sumi:browse:" + br.dataset.browse);
  }
  // a picked span: the From and To boxes, a drag across either chart, and a card that sums it up
  const sm = q(".sum"), fromBox = q(".dates .from"), toBox = q(".dates .to");
  const iso = i => DAYS[i].d.toLocaleDateString("en-CA"), say = (a, b) => spanLabel(iso(a), iso(b));
  const dayOf = v => DAYS.findIndex((_, i) => iso(i) === v);
  fromBox.min = toBox.min = iso(0); fromBox.max = toBox.max = iso(N - 1);
  q(".dates").onchange = () => { const f = pickDay(fromBox.value, iso(0), iso(N - 1)), t = pickDay(toBox.value, iso(0), iso(N - 1));
    if (f && t) setSpan(dayOf(f), dayOf(t)); else paint(); };  // blank box: put back what's shown
  function setSpan(a, b) { span = a == null ? null : [Math.min(a, b), Math.max(a, b)]; draw(); paint(); }
  function paint() {
    const [a, b] = span || [range === ALL ? 0 : Math.max(0, N - range), N - 1];  // no pick yet: what's on screen
    fromBox.value = iso(a); toBox.value = iso(b);
    sm.hidden = !span;
    if (!span) return;
    const s = spanSum(DAYS.slice(a, b + 1));
    sm.innerHTML = `<div class="hd">${say(a, b)}<small>${plural(s.n, "day", "days")}</small></div>
      <div><b>${num(s.r)}</b><span>reviews</span></div>
      <div><b>${s.on}<small> of ${s.n}</small></b><span>days studied</span></div>
      <div><b>${s.right == null ? "–" : s.right + "%"}</b><span>right</span></div>
      <div><b>${s.secs ? time(s.secs) : "–"}</b><span>time</span></div>
      <button class="btn" data-clear>Clear</button>`;
  }
  // drag: points under the pointer, faded drops or a band while it moves, the span on release
  let from = null, to = null, moved = false, dragBox = null;
  function mark(a, b) {
    const lo = Math.min(a, b), hi = Math.max(a, b);
    dragBox.querySelectorAll("[data-i]").forEach(c => c.classList.toggle("out", a != null && (+c.dataset.i < lo || +c.dataset.i > hi)));
    const ms = q(".chart.mom > svg"); ms.querySelector("rect.band")?.remove();
    if (a == null || dragBox !== q(".chart.mom")) return;
    const step = (x1 - 2) / dragBox.len;
    el(ms, "rect", { class: "band", x: 2 + step * lo, width: step * (hi - lo + 1), y: TOP - 14, height: BASE - TOP + 14 });
  }
  // each draw replaces the last one's listeners: a redraw (stats hidden then shown) would stack another set
  root._drag?.abort(); const drag = { capture: true, signal: (root._drag = new AbortController()).signal };
  root.addEventListener("pointerdown", e => { dragBox = !e.button && e.target.closest(".chart:not([hidden])");
    if (dragBox?.at) { from = to = dragBox.at(e); moved = false; } }, drag);
  root.addEventListener("pointermove", e => { if (from == null || !e.buttons) return; const k = dragBox.at(e);
    if (k !== to) { to = k; moved = true; mark(from, to); } }, drag);
  addEventListener("pointerup", () => { if (from == null) return; const lo = Math.min(from, to), hi = Math.max(from, to); from = null;
    if (!moved) return; mark(null); const a = dragBox.toDay(lo), b = dragBox.toDay(hi, true); if (b > a) setSpan(a, b); }, drag);
  root.addEventListener("click", e => { if (moved && e.target.closest(".chart")) { e.stopPropagation(); moved = false; } }, drag);
  root.onclick = e => act(e.target);
  root.onkeydown = e => { if ((e.key === "Enter" || e.key === " ") && e.target.matches('[role="button"]')) { e.preventDefault(); act(e.target); } };
  showView();
  draw();
  paint();
  showView();
};

// ---------------- the All stats page ----------------
const hr = h => h === 12 ? "noon" : `${h % 12 || 12} ${h < 12 ? "am" : "pm"}`;

// an svg with a readout above it; hover, or arrow keys, picks the nearest point
function frame(root, h, label) {
  root.innerHTML = `<div class="tip" aria-live="polite"></div><svg viewBox="0 0 ${W} ${h}" tabindex="0" role="img" aria-label="${label}"></svg>`;
  boxes.add(root);
  return root.querySelector("svg");
}
function hover(root, svg, xs, text, start) {
  const tip = root.querySelector(".tip"), marks = svg.querySelectorAll("[data-i]");
  const cur = el(svg, "line", { y1: 0, y2: svg.viewBox.baseVal.height - 22, class: "cursor" });
  svg.prepend(cur);
  let sel;
  function show(i) {
    sel = Math.min(xs.length - 1, Math.max(0, i));
    marks.forEach(m => m.classList.toggle("on", +m.dataset.i === sel));
    cur.setAttribute("x1", xs[sel]); cur.setAttribute("x2", xs[sel]);
    tip.innerHTML = text(sel);
    place(tip, root, xs[sel] / W * svg.getBoundingClientRect().width);
  }
  svg.onpointermove = e => { const b = svg.getBoundingClientRect(), x = (e.clientX - b.left) / b.width * W;
    show(xs.reduce((best, v, i) => Math.abs(v - x) < Math.abs(xs[best] - x) ? i : best, 0)); };
  svg.onpointerleave = svg.onblur = () => show(start);
  root.reshow = () => show(sel);
  svg.onkeydown = e => { const k = { ArrowLeft: sel - 1, ArrowRight: sel + 1, Home: 0, End: xs.length - 1 }[e.key];
    if (k !== undefined) { e.preventDefault(); show(k); } };
  show(start);
}
function bars(root, values, label, xlab, text, start) {
  const svg = frame(root, 130, label), BASE = 108, TOP = 8, step = W / values.length, bw = step * .62;
  const top = nice(Math.max(...values)), xs = values.map((_, i) => step * (i + .5));
  el(svg, "line", { x1: 0, x2: W, y1: BASE, y2: BASE, class: "base" });
  values.forEach((v, i) => { const h = (BASE - TOP) * v / top;
    el(svg, "rect", { x: xs[i] - bw / 2, y: BASE - h, width: bw, height: h, class: "bar", "data-i": i }); });
  xlab.forEach(([i, t]) => el(svg, "text", { x: xs[i], y: BASE + 18, "text-anchor": i ? "middle" : "start" }).textContent = t);
  hover(root, svg, xs, text, start);
}

// data: {h: history, x: extras} for all decks, decks: per-deck rows, names: the deck picker's top-level decks
window.sumiStats = (root, data) => {
  root.innerHTML = `<header><h1>Stats</h1>
      <p class="sub">Read straight from your collection each time you open it. Reviews from your phone show up after you sync.</p>
      <div class="controls"><label><span class="sub">Deck </span><select><option value="-1">All decks</option>
        ${data.names.map((n, i) => `<option value="${i}">${esc(n)}</option>`).join("")}</select></label>${rangeNav()}</div></header>
    <section><h2>Totals</h2><dl></dl></section>
    <section><h2>Answered right, by month</h2><div class="chart" data-c="month"></div></section>
    <section><h2>When you study</h2><div class="chart" data-c="hours"></div><p class="note" data-n="hours"></p></section>
    <section><h2>Coming up</h2><div class="chart" data-c="due"></div><p class="note" data-n="due"></p></section>
    <section><h2>Your cards</h2><div class="mix"></div><div class="legend"></div></section>
    <section><h2>By deck</h2><table>
      <thead><tr><th>Deck</th><th>Reviews</th><th>Answered right</th><th>Due tomorrow</th><th>Time</th></tr></thead>
      <tbody></tbody></table></section>`;
  const q = s => root.querySelector(s);
  let range = store.get("range", 182), D, X, H;
  if (!RANGE[range]) range = 182;
  const load = d => { H = d.h; X = d.x; D = unpack(d.h); };

  function totals() {
    const days = D.days.slice(-range), r = sum(days, "r"), studied = days.filter(x => x.r).length;
    let longest = 0, run = 0; days.forEach(x => { run = x.r ? run + 1 : 0; longest = Math.max(longest, run); });
    const rows = [
      ["Cards reviewed", num(r)],
      ["Time spent", time(sum(days, "secs")).replace(/ (min|h)$/, " <span>$1</span>")],
      ["Days studied", `${studied} <span>of ${days.length}</span>`],
      ["Average on a study day", num(studied ? Math.round(r / studied) : 0)],
      ["Answered right", r ? `${pct(r - sum(days, "again"), r)}%` : "–"],
      ["Longest streak", `${longest} <span>${longest === 1 ? "day" : "days"}</span>`],
      ["Current streak", `${H.current} <span>${H.current === 1 ? "day" : "days"}</span>`],
    ];
    q("dl").innerHTML = rows.map(([k, v]) => `<div><dt>${k}</dt><dd>${v}</dd></div>`).join("");
  }

  function months() {
    const root = q('[data-c="month"]'), by = [];
    D.days.slice(-range).forEach(x => { const k = x.d.getFullYear() * 12 + x.d.getMonth();
      if (!by.length || by.at(-1).k !== k) by.push({ k, d: x.d, r: 0, again: 0 });
      by.at(-1).r += x.r; by.at(-1).again += x.again; });
    const got = by.filter(m => m.r);
    if (!got.length) { root.innerHTML = `<p class="note">No reviews in this range yet.</p>`; root.reshow = null; return; }
    const svg = frame(root, 150, "Share of reviews answered right each month. Use the arrow keys to read each month.");
    const TOP = 10, BASE = 128, x0 = 44, x1 = W - 16, lo = 70;
    const Y = v => BASE - (BASE - TOP) * (Math.max(v, lo) - lo) / (100 - lo);
    const xs = got.map((_, i) => got.length === 1 ? (x0 + x1) / 2 : x0 + (x1 - x0) * i / (got.length - 1));
    const right = got.map(m => 100 * (1 - m.again / m.r));
    [70, 85, 100].forEach(v => { el(svg, "line", { x1: x0 - 8, x2: x1 + 8, y1: Y(v), y2: Y(v), class: v === lo ? "base" : "grid" });
      el(svg, "text", { x: x0 - 16, y: Y(v) + 3, "text-anchor": "end" }).textContent = v + "%"; });
    el(svg, "path", { class: "line", d: xs.map((x, i) => `${i ? "L" : "M"}${x} ${Y(right[i])}`).join("") });
    xs.forEach((x, i) => { el(svg, "circle", { cx: x, cy: Y(right[i]), r: 3, class: "dot", "data-i": i });
      el(svg, "text", { x, y: BASE + 18, "text-anchor": "middle" }).textContent = mon(got[i].d); });
    hover(root, svg, xs, i => `<b>${got[i].d.toLocaleDateString("en-NZ", { month: "long", year: "numeric" })}</b>
      <span>${Math.round(right[i])}% right · ${plural(got[i].r, "review", "reviews")}</span>`, xs.length - 1);
  }

  function hours() {
    const h = X.hours, peak = h.indexOf(Math.max(...h)), all = h.reduce((a, b) => a + b, 0);
    bars(q('[data-c="hours"]'), h, "Share of reviews by hour of the day. Use the arrow keys to read each hour.",
      [[0, "12 am"], [6, "6 am"], [12, "noon"], [18, "6 pm"]],
      i => `<b>${hr(i)} to ${hr((i + 1) % 24)}</b><span>${pct(h[i], all)}% of your reviews</span>`, peak);
    q('[data-n="hours"]').innerHTML = all ? `Most of your reviews happen around <b>${hr(peak)}</b>` : "No reviews in the last year yet.";
  }

  function coming() {
    const due = D.due, label = k => `${due[k].d.getDate()} ${mon(due[k].d)}`;
    bars(q('[data-c="due"]'), due.map(x => x.r), "Cards due each day for the next 30 days. Use the arrow keys to read each day.",
      [[0, "Tomorrow"], [7, label(7)], [14, label(14)], [21, label(21)], [28, label(28)]], i => dayText(due[i]), 0);
    const next = n => num(due.slice(0, n).reduce((s, x) => s + x.r, 0));
    q('[data-n="due"]').innerHTML = `Tomorrow<b>${num(due[0].r)}</b> · Next 7 days<b>${next(7)}</b> · Next 30 days<b>${next(30)}</b>`;
  }

  function cards() {
    const all = X.cards.reduce((s, c) => s + c[1], 0), shade = [.8, .5, .3, .14];
    q(".mix").innerHTML = X.cards.map(([k, v], i) => `<span title="${k}" style="flex:${v};opacity:${shade[i]}"></span>`).join("");
    q(".legend").innerHTML = X.cards.map(([k, v], i) =>
      `<span><i style="opacity:${shade[i]}"></i><b>${num(v)}</b>${k.toLowerCase()} · ${pct(v, all)}%</span>`).join("");
  }

  function deckRows() {
    q("tbody").innerHTML = data.decks.map(([name, win, tomorrow]) => {
      const [r, again, secs] = win[range];
      return `<tr><td lang="${/[^\x00-\x7f]/.test(name) ? "ja" : "en"}">${esc(name)}</td><td>${num(r)}</td>
        <td>${r ? pct(r - again, r) + "%" : "–"}</td><td>${num(tomorrow)}</td><td>${time(secs)}</td></tr>`;
    }).join("") || `<tr><td colspan="5">No reviews in the last year yet.</td></tr>`;
  }

  const byRange = () => { root.querySelectorAll("[data-r]").forEach(b => b.setAttribute("aria-pressed", +b.dataset.r === range));
    totals(); months(); deckRows(); };
  const byDeck = () => { byRange(); hours(); coming(); cards(); };
  q("select").onchange = e => pycmd(`sumi:stats:${e.target.value}`, d => { if (d) { load(d); byDeck(); } });
  q(".range").onclick = e => { const b = e.target.closest("[data-r]"); if (b) { range = +b.dataset.r; store.set("range", range); byRange(); } };
  load(data);
  byDeck();
};

// ---------------- the stats view: swaps in over the deck list, same window ----------------
const html = document.documentElement;
const wait = ms => new Promise(r => setTimeout(r, motion ? ms : 0));
let opening = false;
function openStats() {
  if (opening || html.dataset.view === "stats") return;
  opening = true;
  pycmd("sumi:stats:full", async d => {
    if (!d) { opening = false; return; }
    html.dataset.leaving = ""; await wait(160);  // the deck list fades out first
    const page = Object.assign(document.createElement("main"), { className: "sumi-stats", id: "sumi-stats" });
    document.body.appendChild(page);
    sumiStats(page, d);
    page.insertAdjacentHTML("afterbegin", `<nav class="back"><button class="btn" data-back>${BACK}Back</button></nav>`);
    const back = page.querySelector("[data-back]");
    back.onclick = closeStats;
    html.dataset.view = "stats"; delete html.dataset.leaving;
    scrollTo(0, 0); page.classList.add("enter"); back.focus({ preventScroll: true });
    opening = false;
  });
}
async function closeStats() {
  const page = document.getElementById("sumi-stats");
  if (!page) return;
  html.dataset.leaving = ""; await wait(160);
  page.remove();
  boxes.forEach(b => b.isConnected || boxes.delete(b));
  delete html.dataset.view; delete html.dataset.leaving;
  window.sumiZoom && sumiZoom({ type: "resize" });  // a window resize while stats were open was skipped: measure the deck list again
  html.dataset.enter = ""; setTimeout(() => delete html.dataset.enter, 500);
  const b = document.querySelector("#sumi-ridge [data-stats]");
  if (b) b.focus({ preventScroll: true });
}
addEventListener("keydown", e => { if (e.key === "Escape" && html.dataset.view === "stats") closeStats(); });
// 等高線 Tōkōsen: contour lines of a hill seen from above, peak just off the bottom-right corner.
// Fills the empty right side of the deck page only (never the card screen). Each ring breathes once, then rests:
// an endless `d` morph relays out every frame and grew the renderer by ~1 GB an hour.
window.sumiContours = () => {
  const ring = (k, t) => {
    const pts = [];
    for (let j = 0; j < 49; j++) {
      const a = j / 48 * 2 * Math.PI, r = k * 40 * (1 + .12 * Math.sin(3 * a + k * .35 + t) + .06 * Math.sin(5 * a + 1 + k * .2 - t * .7));
      pts.push([Math.round(575 + r * Math.cos(a)), Math.round(860 + r * .9 * Math.sin(a))]);
    }
    return curve(pts) + "Z";
  };
  let paths = "";
  for (let k = 1; k <= 22; k++) {
    const [A, B, C] = [0, 1.1, 2].map(t => ring(k, t));
    paths += `<path d="${A}">${motion ? `<animate attributeName="d" dur="36s" calcMode="spline" keyTimes="0;.33;.66;1"
      keySplines=".45 0 .55 1;.45 0 .55 1;.45 0 .55 1" begin="-${(k * 1.3).toFixed(1)}s" values="${A};${B};${C};${A}"/>` : ""}</path>`;
  }
  const box = document.createElement("div");
  box.id = "sumi-contours";
  box.setAttribute("aria-hidden", "true");
  box.innerHTML = `<svg viewBox="0 0 600 900" preserveAspectRatio="xMaxYMax slice"><g>${paths}</g></svg>`;
  document.documentElement.appendChild(box);  // outside the zoomed body, so it measures the real window
};

// the deck page is drawn hidden (data-hold, set in its <head>) until its two late stats blocks are in, then fades up
// in one go instead of jumping. The head script lets go after 600ms regardless.
// ponytail: a slower collection still jumps after 600ms; remembering each block's height per deck would cover that
// deck list: more than 4 top-level decks fold down to the 3 with the most cards waiting (kept in Anki's order), so the
// list stays short and the stats stay on screen. The button names the rest and what's waiting in them. Open or folded
// is remembered. Subdecks ride with their parent: Anki indents them with &nbsp;, the top level has none
window.sumiFold = () => {
  const table = document.querySelector("center > table"); if (!table) return;
  const groups = [];
  table.querySelectorAll("tr.deck").forEach(r => {
    if (!/^ /.test(r.querySelector(".decktd")?.textContent || "")) groups.push({ rows: [], n: 0 });
    const g = groups[groups.length - 1]; if (!g) return;
    if (!g.rows.length) g.n = [...r.cells].slice(1, 4).reduce((a, c) => a + (parseInt(c.textContent) || 0), 0);
    g.rows.push(r);
  });
  if (groups.length <= 4) return;  // folding away one deck saves nothing: the button takes its row
  const keep = new Set([...groups].sort((a, b) => b.n - a.n).slice(0, 3)), hid = groups.filter(g => !keep.has(g));
  const due = hid.reduce((a, g) => a + g.n, 0), tr = document.createElement("tr"), btn = document.createElement("button");
  tr.className = "sumi-fold"; tr.innerHTML = `<td colspan="9"></td>`; btn.id = "sumi-fold"; tr.firstChild.appendChild(btn);
  (groups[groups.length - 1].rows.at(-1)).after(tr);
  const box = table.parentElement;
  const set = (open, glide) => {
    const h0 = box.offsetHeight;
    hid.forEach(g => g.rows.forEach(r => r.classList.toggle("sumi-hid", !open)));
    btn.textContent = open ? "Show fewer" : `Show ${plural(hid.length, "more deck", "more decks")}${due ? ` · ${due} cards to do` : ""}`;
    // the page glides to its new height instead of jumping (the rows themselves still switch at once)
    if (glide && !document.documentElement.hasAttribute("data-still")) {
      const h1 = box.offsetHeight; box.style.overflow = "hidden";
      box.animate([{ height: h0 + "px" }, { height: h1 + "px" }], { duration: 280, easing: "cubic-bezier(.22, 1, .36, 1)" }).onfinish = () => box.style.overflow = "";
    }
    btn.setAttribute("aria-expanded", open);
    try { localStorage.sumiFold = open ? "open" : ""; } catch (e) {}
  };
  let open = false; try { open = localStorage.sumiFold === "open"; } catch (e) {}
  set(open);
  btn.onclick = () => set(open = !open, true);
};

window.sumiHold = () => {
  const h = document.documentElement;
  const tick = () => {
    if (!("hold" in h.dataset)) return;
    const ah = document.getElementById("ah-stats");
    if (!document.getElementById("sts-slot") && (!ah || ah.childElementCount)) delete h.dataset.hold;
    else setTimeout(tick, 25);
  };
  setTimeout(tick, 0);
};

// opening a deck: the deck list fades out while Anki builds the deck page, so the two pages hand over softly
document.addEventListener("click", e => {
  if (e.target.closest && e.target.closest("a.deck")) document.documentElement.dataset.leaving = "";
}, true);

// the finished-deck page: the deck name crossed off, today's numbers, and the week ahead as a hill line with today
// as a gold sun on the horizon. Dates and words follow Anki's language (D.lang); English keeps its own wording
window.sumiCongrats = (D, tries = 0) => {
  const col = document.querySelector(".col");
  if (!D || document.getElementById("sumi-done")) return;
  if (!col) { if (tries < 100) setTimeout(() => window.sumiCongrats(D, tries + 1), 50); return; }  // Svelte draws the page after load
  let L = "en";
  try { L = Intl.getCanonicalLocales(D.lang)[0]; } catch (e) { }
  const T = {}, en = /^en/.test(L), n = v => v.toLocaleString(L), strip = s => new DOMParser().parseFromString(s, "text/html").body.textContent;
  for (const k in D.tr) T[k] = D.tr[k].replace(/[⁨⁩]/g, "").replace(/\s+/g, " ");  // Anki's words come with bidi marks and line breaks
  const day = k => { const d = new Date((D.t0 + 43200) * 1000); d.setDate(d.getDate() + k); return d; };
  const ORD = { one: "st", two: "nd", few: "rd", other: "th" };
  const label = k => {  // Today · Mon 30th · Tue 1st, or 30日(月), Di., 1., etc.
    if (!k) { const t = new Intl.RelativeTimeFormat(L, { numeric: "auto" }).format(0, "day"); return esc(t[0].toLocaleUpperCase(L) + t.slice(1)); }
    const d = day(k), dn = d.getDate();
    if (en) return `${new Intl.DateTimeFormat(L, { weekday: "short" }).format(d)} <em>${dn}${ORD[new Intl.PluralRules(L, { type: "ordinal" }).select(dn)]}</em>`;
    return new Intl.DateTimeFormat(L, { weekday: "short", day: "numeric" }).formatToParts(d)
      .map(x => x.type === "day" ? `<em>${x.value}${/^fr/.test(L) && dn === 1 ? "er" : ""}</em>` : esc(x.value)).join("");
  };
  const A = D.ahead, total = A.reduce((s, c) => s + c, 0), busiest = A.indexOf(Math.max(...A)) + 1;
  const mins = D.secs < 60 ? "under a minute" : plural(Math.round(D.secs / 60), "minute", "minutes");
  const lede = !en ? esc(T.lede) : D.n ? `Done for today. <b>${plural(D.n, "card", "cards")}</b> in ${mins}, ${D.pct}% right.` : "Nothing left for today.";
  const head = en ? ["The week ahead", `<b>${plural(total, "card", "cards")}</b>${total ? ` · busiest ${strip(label(busiest))}` : ""}`]
    : [esc(T.week), `<b>${esc(T.total)}</b>`];
  const max = Math.max(...A, 1), W = 760, H = 140, x = i => (i + .5) * W / 7, h = c => Math.round(c / max * 112);
  const hill = curve([[-60, H], [x(0), H], ...A.map((c, i) => [x(i + 1), H - h(c)]), [W + 60, H]]);
  const days = A.map((c, i) => `<div class="d" style="--i:${i + 1}">${c ? `<b>${n(c)}</b><i style="height:${h(c)}px"></i>` : ""}<span class="lab">${label(i + 1)}</span></div>`).join("");
  const box = document.createElement("div");
  box.id = "sumi-done";
  box.innerHTML = `<h1 class="name" style="--fs:${Math.round(Math.min(96, Math.max(40, W / (.56 * D.name.length))))}px">${esc(D.name)}</h1>
    <p class="lede">${lede}</p>
    <div class="acts">${D.kanji ? `<button type="button" data-kanji>${D.kanji}</button>` : ""}<button type="button" data-cmd="customStudy">${en ? "Custom study" : esc(T.custom)}</button><button type="button" data-cmd="decks">${en ? "Back to decks" : esc(T.decks)}</button></div>
    <section class="week"><div class="hd"><span>${head[0]}</span><span>${head[1]}</span></div>
      <div class="plot"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" aria-hidden="true">
        <defs><linearGradient id="sumi-hill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="currentColor" stop-opacity=".11"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient>
        <clipPath id="sumi-hz"><rect x="-100" y="-200" width="${W + 200}" height="${H + 200}"/></clipPath></defs>
        <g clip-path="url(#sumi-hz)"><path d="${hill}Z" fill="url(#sumi-hill)"/><path d="${hill}" fill="none" stroke="currentColor" stroke-opacity=".38" stroke-width="1.25" vector-effect="non-scaling-stroke"/></g></svg>
        <div class="sun"></div><div class="d today" style="--i:0">${D.n ? `<b>${n(D.n)}</b>` : ""}<span class="lab">${label(0)}</span></div>${days}<div class="line"></div></div></section>`;
  box.addEventListener("click", e => {
    if (e.target.closest("[data-kanji]")) return window.bentoKanji && window.bentoKanji();
    const b = e.target.closest("[data-cmd]"); if (b) bridgeCommand(b.dataset.cmd);
  });
  col.appendChild(box);
};
})();
