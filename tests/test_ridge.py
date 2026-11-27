"""The ink ridge's numbers against a tiny in-memory revlog."""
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
        self.c.execute("create table cards (due, queue)")
        self.c.executemany("insert into revlog values (?,?,?,?,?)", revs)
        self.c.executemany("insert into cards values (?,?)", due)

    def all(self, sql, *args):
        return self.c.execute(sql, args).fetchall()


def rev(ago, n, cid=1, ease=3, type=1, ms=30_000):
    """A review `ago` days back; n keeps ids apart."""
    return (CUT * 1000 - ago * DAY - 1000 - n, cid, ease, type, ms)


class History(unittest.TestCase):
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
        self.assertEqual(h["avg"], 2)  # 5 reviews over 3 study days
        self.assertEqual(h["pct"], 75)  # 3 of the 4 days since the first

    def test_streak_survives_an_unstudied_today(self):
        h = ridge.history(DB([rev(1, 1), rev(2, 1), rev(5, 1)]), CUT, 500)
        self.assertEqual((h["current"], h["longest"]), (2, 2))

    def test_due_forecast(self):
        due = [(501, 2), (501, 2), (503, 3), (500, 2), (515, 2), (502, 1)]  # today, too late, learning-queue 1 left out
        h = ridge.history(DB([]), CUT, 500)
        self.assertEqual(h["due"], [0] * ridge.AHEAD)
        h = ridge.history(DB([], due), CUT, 500)
        self.assertEqual(h["due"][:3], [2, 0, 1])
        self.assertEqual(sum(h["due"]), 3)
        self.assertEqual((h["avg"], h["pct"], h["current"]), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
