-- One row per eligible touch, or a single untracked row for an unmatched win.
-- ISO timestamps are UTC. Both ends of the lookback interval are inclusive.
WITH paths AS (
    SELECT d.deal, d.closed, d.cents, t.event_id, t.happened,
           COALESCE(t.campaign, 'Untracked') AS campaign,
           ROW_NUMBER() OVER ordered AS position,
           COUNT(*) OVER (PARTITION BY d.deal) AS steps
    FROM opportunities AS d
    LEFT JOIN touches AS t
      ON t.person = d.person
     AND t.happened BETWEEN datetime(d.closed, '-' || :days || ' days') AND d.closed
    WHERE d.outcome = 'won'
    WINDOW ordered AS (PARTITION BY d.deal ORDER BY t.happened, t.event_id)
)
SELECT *,
    CASE :model
      WHEN 'First' THEN CASE WHEN position = 1 THEN cents ELSE 0 END
      WHEN 'Last' THEN CASE WHEN position = steps THEN cents ELSE 0 END
      -- Remainder cents go to the earliest touches, deterministically.
      WHEN 'Linear' THEN cents / steps + (position <= cents % steps)
    END AS credit
FROM paths
ORDER BY closed, deal, position;
