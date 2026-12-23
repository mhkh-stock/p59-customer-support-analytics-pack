# P59 — Package Note (Fiverr-ready)

**Gig title:** I will build your customer support analytics pack — SLA attainment, CSAT drivers, backlog ageing, reopen and repeat-contact analysis, verified three ways

**What the client gets:** from their helpdesk ticket extract (created /
first-response / resolved timestamps, channel, category, priority,
agent, status, reopen flag, CSAT) plus their SLA targets: volume by
channel/category/priority, first-response and resolution SLA
attainment vs target, median/p90 times, CSAT by category / agent
tenure / wait bucket with correlation and regression honestly scoped,
backlog ageing buckets, reopen rate, agent workload, weekly trend and
repeat-contact rate — as a live-formula Excel workbook, a PDF report
with charts, tidy CSVs, SQL that recomputes every headline, and a
rerunnable pipeline with a verification suite.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — Bahawalpur CoolPoint Appliances, a
fictional business, 14,800 tickets (seed 59), planted patterns stated
openly. The skill and method are real, the business is not. The sample
proves the method works: first-response SLA 88.82% with the Email/
Web-Form drag isolated, resolution SLA 68.79%, Repair & Service Visit
at 37.84% carrying half the backlog, CSAT 4.25 falling from 4.83 to
3.68 across wait buckets, 390-ticket backlog with 41.54% aged 31d+,
reopen 8.83%, repeat contact 19.11%.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Volume + first-response/resolution SLA attainment vs targets from the client's extract: tidy CSVs, definitions sheet, reconciliation check |
| Standard | $65 | 4 days | Everything in Basic + CSAT drivers (category/tenure/wait), backlog ageing, reopen/repeat-contact, agent workload, weekly trend, live-formula Excel workbook, PDF report + charts, SQL recomputation of headlines |
| Premium | $140 | 6 days | Everything in Standard + CSAT regression with honest scoping, data-quality rules as code, rerunnable pipeline + verification suite for monthly refresh, and 1 revision round |

**What's NOT included:** access to production helpdesk systems or
credentials handling — work runs on an extract the client exports;
setting their SLA targets or staffing plan for them (targets and the
business-hours calendar are agreed as definitions first); ticket-text
sentiment analysis; forecasting volume or CSAT.

**Delivery time note:** counts from the day the client shares the
ticket extract and confirms the definitions that decide the numbers —
SLA targets by priority, clock vs business hours, what counts as
resolved/reopened — not from order placement.

**Proof this service works:** this repo's SAMPLE — headlines recomputed
independently by dict-loop, SQL and pandas, group CSVs reconciled cell
by cell, hand-computed variant inputs (at-target SLA, bucket
boundaries) checked, workbook formulas live, headline numbers in the
docs machine-checked against the computed summary, data-quality rules
as code over every raw row.
