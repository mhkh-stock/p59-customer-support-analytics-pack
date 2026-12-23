-- P59 SAMPLE: SLA attainment by priority and category.
-- Resolution SLA scored on resolved/closed tickets only.
SELECT priority, COUNT(*) AS tickets,
       ROUND(100.0 * AVG(frt_hours <= frt_target_hours), 2) AS frt_sla_pct,
       SUM(1 - is_open) AS resolved_tickets,
       ROUND(100.0 * SUM(CASE WHEN is_open = 0
             AND resolution_hours <= resolution_target_hours
             THEN 1 ELSE 0 END) / SUM(1 - is_open), 2)
           AS resolution_sla_pct
FROM enriched GROUP BY priority;
SELECT category, COUNT(*) AS tickets,
       ROUND(100.0 * SUM(CASE WHEN is_open = 0
             AND resolution_hours <= resolution_target_hours
             THEN 1 ELSE 0 END) / SUM(1 - is_open), 2)
           AS resolution_sla_pct,
       ROUND(100.0 * SUM(reopened) / SUM(1 - is_open), 2)
           AS reopen_rate_pct
FROM enriched GROUP BY category ORDER BY resolution_sla_pct;
