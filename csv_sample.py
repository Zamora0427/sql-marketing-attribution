"""Strictly fictional offline CSV input for the attribution example."""
import csv
import io
import re
from pathlib import Path

CHANNELS = ("Paid search", "Field events", "Email", "Organic", "Partners", "Display")


def rows(file, header, maximum):
    path = Path(file)
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 250_000:
        raise ValueError("Expected a regular CSV under 250 KB")
    data = path.read_text(encoding="utf-8-sig")
    reader = csv.reader(io.StringIO(data, newline=""), strict=True)
    if next(reader, None) != header:
        raise ValueError("Check column names and order")
    for i, row in enumerate(reader, 1):
        if i > maximum or len(row) != len(header):
            raise ValueError(f"Check file length and columns at row {reader.line_num}")
        yield reader.line_num, row


def cents(text):
    return re.fullmatch(r"0|[1-9][0-9]{0,8}", text) is not None


def cohort(cost_file, lead_file):
    """Read inputs once so validation, replay and recovery share one batch."""
    costs, leads, deals, touches = {}, {}, [], []
    for line, (channel, spend) in rows(cost_file, ["campaign", "spend_cents"], 6):
        if channel not in CHANNELS or channel in costs or not cents(spend):
            raise ValueError(f"Check campaign and integer spend at cost row {line}")
        costs[channel] = int(spend)
    if set(costs) != set(CHANNELS):
        raise ValueError("Include each of the six sample campaigns exactly once")

    header = ["lead", "source", "stage", "revenue_cents", "touches"]
    for line, (name, source, stage, amount, path) in rows(lead_file, header, 999):
        if not re.fullmatch(r"S[0-9]{3}", name) or name == "S000" or name in leads:
            raise ValueError(f"Use a unique S001–S999 code at lead row {line}")
        if source and source not in costs:
            raise ValueError(f"Unknown source at lead row {line}")
        if stage not in ("new", "qualified", "lost", "won") or not cents(amount):
            raise ValueError(f"Check stage and whole cents at lead row {line}")
        if (stage == "won") != (int(amount) > 0):
            raise ValueError(f"Only wins must have positive revenue at lead row {line}")
        person = int(name[1:])
        leads[name] = (person, source or None, stage != "new")
        if stage in ("won", "lost"):
            deals.append(("D" + name[1:], person, "2025-06-30 12:00:00", stage, int(amount)))
        parts = path.split("|") if path else []
        if len(parts) > 12:
            raise ValueError(f"Use at most 12 touches at lead row {line}")
        for i, item in enumerate(parts):
            campaign, _, age = item.partition("@")
            if campaign not in costs or not re.fullmatch(r"0|[1-9][0-9]?", age):
                raise ValueError(f"Expected Campaign@days at lead row {line}")
            touches.append((f"{name}-{i:02}", person, campaign, f"-{age} days"))

    def initialize(db):
        db.executemany("INSERT INTO campaigns VALUES (?,?)", costs.items())
        db.executemany("INSERT INTO leads VALUES (?,?,?)", leads.values())
        db.executemany("INSERT INTO opportunities VALUES (?,?,?,?,?)", deals)
        db.executemany("INSERT INTO touches VALUES (?,?,?,datetime('2025-06-30 12:00:00',?))", touches)

    return initialize
