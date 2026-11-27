"""Numbers for the deck list chart and the All stats page. Reads the review log and cards only, changes nothing.
No Anki imports, so tests can pass a fake db."""
import time

DAYS, AHEAD = 365, 30
WINDOWS = (90, 182, 365)  # the range buttons: 3 months, 6 months, 1 year


def _in(dids, col="cid"):
    """SQL that limits a query to some decks (filtered decks count under the card's home deck). None = all."""
    if dids is None:
        return ""
    ids = ",".join(str(int(d)) for d in dids) or "-1"  # not 0: odid is 0 for every card outside a filtered deck
    deck = f"(did in ({ids}) or odid in ({ids}))"
    return f" and cid in (select id from cards where {deck})" if col == "cid" else f" and {deck}"


def history(db, cutoff, today, dids=None):
    """cutoff: when today ends (epoch secs). today: the scheduler's day number. dids: decks to count, None = all."""
    # days ago (0 = today) for every review; ease 0 rows are manual reschedules, not reviews
    rows = db.all("select (? * 1000 - id - 1) / 86400000 as ago, count(), "
                  "count(distinct case when type = 0 then cid end), sum(time) / 1000, sum(ease = 1) "
                  "from revlog where ease > 0 and id < ? * 1000" + _in(dids) + " group by ago", cutoff, cutoff)
    by = {r[0]: list(r[1:]) for r in rows}
    days = [by.get(a, [0, 0, 0, 0]) for a in range(DAYS - 1, -1, -1)]

    longest = run = 0
    prev = None
    for a in sorted(by, reverse=True):  # oldest first, all of history
        run = run + 1 if prev == a + 1 else 1
        longest, prev = max(longest, run), a
    current, a = 0, (0 if 0 in by else 1)  # a day with no reviews yet doesn't break the streak
    while a in by:
        current, a = current + 1, a + 1

    seen = [a for a in by if a < DAYS]
    total = sum(by[a][0] for a in seen)
    deck = _in(dids, "card")
    due = dict(db.all("select due - ?, count() from cards where queue in (2, 3) and due between ? and ?" + deck +
                      " group by due", today, today + 1, today + AHEAD))
    # waiting now: reviews due today or overdue, plus learning cards due before today ends (their due is epoch secs)
    waiting = db.all("select count() from cards where ((queue in (2, 3) and due <= ?) or (queue = 1 and due < ?))" + deck,
                     today, cutoff)[0][0]
    return {
        "end": time.strftime("%Y-%m-%d", time.localtime(cutoff - 86400)),
        "days": days,
        "due": [due.get(k, 0) for k in range(1, AHEAD + 1)],
        "due_today": waiting,
        "avg": round(total / len(seen)) if seen else 0,
        "pct": round(100 * len(seen) / (max(seen) + 1)) if seen else 0,  # of the days since the first one shown
        "longest": longest,
        "current": current,
        "total": [sum(v[0] for v in by.values()), sum(v[2] for v in by.values())],  # all time: reviews, secs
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
    groups: [(name, [deck ids])]. Decks with nothing in the last year and nothing due are left out."""
    out = []
    for name, dids in groups:
        win = {}
        for w in WINDOWS:
            r, again, secs = db.all("select count(), sum(ease = 1), sum(time) / 1000 from revlog "
                                    "where ease > 0 and id >= ? * 1000 and id < ? * 1000" + _in(dids),
                                    cutoff - w * 86400, cutoff)[0]
            win[w] = [r, again or 0, secs or 0]
        tomorrow = db.all("select count() from cards where queue in (2, 3) and due = ?" + _in(dids, "card"), today + 1)[0][0]
        if win[365][0] or tomorrow:
            out.append([name, win, tomorrow])
    return out
