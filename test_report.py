import sqlite3
import unittest
from report import ROOT, MODELS, WINDOWS, build, database, report, seed


class Attribution(unittest.TestCase):
    def setUp(self):
        self.db = database()
        self.addCleanup(self.db.close)
        seed(self.db)

    def test_each_win_reconciles(self):
        for model in MODELS:
            for days in WINDOWS:
                result = report(self.db, model, days)
                self.assertEqual(result["wins"], 13)
                self.assertEqual(result["spend"], 1990000)
                for deal, cents in self.db.execute("SELECT deal,cents FROM opportunities WHERE outcome='won'"):
                    self.assertEqual(sum(p["credit"] for p in result["paths"] if p["deal"] == deal), cents)

    def path(self, deal, model="Linear", days=30):
        return [p for p in report(self.db, model, days)["paths"] if p["deal"] == deal]

    def test_integer_remainder(self):
        self.assertEqual([r["credit"] for r in self.path("D02")], [207334,207334,207333])

    def test_ties_use_event_id(self):
        for model, expected in [("First","Organic"),("Last","Paid search")]:
            self.assertEqual([p["campaign"] for p in self.path("D12",model) if p["credit"]], [expected])

    def test_lookback_and_post_close(self):
        self.assertEqual(len(self.path("D06")), 3)
        self.assertEqual(len(self.path("D04")), 1)
        self.assertEqual(self.path("D10",days=7)[0]["campaign"], "Untracked")
        self.assertEqual(len(self.path("D10",days=60)), 2)
        self.assertFalse(self.path("D14"))

    def test_cost_only_and_zero_spend(self):
        rows = {r["channel"]:r for r in report(self.db,"First",30)["rows"]}
        self.assertEqual(rows["Display"]["roas"], 0)
        self.assertIsNone(rows["Organic"]["roas"])
        self.assertEqual(rows["Untracked"]["revenue"], 96000)

    def test_duplicate_event_is_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO touches SELECT * FROM touches LIMIT 1")

    def test_snapshot_is_current(self):
        self.assertEqual(build(), (ROOT / "results.js").read_text(encoding="utf8"))

    def test_unsupported_input(self):
        with self.assertRaises(ValueError):
            report(self.db, "Random", 90)
