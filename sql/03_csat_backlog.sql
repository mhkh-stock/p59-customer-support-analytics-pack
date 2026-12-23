-- P59 SAMPLE: CSAT by category/tenure/wait bucket, backlog ageing.
SELECT category, COUNT(csat) AS responses, ROUND(AVG(csat), 3) AS csat_mean
FROM enriched WHERE csat IS NOT NULL GROUP BY category ORDER BY csat_mean;
SELECT tenure_band, COUNT(csat) AS responses,
       ROUND(AVG(csat), 3) AS csat_mean
FROM enriched WHERE csat IS NOT NULL GROUP BY tenure_band;
SELECT CASE WHEN resolution_hours <= 4 THEN '<=4h'
            WHEN resolution_hours <= 24 THEN '4-24h'
            WHEN resolution_hours <= 72 THEN '1-3d'
            WHEN resolution_hours <= 168 THEN '3-7d'
            ELSE '>7d' END AS wait_bucket,
       COUNT(csat) AS responses, ROUND(AVG(csat), 3) AS csat_mean
FROM enriched WHERE csat IS NOT NULL GROUP BY wait_bucket;
SELECT CASE WHEN age_days <= 1 THEN '0-1d' WHEN age_days <= 3 THEN '2-3d'
            WHEN age_days <= 7 THEN '4-7d' WHEN age_days <= 14 THEN '8-14d'
            WHEN age_days <= 30 THEN '15-30d' ELSE '31d+' END AS age_bucket,
       COUNT(*) AS open_tickets
FROM (SELECT (julianday('2026-06-30 23:59') - julianday(created_at))
             AS age_days
      FROM enriched WHERE is_open = 1)
GROUP BY age_bucket;
