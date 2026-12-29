"""Rebuild the offline dashboard from deterministic fictional events using SQLite."""
import argparse
import csv
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from csv_sample import cohort

ROOT = Path(__file__).resolve().parent
MODELS = ("First", "Last", "Linear")
WINDOWS = (7, 30, 60)


def sql(name):
    return (ROOT / name).read_text(encoding="utf8").strip().rstrip(";")


def database():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(sql("schema.sql"))
    return db


def seed(db):
    channels = ["Paid search", "Field events", "Email", "Organic", "Partners", "Display"]
    db.executemany("INSERT INTO campaigns VALUES (?,?)",
                   zip(channels, [845000, 570000, 135000, 0, 315000, 125000]))
    # Each pair describes a campaign index and days before close. Include
    # repeated channels, late events, a lost deal and an unmatched opportunity.
    journeys = [
        (480000, [(0, 17), (2, 2)]), (622001, [(1, 25), (4, 8), (2, 3)]),
        (510000, [(0, 42), (3, 9), (0, 1)]), (290000, [(3, 2), (0, -1)]),
        (735000, [(4, 11), (1, 4)]), (805000, [(1, 30), (0, 7), (2, 1)]),
        (410000, [(0, 12), (3, 6)]), (96000, []),
        (645000, [(2, 50), (4, 21), (0, 6)]), (329000, [(0, 31), (2, 14)]),
        (745000, [(1, 18), (2, 0)]), (290000, [(3, 7), (0, 7)]),
        (598500, [(4, 37), (2, 12), (3, 2)]), (800000, [(5, 2)])
    ]
    # Recorded origin is independent of a model's eligible touch window.
    origins = [0, 1, 0, 3, 4, 1, 0, None, 2, 0, 1, 3, 4, 5]
    for i, ((value, path), origin) in enumerate(zip(journeys, origins, strict=True), 1):
        db.execute("INSERT INTO leads VALUES (?,?,1)",
                   (i, channels[origin] if origin is not None else None))
        close = datetime(2025, 6, 2 + i, 12)
        db.execute("INSERT INTO opportunities VALUES (?,?,?,?,?)",
                   (f"D{i:02}", i, str(close), "lost" if i == 14 else "won", value))
        for j, (channel, age) in enumerate(path):
            row = (f"E{i:02}-{j}", i, channels[channel], str(close - timedelta(days=age)))
            db.execute("INSERT INTO touches VALUES (?,?,?,?)", row)

    # Add non-converters to the cohort. Counts are incremental and nested.
    extra = [(16, 7, 3), (13, 7, 2), (17, 6, 2),
             (19, 7, 2), (8, 4, 1), (9, 3, 2)]
    person = len(journeys)
    for channel, (leads, qualified, losses) in zip(channels, extra, strict=True):
        for j in range(leads):
            person += 1
            db.execute("INSERT INTO leads VALUES (?,?,?)", (person, channel, j < qualified))
            if j < losses:
                db.execute("INSERT INTO opportunities VALUES (?,?,?,'lost',?)",
                           (f"D{person:02}", person, "2025-06-20 12:00:00", 245000))


def report(db, model, days):
    if model not in MODELS or days not in WINDOWS:
        raise ValueError("Unsupported model or lookback")
    db.execute("DROP TABLE IF EXISTS temp.credits")
    db.execute("CREATE TEMP TABLE credits AS " + sql("credit.sql"),
               {"model": model, "days": days})
    rows = [dict(r) for r in db.execute(sql("summary.sql"))]
    paths = [dict(r) for r in db.execute("SELECT * FROM credits ORDER BY deal, position")]
    revenue, wins = db.execute(
        "SELECT COALESCE(SUM(cents),0), COUNT(*) FROM opportunities WHERE outcome='won'"
    ).fetchone()
    spend = db.execute("SELECT COALESCE(SUM(spend),0) FROM campaigns").fetchone()[0]
    mismatch = db.execute("""
        SELECT o.deal FROM opportunities o LEFT JOIN credits c USING (deal)
        WHERE o.outcome='won' GROUP BY o.deal HAVING SUM(c.credit) IS NOT o.cents
    """).fetchone()
    if (mismatch or sum(r["revenue"] for r in rows) != revenue
            or sum(r["spend"] for r in rows) != spend):
        raise ArithmeticError("Totals do not reconcile")
    return dict(rows=rows, paths=paths, revenue=revenue, wins=wins, spend=spend)


class QualityError(ValueError):
    """A batch failed validation and must not replace the saved report."""


