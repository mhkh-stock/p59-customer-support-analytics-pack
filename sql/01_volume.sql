-- P59 SAMPLE: ticket volume by channel / category / priority.
SELECT channel, COUNT(*) AS tickets, SUM(is_open) AS open_tickets,
       ROUND(100.0 * AVG(frt_hours <= frt_target_hours), 2) AS frt_sla_pct
FROM enriched GROUP BY channel ORDER BY tickets DESC;
SELECT category, COUNT(*) AS tickets, SUM(is_open) AS open_tickets
FROM enriched GROUP BY category ORDER BY tickets DESC;
SELECT priority, COUNT(*) AS tickets FROM enriched
GROUP BY priority;
