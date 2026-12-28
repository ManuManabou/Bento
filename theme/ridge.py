"""Numbers for the deck list chart and the All stats page. Reads the review log and cards only, changes nothing.
No Anki imports, so tests can pass a fake db."""
import datetime
import glob
import json
import os
import re
import time

DAYS, AHEAD = 365, 30  # the chart gets at least DAYS, more when history goes back further (All time)
WINDOWS = (90, 182, 365)  # the range buttons: 3 months, 6 months, 1 year


def goal_of(v):
    """The daily goal in reviews: a whole number 1 to 999, anything else (missing, 0, text, a bool) means no goal."""
    return v if type(v) is int and 1 <= v <= 999 else 0


SECTION_KEYS = ("chart", "row")  # ridge.js SECTIONS
CELL_KEYS = ("day", "range", "mom", "streak", "ahead", "right", "time", "newc")  # ridge.js CELLS: the numbers under the chart, each shown or hidden in Settings


def prefs(old, new):
    """The deck page's own picks (ridge.js store), checked: range in days, view, the stats block, sections, the numbers (cells), the fold, the chart folded to one line.
    Anything else is dropped, so a page script can't write junk into the config."""
    out = {k: v for k, v in (old if isinstance(old, dict) else {}).items() if k in ("range", "view", "stats", "sections", "cells", "fold", "chartfold")}
    for k, v in (new if isinstance(new, dict) else {}).items():
        if k == "range" and type(v) is int and 1 <= v <= 9999:
            out[k] = v
        elif k == "view" and v in ("heat", "mom"):
            out[k] = v
        elif k in ("stats", "fold", "chartfold") and type(v) is bool:
            out[k] = v
        elif k == "sections" and isinstance(v, dict):
            out[k] = {s: b for s, b in v.items() if s in SECTION_KEYS and type(b) is bool}
        elif k == "cells" and isinstance(v, dict):
            out[k] = {s: b for s, b in v.items() if s in CELL_KEYS and type(b) is bool}
    return out


def config():
    """Bento's add-on config (the same dict as motion). Empty when Anki isn't there, as in the tests."""
    try:
        from aqt import mw
        return mw.addonManager.getConfig(mw.addonManager.addonFromModule(__name__)) or {}
    except Exception:
        return {}


_CJK = re.compile("[぀-ヿ㐀-鿿]")  # kana and the Han characters Japanese and Chinese share


def cjk_deck(db, dids, sample=60):
    """True when these decks hold Japanese or Chinese: a fifth or more of a sample of their notes has kana or Han characters."""
    rows = db.all(f"select flds from notes where id in (select nid from cards where 1=1{_in(dids, 'card')}) limit {int(sample)}")
    return bool(rows) and sum(bool(_CJK.search(r[0])) for r in rows) * 5 >= len(rows)


def _in(dids, col="cid"):
    """SQL that limits a query to some decks (filtered decks count under the card's home deck). None = all."""
    if dids is None:
        return ""
    ids = ",".join(str(int(d)) for d in dids) or "-1"  # not 0: odid is 0 for every card outside a filtered deck
    deck = f"(did in ({ids}) or odid in ({ids}))"
    return f" and {deck}" if col == "card" else f" and {col} in (select id from cards where {deck})"


def _ago(cutoff):
    """SQL for how many days before today a review was, by local date, so a 23 or 25 hour daylight-saving day
    doesn't shift older reviews by a square. A day starts at the rollover hour, which is cutoff's local time."""
    t = time.localtime(cutoff)
    shift = f"-{t.tm_hour * 3600 + t.tm_min * 60 + t.tm_sec} seconds"
    return ("cast(julianday(date(?, 'unixepoch', 'localtime', ?)) - "
            "julianday(date(id / 1000, 'unixepoch', 'localtime', ?)) as int)"), (cutoff - 1, shift, shift)


_old = {}  # study days older than DAYS, by (db, decks, cutoff, newest old review). Only the streaks need them


