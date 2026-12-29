-- Each row is a blocking check with the number of violations.
SELECT 'Source batches present' AS label,
       (NOT EXISTS (SELECT 1 FROM leads)) +
       (NOT EXISTS (SELECT 1 FROM opportunities)) +
       (NOT EXISTS (SELECT 1 FROM campaigns)) +
       (NOT EXISTS (SELECT 1 FROM touches)) AS failures
UNION ALL
SELECT 'Valid campaign names', COUNT(*) FROM campaigns
WHERE trim(campaign)='' OR campaign IN ('Untracked','All sources')
UNION ALL
SELECT 'Linked records', COUNT(*) FROM pragma_foreign_key_check
UNION ALL
SELECT 'One deal per person', COUNT(*) FROM (
    SELECT person FROM opportunities GROUP BY person HAVING COUNT(*) > 1
)
UNION ALL
SELECT 'Qualified leads for all deals', COUNT(*) FROM opportunities
JOIN leads USING (person) WHERE qualified=0
UNION ALL
SELECT 'Valid UTC timestamps', COUNT(*) FROM (
    SELECT happened AS stamp FROM touches UNION ALL SELECT closed FROM opportunities
) WHERE datetime(stamp,'+0 seconds') IS NOT stamp;
