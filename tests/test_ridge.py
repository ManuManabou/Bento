"""The deck list chart and All stats numbers against a tiny in-memory collection."""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "bundle", "theme"))
import ridge  # noqa: E402

CUT, DAY = 1_800_000_000, 86_400_000  # cutoff (end of today, secs) and a day in ms


class DB:
    def __init__(self, revs, due=()):
        self.c = sqlite3.connect(":memory:")
        self.c.execute("create table revlog (id, cid, ease, type, time)")
        self.c.execute("create table cards (id integer primary key, did default 1, odid default 0, due, queue, "
                       "type default 2, ivl default 1)")
        self.c.executemany("insert into revlog values (?,?,?,?,?)", revs)
        self.c.executemany("insert into cards (due, queue) values (?,?)", due)

    def all(self, sql, *args):
        return self.c.execute(sql, args).fetchall()


def rev(ago, n, cid=1, ease=3, type=1, ms=30_000):
    """A review `ago` days back; n keeps ids apart."""
    return (CUT * 1000 - ago * DAY - 1000 - n, cid, ease, type, ms)


class History(unittest.TestCase):
    def setUp(self):
        ridge._past.clear(), ridge._old.clear()  # a new test DB can get an old one's id()

    def test_cached_past_days_and_a_new_review(self):
        db = DB([rev(0, 1), rev(2, 1), rev(2, 2)])
        first = ridge.history(db, CUT, 500)
        db.c.execute("insert into revlog values (?,?,?,?,?)", rev(0, 5, ease=1))  # a review just now
        again = ridge.history(db, CUT, 500)
        self.assertEqual(again["days"][-1], [2, 0, 60, 1])
        self.assertEqual(again["days"][-3], first["days"][-3])
        self.assertEqual(len(ridge._past), 1)  # the past days came from the cache
        ridge._past.clear()
        self.assertEqual(ridge.history(db, CUT, 500), again)  # and match a fresh count

    def test_days_bucket_and_count(self):
        db = DB([rev(0, 1, cid=7, type=0), rev(0, 2, cid=7, type=0, ease=1), rev(0, 3, ease=1),
                 rev(0, 4, ease=0),  # manual reschedule: not a review
                 rev(1, 1), rev(3, 1),
                 (CUT * 1000 + 5, 1, 3, 1, 1000)])  # after the cutoff: tomorrow, ignored
        h = ridge.history(db, CUT, 500)
        self.assertEqual(len(h["days"]), ridge.DAYS)
        self.assertEqual(h["days"][-1], [3, 1, 90, 2])  # reviews, new cards, secs, again
        self.assertEqual(h["days"][-2], [1, 0, 30, 0])
        self.assertEqual(h["days"][-3], [0, 0, 0, 0])
        self.assertEqual((h["longest"], h["current"]), (2, 2))

    def test_streak_survives_an_unstudied_today(self):
        h = ridge.history(DB([rev(1, 1), rev(2, 1), rev(5, 1)]), CUT, 500)
        self.assertEqual((h["current"], h["longest"]), (2, 2))

    def test_streak_older_than_the_chart(self):
        h = ridge.history(DB([rev(a, 1) for a in range(1, 400)]), CUT, 500)  # 399 days, today not done yet
        self.assertEqual((h["current"], h["longest"]), (399, 399))

    def test_all_time_reaches_the_first_review(self):
        h = ridge.history(DB([rev(500, 1), rev(1, 1)]), CUT, 500)
        self.assertEqual(len(h["days"]), 501)
        self.assertEqual(h["days"][0], [1, 0, 30, 0])

    def test_due_forecast(self):
        due = [(501, 2), (501, 2), (503, 3), (500, 2), (498, 2), (531, 2),  # today, overdue, too late
               (CUT - 60, 1), (CUT + 60, 1)]  # learning: due before today ends counts as waiting, after doesn't
        h = ridge.history(DB([]), CUT, 500)
        self.assertEqual(h["due"], [0] * ridge.AHEAD)
        self.assertEqual(h["due_today"], 0)
        h = ridge.history(DB([], due), CUT, 500)
        self.assertEqual(h["due"][:3], [2, 0, 1])
        self.assertEqual(sum(h["due"]), 3)
        self.assertEqual(h["due_today"], 3)
        self.assertEqual(h["current"], 0)


class Decks(unittest.TestCase):
    def setUp(self):
        ridge._past.clear(), ridge._old.clear()
        self.db = DB([rev(0, 1, cid=1), rev(0, 2, cid=2, ease=1), rev(100, 1, cid=2), rev(400, 1, cid=1)],
                     [(501, 2), (501, 2), (700, 2)])
        self.db.c.execute("update cards set did = 2 where id = 2")
        self.db.c.execute("update cards set did = 9, odid = 2 where id = 3")  # in a filtered deck, home deck 2
        self.db.c.execute("update cards set type = 0 where id = 3")

    def test_history_for_some_decks(self):
        h = ridge.history(self.db, CUT, 500, [2])
        self.assertEqual(h["days"][-1], [1, 0, 30, 1])
        self.assertEqual(h["due"][0], 1)
        self.assertEqual(ridge.history(self.db, CUT, 500, [])["days"][-1], [0, 0, 0, 0])

    def test_deck_rows_by_range(self):
        rows = ridge.decks(self.db, CUT, 500, [("A", [1]), ("B", [2]), ("Empty", [5])])
        self.assertEqual([r[0] for r in rows], ["A", "B"])  # nothing in a year and nothing due: left out
        a, b = rows[0][1], rows[1][1]
        self.assertEqual((a[90], a[365]), ([1, 0, 30], [1, 0, 30]))  # the 400-day-old review is past every range
        self.assertEqual((b[90], b[182]), ([1, 1, 30], [2, 1, 60]))
        self.assertEqual((rows[0][2], rows[1][2]), (1, 1))

    def test_extras(self):
        x = ridge.extras(self.db, CUT)
        self.assertEqual(sum(x["hours"]), 3)
        self.assertEqual(len(x["hours"]), 24)
        self.assertEqual(dict(x["cards"]), {"Mature": 0, "Young": 2, "Learning": 0, "New": 1})
        self.assertEqual(dict(ridge.extras(self.db, CUT, [1])["cards"])["Young"], 1)

if __name__ == "__main__":
    unittest.main()