def _old_days(db, cutoff, dids, start):
    # ponytail: an import that adds old reviews below the newest old one shows up tomorrow (new cutoff), not today
    key = (id(db), None if dids is None else tuple(dids), cutoff, db.all("select max(id) from revlog where id < ?", start)[0][0])
    if key not in _old:
        if len(_old) > 500 or any(k[2] != cutoff for k in _old):
            _old.clear()
        ago, args = _ago(cutoff)
        _old[key] = {r[0] for r in db.all(f"select distinct {ago} from revlog where ease > 0 and id < ?" + _in(dids),
                                          *args, start)}
    return _old[key]


_past = {}  # the chart's days before today, by the same kind of key as _old. Opening a deck re-sums only today


def _days(db, cutoff, dids, lo, hi):
    """Reviews per day (0 = today) with ids in [lo, hi); ease 0 rows are manual reschedules, not reviews.
    A new card counts on the day of its first review only, not again on a later learning step (1m 10m 1d).
    +cid: keeps SQLite on the id range; the cid index is slower for a big deck."""
    ago, args = _ago(cutoff)
    first = "not exists (select 1 from revlog o where o.cid = revlog.cid and o.id < revlog.id and o.ease > 0)"
    rows = db.all(f"select {ago} as ago, count(), "
                  f"count(distinct case when type = 0 and {first} then cid end), sum(time) / 1000, sum(ease = 1) "
                  "from revlog where ease > 0 and id >= ? and id < ?" + _in(dids, "+cid") + " group by ago",
                  *args, lo, hi)
    return {r[0]: list(r[1:]) for r in rows}


def _past_days(db, cutoff, dids, start, today):
    # ponytail: a card moved to another deck shows in the per-deck chart from tomorrow (new cutoff), not at once
    # the newest review before today. Older ones arrive by sync (the phone's): forget() clears this then, since a
    # count() here took ~36 ms on a big revlog on every chart draw. ponytail: an import of old reviews shows tomorrow
    key = (id(db), None if dids is None else tuple(dids), cutoff, db.all("select max(id) from revlog where id < ?", today)[0][0])
    if key not in _past:
        if len(_past) > 500 or any(k[2] != cutoff for k in _past):
            _past.clear()
        _past[key] = _days(db, cutoff, dids, start, today)
    return _past[key]


def forget():
    """After a sync or an import: past days may have gained reviews older than the newest one."""
    _past.clear()


USER_FILES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "user_files")
OWNER = "history_profile.txt"  # the profile the history files belong to; edit it to give them to another profile
_ext = {}  # the history files as last read, by their names and change times


def _secs(s):
    """'40d12h44m' (any of d, h, m, s) -> seconds. A plain number is seconds already."""
    if isinstance(s, (int, float)):
        return int(s)
    return sum(int(n) * {"d": 86400, "h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)\s*([dhms])", str(s)))


def _day(k):
    """True for a real date as YYYY-MM-DD."""
    try:
        return bool(re.fullmatch(r"\d{4}-\d\d-\d\d", k)) and datetime.date.fromisoformat(k).year >= 2000  # 1970: a zero time, not a day
    except (TypeError, ValueError):
        return False


HIST = "bentoHistory"  # the files' sum, {"heatmap", "secs"}, kept in the collection so the laptop gets it by sync


def _col():
    try:
        from aqt import mw
        return mw.col
    except Exception:
        return None


def _profile():
    try:
        from aqt import mw
        return mw.pm.name
    except Exception:
        return None


def _mine():
    """True when the history files belong to the open profile. user_files is shared by every profile on this
    computer, so the first profile to read the files takes them, and another one (a test profile) never shows them
    or saves them into its collection."""
    name = _profile()
    if not isinstance(name, str) or not name:
        return True  # no Anki (the tests)
    p = os.path.join(USER_FILES, OWNER)
    try:
        with open(p, encoding="utf-8-sig") as f:
            return f.read().strip() == name
    except FileNotFoundError:
        try:
            with open(p, "w", encoding="utf-8") as f:
                f.write(name)
        except OSError:
            pass
        return True
    except OSError:
        return True