def compile_report(db):
    checks = [dict(row) for row in db.execute(sql("checks.sql"))]
    errors = [f"{r['label']} ({r['failures']})" for r in checks if r["failures"]]
    if errors:
        raise QualityError(", ".join(errors))
    cohort = [dict(row) for row in db.execute(sql("acquisition.sql"))]
    views = {f"{model}-{days}": report(db, model, days)
             for model in MODELS for days in WINDOWS}
    for view in views.values():
        if any(view[key] != cohort[0][key] for key in ("wins", "revenue", "spend")):
            raise QualityError("Cohort and attribution totals differ")
    checks.append(dict(label=f"Revenue and spend across {len(views)} views", failures=0))
    return dict(views=views, cohort=cohort, checks=checks)


def replace_file(path, content):
    # Keep the temporary file on the same volume and close it before renaming.
    with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        staged = Path(tmp.name)
    try:
        staged.write_text(content, encoding="utf8", newline="\n")
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)


def refresh(path, initialize=seed):
    with closing(database()) as db:
        initialize(db)
        batch = compile_report(db)
    replace_file(path, json.dumps(batch, separators=(",", ":")))


def bad_batch(db, initialize=seed):
    initialize(db)
    db.execute("""UPDATE leads SET qualified=0 WHERE person=(
        SELECT person FROM opportunities ORDER BY deal != 'D02', deal LIMIT 1
    )""")


def simulate(initialize=seed):
    """Replay three synthetic clock ticks in an isolated folder. No scheduler."""
    runs = []
    with TemporaryDirectory() as folder:
        path = Path(folder) / "report.json"
        refresh(path, initialize)
        original = path.read_bytes()
        runs.append(dict(time="08:00", status="Saved", detail="All checks passed. Snapshot saved."))
        try:
            refresh(path, lambda db: bad_batch(db, initialize))
        except QualityError as error:
            if path.read_bytes() != original:
                raise RuntimeError("Previous snapshot changed during a failed refresh")
            runs.append(dict(time="09:00", status="Blocked", detail=str(error)))
        else:
            raise RuntimeError("Invalid fixture passed the quality gate")
        refresh(path, initialize)
        if path.read_bytes() != original:
            raise RuntimeError("Repaired batch did not reproduce the original report")
        runs.append(dict(time="09:05", status="Recovered",
                         detail="Qualification restored. Retry matched the original byte for byte."))
        return json.loads(path.read_bytes()), runs


def build():
    batch, runs = simulate()
    sections = dict(results=batch["views"], acquisition=batch["cohort"],
                    checks=batch["checks"], runs=runs)
    return "".join(f"const {key} = {json.dumps(value, separators=(',', ':'))};\n"
                   for key, value in sections.items())


def rebuild(cost_file, lead_file, directory=ROOT):
    """Publish one local snapshot only after all nine views and recovery pass."""
    path = directory / "rebuilt.html"
    marker = "<!-- Generated fictional cohort -->"
    if path.is_symlink() or (path.exists() and not path.read_text(encoding="utf8").startswith(marker)):
        raise ValueError("Move the unrelated rebuilt.html before trying again")
    batch, history = simulate(cohort(cost_file, lead_file))
    payload = json.dumps({**batch, "runs": history}, separators=(",", ":")).replace("<", "\\u003c")
    template = (ROOT / "index.html").read_text(encoding="utf8")
    changes = {
        '<script defer src="results.js"></script>':
            f'<script id="report-data" type="application/json">{payload}</script>\n'
            '  <script defer src="snapshot.js"></script>',
        "Bundled snapshot": "Rebuilt from CSV",
        "Open rebuilt.html after a successful run.": "This is the last successful CSV build.",
        "python report.py --simulate": "python report.py --csv sample-costs.csv sample-leads.csv --simulate",
    }
    for old, new in changes.items():
        if template.count(old) != 1:
            raise RuntimeError("Report template changed. Previous snapshot retained.")
        template = template.replace(old, new)
    replace_file(path, marker + "\n" + template)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulate", action="store_true", help="Replay in a temporary folder only")
    parser.add_argument("--csv", nargs=2, metavar=("COSTS", "LEADS"), help="Rebuild a fictional CSV cohort")
    args = parser.parse_args()
    try:
        if args.simulate:
            _, history = simulate(cohort(*args.csv) if args.csv else seed)
            for run in history:
                print(run["time"], run["status"], run["detail"])
        elif args.csv:
            rebuild(*args.csv)
            print("Reconciled nine CSV views. Open or refresh rebuilt.html.")
        else:
            replace_file(ROOT / "results.js", build())
            print("Built nine reconciled views. Open index.html.")
    except (ValueError, OSError, csv.Error, sqlite3.Error, ArithmeticError, RuntimeError) as error:
        reason = str(error) if type(error) in (ValueError, QualityError) else type(error).__name__
        parser.exit(1, f"Build stopped. Previous report retained. {reason}\n")
