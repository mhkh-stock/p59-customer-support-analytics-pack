# P59 Method (SAMPLE)

## Definitions
- **First-response time (FRT)** = first_response_at − created_at, in
  clock hours. **Resolution time** = resolved_at − created_at.
- **SLA met** = hours ≤ target for the ticket's priority. Targets
  (SAMPLE, `data/raw/sla_targets_SAMPLE.csv`): Critical 0.5h FRT / 8h
  resolution, High 2h/24h, Medium 8h/72h, Low 24h/168h. Exactly at
  target counts as met (checked as a variant input).
- **Resolution SLA denominator** = resolved/closed tickets only. Open
  tickets (Open / In Progress / Pending Customer) have no resolution
  time; counting them as met flatters, as breached punishes tickets
  created yesterday. They are reported as **backlog** instead.
- **Backlog ageing** at snapshot 2026-06-30 23:59: age = snapshot −
  created_at, buckets 0–1d, 2–3d, 4–7d, 8–14d, 15–30d, 31d+
  (upper bound inclusive).
- **CSAT** = mean of 1–5 survey responses; response rate = responses /
  resolved-or-closed. Wait bucket from resolution hours: ≤4h, 4–24h,
  1–3d, 3–7d, >7d (upper bound inclusive).
- **Reopen rate** = reopened / resolved-or-closed.
- **Repeat-contact rate** = tickets whose customer had an earlier
  ticket within the prior 30 days / all tickets. A customer's first
  ticket in the window is never a repeat (left-censoring at Jul 2025
  understates early repeats — stated, not hidden).
- **Weekly trend** weeks start Monday; peak/quiet are computed on
  full Mon–Sun weeks only (edge weeks are partial).
- **Agent workload** counts assigned tickets; it does not adjust for
  part-time hours, leave, or category mix — a real engagement must.

## CSAT drivers — honest scope
OLS: CSAT ~ log10(resolution hours) + reopened + junior-agent flag,
respondents only, numpy lstsq. Log wait because CSAT responds to
multiplicative delay (1h→10h hurts like 10h→100h). This is
**association, not causation**: category/priority mix, channel, and
survey non-response (45.23% respond in the SAMPLE) are uncontrolled,
and unhappy customers may respond at different rates. R² and the
raw correlation are reported alongside so the strength is not
oversold. A real engagement would add category/priority controls and
a non-response check before recommending spend.

## Clock vs business hours
This SAMPLE scores SLA on clock hours. Most real helpdesks score on
business hours with holiday calendars; switching calendars changes
every attainment number, especially Email/Web Form and Low priority.
Agree the calendar before comparing to any published SLA.

## Verification
Headlines computed three ways: pandas (`src/metrics.py`), SQL in
`sql/` against SQLite, plain dict-loop (`src/checks.py`). Group CSVs
reconciled cell by cell; hand-computed variants cover at-target SLA,
bucket boundaries, and missing resolution. Data-quality rules
(`src/data_quality.py`) run over every raw row.
