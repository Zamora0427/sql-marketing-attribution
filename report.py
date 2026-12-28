"""Rebuild the offline dashboard from deterministic fictional events using SQLite."""
import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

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
    for i, (value, path) in enumerate(journeys, 1):
        close = datetime(2025, 6, 2 + i, 12)
        db.execute("INSERT INTO opportunities VALUES (?,?,?,?,?)",
                   (f"D{i:02}", i, str(close), "lost" if i == 14 else "won", value))
        for j, (channel, age) in enumerate(path):
            row = (f"E{i:02}-{j}", i, channels[channel], str(close - timedelta(days=age)))
            db.execute("INSERT INTO touches VALUES (?,?,?,?)", row)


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
    if sum(r["revenue"] for r in rows) != revenue or sum(r["spend"] for r in rows) != spend:
        raise ArithmeticError("Totals do not reconcile")
    return dict(rows=rows, paths=paths, revenue=revenue, wins=wins, spend=spend)


def build():
    db = database()
    seed(db)
    result = {f"{model}-{days}": report(db, model, days)
              for model in MODELS for days in WINDOWS}
    db.close()
    return "const results = " + json.dumps(result, separators=(",", ":")) + ";\n"


if __name__ == "__main__":
    (ROOT / "results.js").write_text(build(), encoding="utf8", newline="\n")
    print("Built nine reconciled views. Open index.html.")
