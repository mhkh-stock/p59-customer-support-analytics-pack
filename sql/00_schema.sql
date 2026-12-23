-- P59 SAMPLE schema: Bahawalpur CoolPoint Appliances (fictional).
-- Timestamps stored as 'YYYY-MM-DD HH:MM' text; julianday() gives hours.
CREATE TABLE tickets (
    ticket_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    channel TEXT NOT NULL,
    category TEXT NOT NULL,
    product TEXT NOT NULL,
    priority TEXT NOT NULL,
    agent_id TEXT NOT NULL,
    first_response_at TEXT NOT NULL,
    resolved_at TEXT,
    status TEXT NOT NULL,
    reopened INTEGER NOT NULL,
    csat INTEGER
);
CREATE TABLE agents (
    agent_id TEXT PRIMARY KEY,
    tenure_months INTEGER NOT NULL,
    tenure_band TEXT NOT NULL
);
CREATE TABLE sla_targets (
    priority TEXT PRIMARY KEY,
    frt_target_hours REAL NOT NULL,
    resolution_target_hours REAL NOT NULL
);
CREATE VIEW enriched AS
SELECT t.*, a.tenure_months, a.tenure_band,
       s.frt_target_hours, s.resolution_target_hours,
       ROUND((julianday(t.first_response_at) - julianday(t.created_at)) * 24, 6)
           AS frt_hours,
       ROUND((julianday(t.resolved_at) - julianday(t.created_at)) * 24, 6)
           AS resolution_hours,
       CASE WHEN t.status IN ('Open','In Progress','Pending Customer')
            THEN 1 ELSE 0 END AS is_open
FROM tickets t
JOIN agents a ON a.agent_id = t.agent_id
JOIN sla_targets s ON s.priority = t.priority;
