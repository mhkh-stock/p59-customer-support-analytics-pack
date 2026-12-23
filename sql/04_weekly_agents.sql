-- P59 SAMPLE: weekly trend and agent workload.
SELECT date(created_at, 'weekday 0', '-6 days') AS week_start_monday,
       COUNT(*) AS tickets,
       ROUND(100.0 * AVG(frt_hours <= frt_target_hours), 2) AS frt_sla_pct,
       ROUND(AVG(csat), 2) AS csat_mean
FROM enriched GROUP BY week_start_monday ORDER BY week_start_monday;
SELECT agent_id, tenure_band, COUNT(*) AS tickets, SUM(is_open) AS open_tickets,
       ROUND(AVG(csat), 2) AS csat_mean,
       ROUND(100.0 * AVG(reopened), 2) AS reopen_rate_pct
FROM enriched GROUP BY agent_id, tenure_band ORDER BY tickets DESC;
