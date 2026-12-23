# P59 Data Dictionary (SAMPLE)

## data/raw/tickets_SAMPLE.csv (14,800 rows)
| Column | Type | Meaning |
|---|---|---|
| ticket_id | text | T-00001… unique ticket key |
| customer_id | text | C-00001… customer key (repeat-contact analysis) |
| created_at | timestamp | Ticket creation, `YYYY-MM-DD HH:MM` |
| channel | text | Phone / WhatsApp / Email / Walk-in / Web Form |
| category | text | Repair & Service Visit, Warranty Claim, Installation, Billing & Payment, Product Enquiry, Complaint & Escalation, Spare Parts, Delivery & Returns |
| product | text | Appliance line (Split AC, Refrigerator, …) |
| priority | text | Critical / High / Medium / Low (drives SLA targets) |
| agent_id | text | A-01…A-14, joins agents_SAMPLE.csv |
| first_response_at | timestamp | First agent response |
| resolved_at | timestamp/blank | Blank while ticket is open |
| status | text | Open / In Progress / Pending Customer / Resolved / Closed |
| reopened | 0/1 | 1 if resolved ticket was reopened (resolved/closed only) |
| csat | 1–5/blank | Survey score; blank = no response or still open |

## data/raw/agents_SAMPLE.csv (14 rows)
| Column | Type | Meaning |
|---|---|---|
| agent_id | text | A-01…A-14 |
| tenure_months | int | Months in role at snapshot |
| tenure_band | text | Junior (<12m) / Mid (12-35m) / Senior (36m+) |

## data/raw/sla_targets_SAMPLE.csv (4 rows)
| Column | Type | Meaning |
|---|---|---|
| priority | text | Critical / High / Medium / Low |
| frt_target_hours | float | First-response SLA target, clock hours |
| resolution_target_hours | float | Resolution SLA target, clock hours |

## Derived (src/metrics.py, sql/00_schema.sql enriched view)
frt_hours, resolution_hours, is_open, frt_sla_met, res_sla_met,
wait_bucket, age_days/age_bucket (backlog), week_start (Monday),
repeat_30d. Definitions: docs/method.md. All SAMPLE data.
