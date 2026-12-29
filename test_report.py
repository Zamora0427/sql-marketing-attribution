import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from report import (ROOT, MODELS, WINDOWS, QualityError, bad_batch, build,
                    compile_report, database, refresh, report, seed, simulate)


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

    def test_cohort(self):
        total, *rows = compile_report(self.db)["cohort"]
        self.assertEqual([total[k] for k in ("leads", "qualified", "deals", "wins")],
                         [96, 48, 26, 13])
        self.assertEqual((total["conversion"], total["cac"]), (13.5, 153077))
        self.assertEqual(total["revenue"], 6555501)
        for key in ("leads", "qualified", "deals", "wins", "spend", "revenue"):
            self.assertEqual(total[key], sum(r[key] or 0 for r in rows))
        for row in rows:
            self.assertTrue(row["leads"] >= row["qualified"] >= row["deals"] >= row["wins"])

    def test_campaign_cost_and_origin(self):
        self.db.execute("INSERT INTO campaigns VALUES ('No leads', 100)")
        rows = {r["channel"]: r for r in compile_report(self.db)["cohort"]}
        self.assertIsNone(rows["No leads"]["conversion"])
        self.assertIsNone(rows["Display"]["cac"])
        self.assertIsNone(rows["Untracked"]["cac"])
        self.assertEqual(rows["Organic"]["cac"], 0)
        self.assertEqual(rows["Paid search"]["cac"], 211250)
        self.assertEqual(rows["Field events"]["revenue"], 2172001)

    def test_multiple_closes_blocked(self):
        self.db.execute("INSERT INTO opportunities SELECT 'D99',person,closed,outcome,cents "
                        "FROM opportunities WHERE deal='D02'")
        with self.assertRaisesRegex(QualityError, "One deal"):
            compile_report(self.db)

    def test_incomplete_batch(self):
        self.db.execute("DELETE FROM touches")
        with self.assertRaisesRegex(QualityError, "Source batches"):
            compile_report(self.db)

    def test_invalid_timestamp(self):
        self.db.execute("UPDATE touches SET happened='yesterday' WHERE person=1")
        with self.assertRaisesRegex(QualityError, "UTC"):
            compile_report(self.db)

    def test_orphan_source(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE leads SET source='Unknown' WHERE person=1")

    def test_reserved_name(self):
        self.db.execute("INSERT INTO campaigns VALUES ('Untracked', 250)")
        with self.assertRaisesRegex(QualityError, "campaign names"):
            compile_report(self.db)

    def test_failed_refresh_never_replaces_file(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            path.write_bytes(b"previous data")
            with self.assertRaisesRegex(QualityError, "Qualified"):
                refresh(path, bad_batch)
            self.assertEqual(path.read_bytes(), b"previous data")
            with patch.object(Path, "replace", side_effect=OSError("write denied")):
                with self.assertRaises(OSError):
                    refresh(path)
            self.assertEqual(path.read_bytes(), b"previous data")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_simulated_retry(self):
        batch, runs = simulate()
        self.assertEqual([r["status"] for r in runs], ["Saved", "Blocked", "Recovered"])
        self.assertEqual(len(batch["views"]), 9)
        self.assertEqual(len(batch["checks"]), 7)
        self.assertTrue(all(r["failures"] == 0 for r in batch["checks"]))
