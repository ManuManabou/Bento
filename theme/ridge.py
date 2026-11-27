"""Numbers for the ink ridge on the deck list. Reads the review log and due dates only, changes nothing.
No Anki imports, so tests can pass a fake db."""
import time

DAYS, AHEAD = 182, 14


def history(db, cutoff, today):
    """cutoff: when today ends (epoch secs). today: the scheduler's day number."""
    # days ago (0 = today) for every review; ease 0 rows are manual reschedules, not reviews
    rows = db.all("select (? * 1000 - id - 1) / 86400000 as ago, count(), "
                  "count(distinct case when type = 0 then cid end), sum(time) / 1000, sum(ease = 1) "
                  "from revlog where ease > 0 and id < ? * 1000 group by ago", cutoff, cutoff)
    by = {r[0]: list(r[1:]) for r in rows}
    days = [by.get(a, [0, 0, 0, 0]) for a in range(DAYS - 1, -1, -1)]

    longest = run = 0
    prev = None
    for a in sorted(by, reverse=True):  # oldest first
        run = run + 1 if prev == a + 1 else 1
        longest, prev = max(longest, run), a
    current, a = 0, (0 if 0 in by else 1)  # a day with no reviews yet doesn't break the streak
    while a in by:
        current, a = current + 1, a + 1

    seen = [a for a in by if a < DAYS]
    total = sum(by[a][0] for a in seen)
    due = dict(db.all("select due - ?, count() from cards where queue in (2, 3) and due between ? and ? group by due",
                      today, today + 1, today + AHEAD))
    return {
        "end": time.strftime("%Y-%m-%d", time.localtime(cutoff - 86400)),
        "days": days,
        "due": [due.get(k, 0) for k in range(1, AHEAD + 1)],
        "avg": round(total / len(seen)) if seen else 0,
        "pct": round(100 * len(seen) / (max(seen) + 1)) if seen else 0,  # of the days since the first one shown
        "longest": longest,
        "current": current,
    }