def external():
    """Imported study history: user_files/history_*.json, one file per source. Each is
    {"heatmap": {"2024-01-31": reviews, ...}, "stats": {"timeSpent": "40d12h44m"}}; stats is optional. It counts as
    plain reviews on Bento's pages only, never as reviews in the collection. Returns ({date: reviews}, secs).
    Add-on files don't sync, so their sum is also saved in the collection's config, and a computer without the
    files (the laptop) reads it from there. ponytail: two computers with different files take turns overwriting it."""
    col = _col()
    try:
        paths = sorted(glob.glob(os.path.join(USER_FILES, "history_*.json")))
        key = tuple((p, os.path.getmtime(p)) for p in paths)
    except OSError:
        paths = []
    if not paths or not _mine():  # another profile's files: this one has only its own saved copy, if any
        try:
            h = col.get_config(HIST, None) if col else None
            days = {k: n for k, n in h["heatmap"].items() if _day(k) and type(n) is int and n > 0}
            return days, _secs(h.get("secs", 0))
        except Exception:
            return {}, 0
    if key not in _ext:
        days, secs = {}, 0
        for p in paths:
            try:
                with open(p, encoding="utf-8-sig") as f:  # -sig: Notepad and PowerShell save with a BOM
                    d = json.load(f)
                for k, n in d.get("heatmap", {}).items():
                    if _day(k) and type(n) is int and n > 0:
                        days[k] = days.get(k, 0) + n
                secs += _secs(d.get("stats", {}).get("timeSpent", 0))
            except Exception:
                continue  # a broken file is skipped, not the deck page
        _ext.clear()
        _ext[key] = days, secs
        try:  # once per change of the files: a write only when the saved copy differs, so a sync carries it
            if col and col.get_config(HIST, None) != {"heatmap": days, "secs": secs}:
                col.set_config(HIST, {"heatmap": days, "secs": secs})
        except Exception:
            pass  # no collection to save in: the files still count here
    return _ext[key]


def capped(tree):
    """Cards waiting now as the deck list counts them: each top-level deck's reviews and learning, its limits applied."""
    return sum(c.review_count + c.learn_count for c in tree.children)


def history(db, cutoff, today, dids=None, ext=False):
    """cutoff: when today ends (epoch secs). today: the scheduler's day number. dids: decks to count, None = all.
    ext: count the imported history on these decks too (the deck it was studied for)."""
    start = (cutoff - DAYS * 86400) * 1000
    day0 = (cutoff - 86400) * 1000  # when today started
    old = _old_days(db, cutoff, dids, start)
    end = time.strftime("%Y-%m-%d", time.localtime(cutoff - 86400))
    # imported reviews count in the all-decks numbers only (they belong to no deck). A day with both adds the two:
    # they were separate reviews. Such a day gets a 5th number, how many of its reviews were imported
    ext_days, ext_secs = external() if dids is None or ext else ({}, 0)
    t = time.localtime(cutoff)  # today's date as _ago counts it, so a 23 hour day can't shift the imported days
    e0 = (datetime.datetime.fromtimestamp(cutoff - 1) - datetime.timedelta(hours=t.tm_hour, minutes=t.tm_min, seconds=t.tm_sec)).date()
    ext = {(e0 - datetime.date.fromisoformat(k)).days: n for k, n in ext_days.items()}
    ext = {a: n for a, n in ext.items() if a >= 0}  # nothing after today
    span = max(DAYS, max(old, default=-1) + 1, max(ext, default=-1) + 1)  # back to the first study day, for All time
    # a day extra at the far end: an hour lost or gained to daylight saving can't drop the oldest square
    by = {**_past_days(db, cutoff, dids, (cutoff - (span + 1) * 86400) * 1000, day0), **_days(db, cutoff, dids, day0, cutoff * 1000)}
    for a, n in ext.items():
        r = by.get(a, [0, 0, 0, 0])
        by[a] = [r[0] + n, *r[1:], n]  # a new list: the cached past days stay Anki's own
    days = [by.get(a, [0, 0, 0, 0]) for a in range(span - 1, -1, -1)]

    studied = set(by) | old
    longest = run = 0
    prev = None
    for a in sorted(studied, reverse=True):  # oldest first, all of history
        run = run + 1 if prev == a + 1 else 1
        longest, prev = max(longest, run), a
    current, a = 0, (0 if 0 in studied else 1)  # a day with no reviews yet doesn't break the streak
    while a in studied:
        current, a = current + 1, a + 1

    deck = _in(dids, "card")
    due = dict(db.all("select due - ?, count() from cards where queue in (2, 3) and due between ? and ?" + deck +
                      " group by due", today, today + 1, today + AHEAD))
    # waiting now: reviews due today or overdue, plus learning cards due before today ends (their due is epoch secs)
    waiting = db.all("select count() from cards where ((queue in (2, 3) and due <= ?) or (queue = 1 and due < ?))" + deck,
                     today, cutoff)[0][0]
    return {
        "end": end,
        "days": days,
        "due": [due.get(k, 0) for k in range(1, AHEAD + 1)],
        "due_today": waiting,
        "longest": longest,
        "current": current,
        "goal": goal_of(config().get("goal")) if dids is None else 0,  # the deck list only: a deck page has no goal
        # all study time in seconds, all decks only: every review's time plus the imported history's
        "time": None if dids is not None else sum(v[2] for v in by.values()) + ext_secs,  # by reaches the first review
    }


