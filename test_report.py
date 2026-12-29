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




class CsvReports(unittest.TestCase):
    def setUp(self):
        from csv_sample import cohort
        self.cohort = cohort
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.dir = Path(self.folder.name)
        self.costs, self.leads = self.dir / "costs.csv", self.dir / "leads.csv"
        self.costs.write_bytes((ROOT / "sample-costs.csv").read_bytes())
        self.leads.write_bytes((ROOT / "sample-leads.csv").read_bytes())

    def test_source_and_credits_reconcile(self):
        data, history = simulate(self.cohort(self.costs, self.leads))
        total = data["cohort"][0]
        self.assertEqual((total["leads"], total["wins"], total["revenue"], total["spend"]),
                         (8, 3, 820001, 290000))
        self.assertEqual(history[1]["status"], "Blocked")
        for view in data["views"].values():
            self.assertEqual(sum(row["revenue"] for row in view["rows"]), 820001)
        rows = data["views"]["Linear-30"]["rows"]
        self.assertEqual(next(r["revenue"] for r in rows if r["channel"] == "Untracked"), 90000)

    def test_corrected_rebuild_after_rejected_input(self):
        from report import rebuild
        path = self.dir / "rebuilt.html"
        rebuild(self.costs, self.leads, self.dir)
        before = path.read_bytes()
        self.assertIn(b"Rebuilt from CSV", before)
        self.assertNotIn(b'src="results.js"', before)
        self.leads.write_bytes(self.leads.read_bytes().replace(b"S002", b"S001"))
        with self.assertRaises(ValueError):
            rebuild(self.costs, self.leads, self.dir)
        self.assertEqual(path.read_bytes(), before)
        self.leads.write_bytes((ROOT / "sample-leads.csv").read_bytes().replace(b"280000", b"280001"))
        rebuild(self.costs, self.leads, self.dir)
        self.assertIn(b'"revenue":820002', path.read_bytes())

    def test_malformed_or_private_fields_rejected_without_echo(self):
        original = self.leads.read_bytes()
        for before, after in [(b"S001", b"user@example.test"), (b"S002", b"S000"),
                              (b"won", b"pending"), (b"280000", b"-100"), (b"280000", b"0"),
                              (b"Display@3", b"</script>@3"), (b"Email@1", b"Email@1.5"),
                              (b"new,0", b"new,4"), (b"touches", b"touches,extra")]:
            self.leads.write_bytes(original.replace(before, after))
            with self.assertRaises(ValueError) as err:
                self.cohort(self.costs, self.leads)
            self.assertNotIn(after.decode(), str(err.exception))

    def test_missing_duplicate_or_fractional_spend(self):
        original = self.costs.read_bytes()
        for data in [original.replace(b"Display", b"Organic"), original.replace(b"80000", b"8.8"),
                     b"\n".join(original.splitlines()[:-1])]:
            self.costs.write_bytes(data)
            with self.assertRaises(ValueError):
                self.cohort(self.costs, self.leads)

    def test_zero_wins_and_no_spend(self):
        self.leads.write_text("lead,source,stage,revenue_cents,touches\nS009,Email,lost,0,Email@3\n")
        self.costs.write_text("\n".join(line.split(",")[0]+",0" if i else line
                                        for i, line in enumerate(self.costs.read_text().splitlines())))
        batch, _ = simulate(self.cohort(self.costs, self.leads))
        self.assertEqual(batch["cohort"][0]["wins"], 0)
        self.assertIsNone(batch["cohort"][0]["cac"])
        self.assertFalse(batch["views"]["Linear-30"]["paths"])

    def test_unrelated_output_is_preserved(self):
        from report import rebuild
        path = self.dir / "rebuilt.html"
        path.write_text("user file")
        with self.assertRaises(ValueError):
            rebuild(self.costs, self.leads, self.dir)
        self.assertEqual(path.read_text(), "user file")
