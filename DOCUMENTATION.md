# P59 Documentation (SAMPLE)

## What this pack is
A customer-support analytics pack for a fictional home-appliances
business (Bahawalpur CoolPoint Appliances), Jul 2025–Jun 2026, 14,800
synthetic tickets (seed 59). It demonstrates the method a client would
receive on their own helpdesk extract.

## Pipeline
`python src/run_all.py` runs, in order: generate_data (seeded SAMPLE
CSVs) → metrics (SQLite DB from sql/00_schema.sql, volume, SLA, CSAT,
backlog, workload, weekly trend, repeat contacts, summary JSON +
CSVs) → data_quality (20 rules as code) → charts (4 PNG) →
build_workbook (live-formula xlsx) → build_report (PDF) → checks
(independent verification; count recorded in the summary,
workbook/report rebuilt, checks re-run).

## Key outputs
- outputs/customer_support_summary_SAMPLE.json — headline numbers
- outputs/volume_by_{channel,category,priority}_SAMPLE.csv,
  sla_by_{priority,category}_SAMPLE.csv,
  csat_by_{category,tenure,wait_bucket,channel}_SAMPLE.csv,
  backlog_ageing_SAMPLE.csv, backlog_by_category_SAMPLE.csv,
  agent_workload_SAMPLE.csv, weekly_trend_SAMPLE.csv,
  data_quality_SAMPLE.csv
- outputs/customer_support_workbook_SAMPLE.xlsx — Dashboard (live
  formulas), SLA by priority/category, Volume by channel/category,
  CSAT by wait/tenure, Backlog ageing, Agent workload, Weekly trend,
  Notes & definitions
- outputs/customer_support_report_SAMPLE.pdf + 4 chart PNGs

## Definitions
See docs/method.md (SLA, CSAT, backlog, reopen, repeat contact,
regression scope) and docs/data_dictionary.md (every raw column).
Package tiers: PACKAGE-NOTE.md. Data provenance: data/README.md.

## Honesty
SAMPLE synthetic data, fictional company, planted patterns stated in
README.md. Never real client work. CSAT regression is associational;
SLA scored on clock hours in this SAMPLE.