def extras(db, cutoff, dids=None):
    """The All stats page's extra parts: reviews by hour over the last year, and the card mix."""
    hours = dict(db.all("select cast(strftime('%H', id / 1000, 'unixepoch', 'localtime') as int), count() "
                        "from revlog where ease > 0 and id >= ? * 1000 and id < ? * 1000" + _in(dids) + " group by 1",
                        cutoff - DAYS * 86400, cutoff))
    mix = db.all("select sum(type = 2 and ivl >= 21), sum(type = 2 and ivl < 21), sum(type in (1, 3)), sum(type = 0) "
                 "from cards where 1" + _in(dids, "card"))[0]
    return {"hours": [hours.get(h, 0) for h in range(24)],
            "cards": [[k, v or 0] for k, v in zip(("Mature", "Young", "Learning", "New"), mix)]}


def decks(db, cutoff, today, groups):
    """One row per top-level deck: {window: [reviews, again, secs]} for each range, and cards due tomorrow.
    groups: [(name, [deck ids])]. Decks with nothing in the last year and nothing due are left out.
    One pass over the year's reviews, split by home deck (a card in a filtered deck counts under its home deck)."""
    home = "coalesce(nullif(c.odid, 0), c.did)"
    w = [(cutoff - n * 86400) * 1000 for n in WINDOWS]  # newest first: 90, 182, 365 days back
    rev = {}
    for did, k, r, again, ms in db.all(
            f"select {home}, case when r.id >= ? then 0 when r.id >= ? then 1 else 2 end as k, count(), sum(r.ease = 1), "
            "sum(r.time) from revlog r join cards c on c.id = r.cid where r.ease > 0 and r.id >= ? and r.id < ? * 1000 "
            "group by 1, 2", w[0], w[1], w[2], cutoff):
        rev[did, k] = (r, again, ms)
    due = dict(db.all(f"select {home}, count() from cards c where queue in (2, 3) and due = ? group by 1", today + 1))
    out = []
    for name, dids in groups:
        win, tot = {}, [0, 0, 0]
        for k, n in enumerate(WINDOWS):  # each range includes the shorter ones
            for d in dids:
                tot = [a + b for a, b in zip(tot, rev.get((d, k), (0, 0, 0)))]
            win[n] = [tot[0], tot[1], tot[2] // 1000]
        tomorrow = sum(due.get(d, 0) for d in dids)
        if win[365][0] or tomorrow:
            out.append([name, win, tomorrow])
    return out
