-- Count each lead once. The quality gate enforces one opportunity per person.
-- Spend belongs to a campaign, so join it only after the person-level rollup.
WITH cohort AS (
    SELECT COALESCE(l.source, 'Untracked') AS channel,
           COUNT(*) AS leads, SUM(l.qualified) AS qualified,
           COUNT(o.deal) AS deals, COUNT(*) FILTER (WHERE o.outcome='won') AS wins,
           SUM(CASE WHEN o.outcome='won' THEN o.cents ELSE 0 END) AS revenue
    FROM leads l LEFT JOIN opportunities o USING (person)
    GROUP BY l.source
), costs AS (
    SELECT campaign AS channel, spend FROM campaigns
    UNION ALL SELECT 'Untracked', NULL
), combined AS (
    SELECT channel, spend, COALESCE(leads,0) AS leads,
           COALESCE(qualified,0) AS qualified, COALESCE(deals,0) AS deals,
           COALESCE(wins,0) AS wins, COALESCE(revenue,0) AS revenue
    FROM costs LEFT JOIN cohort USING (channel)
), totals AS (
    SELECT * FROM combined
    UNION ALL
    SELECT 'All sources', SUM(spend), SUM(leads), SUM(qualified),
           SUM(deals), SUM(wins), SUM(revenue) FROM combined
)
SELECT *, ROUND(100.0 * wins / NULLIF(leads,0), 1) AS conversion,
       CAST(ROUND(1.0 * spend / NULLIF(wins,0)) AS INTEGER) AS cac
FROM totals ORDER BY (channel='All sources') DESC, revenue DESC, channel;
