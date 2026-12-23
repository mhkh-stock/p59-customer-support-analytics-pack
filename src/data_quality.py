"""P59 data-quality rules as code over the raw SAMPLE extract."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OPEN = ["Open", "In Progress", "Pending Customer"]


def run():
    t = pd.read_csv(ROOT / "data/raw/tickets_SAMPLE.csv")
    ag = pd.read_csv(ROOT / "data/raw/agents_SAMPLE.csv")
    sla = pd.read_csv(ROOT / "data/raw/sla_targets_SAMPLE.csv")
    created = pd.to_datetime(t.created_at)
    frt = pd.to_datetime(t.first_response_at)
    res = pd.to_datetime(t.resolved_at, errors="coerce")
    csat = pd.to_numeric(t.csat, errors="coerce")
    rules = [
        ("ticket_id unique", t.ticket_id.is_unique),
        ("ticket_id non-null", t.ticket_id.notna().all()),
        ("created_at within Jul2025-Jun2026",
         created.between("2025-07-01", "2026-06-30 23:59").all()),
        ("first_response_at >= created_at", (frt >= created).all()),
        ("resolved_at >= first_response_at where present",
         (res.dropna() >= frt[res.notna()]).all()),
        ("open statuses have no resolved_at",
         res[t.status.isin(OPEN)].isna().all()),
        ("resolved/closed have resolved_at",
         res[~t.status.isin(OPEN)].notna().all()),
        ("status in known set", t.status.isin(
            OPEN + ["Resolved", "Closed"]).all()),
        ("priority in SLA targets", t.priority.isin(sla.priority).all()),
        ("agent_id in agents table", t.agent_id.isin(ag.agent_id).all()),
        ("channel in known set", t.channel.isin(
            ["Phone", "WhatsApp", "Email", "Walk-in", "Web Form"]).all()),
        ("csat in 1..5 where present",
         csat.dropna().between(1, 5).all()),
        ("csat only on resolved/closed",
         csat[t.status.isin(OPEN)].isna().all()),
        ("reopened in {0,1}", t.reopened.isin([0, 1]).all()),
        ("reopened only on resolved/closed",
         (t.reopened[t.status.isin(OPEN)] == 0).all()),
        ("customer_id non-null", t.customer_id.notna().all()),
        ("category non-null", t.category.notna().all()),
        ("SLA targets positive", (sla.frt_target_hours > 0).all()
         and (sla.resolution_target_hours > 0).all()),
        ("resolution target > FRT target per priority",
         (sla.resolution_target_hours > sla.frt_target_hours).all()),
        ("agent tenure positive", (ag.tenure_months > 0).all()),
    ]
    out = pd.DataFrame([dict(rule=r, passed=bool(p)) for r, p in rules])
    out.to_csv(ROOT / "outputs/data_quality_SAMPLE.csv", index=False)
    return out


if __name__ == "__main__":
    dq = run()
    print(f"{int(dq.passed.sum())}/{len(dq)} rules pass")
