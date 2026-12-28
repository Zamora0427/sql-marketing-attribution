-- Aggregate the touch ledger before joining spend to avoid multiplying costs.
WITH totals AS (
    SELECT campaign, SUM(credit) AS revenue,
           COUNT(DISTINCT CASE WHEN credit > 0 THEN deal END) AS wins
    FROM credits GROUP BY campaign
), costs AS (
    SELECT campaign, spend FROM campaigns
    UNION ALL SELECT 'Untracked', 0
)
SELECT c.campaign AS channel, c.spend, COALESCE(t.revenue,0) AS revenue,
       COALESCE(t.wins,0) AS wins,
       ROUND(1.0 * COALESCE(t.revenue,0) / NULLIF(c.spend,0),2) AS roas
FROM costs AS c LEFT JOIN totals AS t ON t.campaign = c.campaign
ORDER BY revenue DESC, channel;
