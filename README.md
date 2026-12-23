# P59 — Customer Support Analytics Pack: SLA attainment, CSAT drivers, backlog ageing

**Client (SAMPLE):** Bahawalpur CoolPoint Appliances — fictional
home-appliances retailer/service network · **Data:** Jul 2025–Jun 2026,
14,800 tickets, 6,089 customers, 8 categories, 5 channels, 4 priorities,
14 agents · **Status: SAMPLE delivery on DEMO data**
**Tools:** Python (pandas) · SQLite SQL · Excel live formulas ·
reportlab · matplotlib
**Deliverable:** ticket volume by channel/category/priority,
first-response + resolution SLA attainment vs targets, CSAT drivers
(category / agent tenure / wait bucket, correlation + OLS honestly
scoped), backlog ageing, reopen rate, agent workload, weekly trend and
repeat-contact rate — as CSVs + summary JSON +
`outputs/customer_support_workbook_SAMPLE.xlsx` (live-formula
dashboard) + `outputs/customer_support_report_SAMPLE.pdf` + 4 charts
+ rerunnable pipeline with an independent verification suite

> ⚠️ **What this is and is not.** Bahawalpur CoolPoint Appliances is a
> fictional company and every number comes from synthetic data
> (seed 59) with openly planted patterns: Repair resolving slowly and
> breaching SLA, CSAT falling as wait grows, junior agents reopening
> more, a summer AC-season volume spike, and a stuck old backlog tail.
> This is never claimed as real client work. A real engagement needs
> the client's helpdesk extract and SLA targets agreed as definitions
> first.

I built this pack the way I would deliver it to a paying client:
every headline is computed three ways — pandas, the SQL in `sql/`
run against the SQLite database, and a plain dict-loop recomputation
in `src/checks.py` — plus hand-computed variant inputs (at-target SLA,
bucket boundaries, missing resolution) that catch the classic
support-analytics mistakes.

## Business question it answers

> "Are we answering and fixing fast enough against our own SLA
> promises, what is actually driving customer satisfaction down, and
> how old is the backlog nobody is looking at?"

## Findings (computed from the SAMPLE data)

- **Volume:** 14,800 tickets; Phone 37.86% and WhatsApp 29.32% carry
  two-thirds. Peak full week 22 Jun 2026 with 454 tickets vs quiet
  week 5 Jan 2026 with 177 — summer AC season is 2.6x winter load, so
  staffing to the annual average guarantees summer SLA failure.
- **First-response SLA 88.82%** (median 0.47h), but the average hides
  the channel split: Phone 99.91% and WhatsApp 97.03% vs Email 47.48%
  and Web Form 61.24%. The inbox channels are where first response
  dies.
- **Resolution SLA 68.79%** of 14,410 resolved/closed (median 35.3h,
  p90 150.6h). By priority: Critical 47.63% (8h target), High 56.82%
  (24h), Medium 67.96% (72h), Low 84.94% (168h) — the most urgent
  tickets miss most, the opposite of the promise.
- **Repair & Service Visit is the breaching category:** 27.28% of
  tickets, only 37.84% resolution SLA, 15.66% reopen rate (vs 8.83%
  overall), and 192 of the 390 open backlog tickets. One category,
  one field-service process, most of the problem.
- **CSAT 4.25/5** from 6,517 responses (45.23% of resolved). CSAT
  falls monotonically with wait: 4.83 (resolved ≤4h) → 4.52 (4–24h)
  → 4.22 (1–3d) → 3.96 (3–7d) → 3.68 (>7d). Speed is the
  satisfaction lever in this data.
- **CSAT drivers (OLS, n=6,517, honestly scoped):** CSAT ~
  log10(resolution hours) coef −0.518 per 10x wait, reopened −0.791,
  junior agent −0.291; R²=0.326, correlation (log wait, CSAT) −0.420.
  Association, not causation — category/priority mix and survey
  non-response are not controlled (see `docs/method.md`).
- **Tenure gap:** Junior (<12m) CSAT 3.96 vs Senior (36m+) 4.39 —
  coaching/shadowing for juniors is worth more than headcount here.
- **Backlog:** 390 open (2.64%) at 30 Jun 2026, median age 15.3 days,
  196 aged 15d+ and 162 (41.54%) aged 31d+. A small backlog that is
  old is worse than a large young one — these customers have already
  waited a month.
- **Reopen 8.83%** (1,273 tickets) and **repeat contact 19.11%**
  (2,828 tickets from a customer who contacted within the prior
  30 days) — roughly one ticket in five is a customer coming back.

## Definitions that decide the numbers

SLA met = hours ≤ target for the ticket's priority (Critical 0.5h/8h,
High 2h/24h, Medium 8h/72h, Low 24h/168h for first-response/
resolution). Resolution SLA is scored on resolved/closed tickets
only; open tickets are backlog at the 30 Jun 2026 23:59 snapshot,
never silently counted as met or breached. CSAT = mean of 1–5 survey
responses with the response rate stated. Repeat contact = same
customer, earlier ticket within the prior 30 days. Full definitions
and edge cases: `docs/method.md`.

## Structure

```
data/raw/       SAMPLE tickets + agents + SLA targets CSVs
data/processed/ SQLite DB (rebuildable, not shipped)
sql/            00 schema+enriched view, 01 volume, 02 SLA,
                03 CSAT/backlog, 04 weekly/agents
src/            generate_data, metrics, data_quality, charts,
                build_workbook, build_report, checks, run_all
outputs/        summary JSON, CSVs, workbook, PDF report, 4 charts
docs/           data_dictionary.md, method.md
```

## How to rebuild

```bash
python src/run_all.py
```

Generates the SAMPLE data (seed 59), builds the SQLite database from
`sql/00_schema.sql`, computes volume/SLA/CSAT/backlog/workload/trend,
runs data-quality rules, writes CSVs/JSON/charts/workbook/report,
then runs the verification suite.

## Honesty notes

- SAMPLE synthetic data, fictional company; never real client work.
- Planted patterns are stated openly; finding them proves the method
  detects them, not that any real business has them.
- CSAT regression is associational, on respondents only; non-response
  bias (45.23% response) can move real CSAT either way.
- Business-hours vs clock-hours: this SAMPLE scores SLA on clock
  hours; a real engagement must agree the calendar first — it changes
  every attainment number.
- No ticket text/sentiment, no cost-per-ticket, no channel-shift
  modelling in this SAMPLE.
