-- All amounts are integer US cents. Each opportunity models at most one close.
PRAGMA foreign_keys = ON;
CREATE TABLE campaigns (
    campaign TEXT PRIMARY KEY NOT NULL,
    spend INTEGER NOT NULL CHECK (spend >= 0)
) STRICT;
-- A lead's original source stays fixed across attribution models.
CREATE TABLE leads (
    person INTEGER PRIMARY KEY,
    source TEXT REFERENCES campaigns(campaign),
    qualified INTEGER NOT NULL CHECK (qualified IN (0, 1))
) STRICT;
CREATE TABLE touches (
    event_id TEXT PRIMARY KEY NOT NULL,
    person INTEGER NOT NULL REFERENCES leads(person),
    campaign TEXT NOT NULL REFERENCES campaigns(campaign),
    happened TEXT NOT NULL
) STRICT;
CREATE INDEX timeline ON touches(person, happened, event_id);
CREATE TABLE opportunities (
    deal TEXT PRIMARY KEY NOT NULL,
    person INTEGER NOT NULL REFERENCES leads(person),
    closed TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('won', 'lost')),
    cents INTEGER NOT NULL CHECK (cents >= 0)
) STRICT;
