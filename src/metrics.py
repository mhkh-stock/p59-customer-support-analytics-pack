"""P59 metrics: volume, SLA, CSAT drivers, backlog, reopen, workload,
weekly trend, repeat contacts (SAMPLE).

Definitions (docs/method.md):
  FRT hours = first_response_at - created_at; resolution hours likewise.
  SLA met = hours <= target for the ticket priority (targets in
  sla_targets_SAMPLE.csv). Resolution SLA is scored on resolved/closed
  tickets only; open tickets are reported as backlog, never silently
  counted as met or breached.
  CSAT = mean of 1-5 survey responses (response rate stated; non-response
  bias is a stated limitation). Wait bucket = resolution-hours band.
  Backlog = status in Open/In Progress/Pending Customer at snapshot
  2026-06-30 23:59; ageing = snapshot - created_at in days.
  Reopen rate = reopened / resolved-or-closed tickets.
  Repeat-contact rate = tickets whose customer had an earlier ticket
  within the prior 30 days / all tickets.
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
SNAPSHOT = pd.Timestamp("2026-06-30 23:59")
OPEN_STATUSES = ["Open", "In Progress", "Pending Customer"]
WAIT_BUCKETS = ["<=4h", "4-24h", "1-3d", "3-7d", ">7d"]
AGE_BUCKETS = ["0-1d", "2-3d", "4-7d", "8-14d", "15-30d", "31d+"]


def sla_met(hours, target):
    """True/False, or None when hours is missing (open ticket)."""
    if hours is None or (isinstance(hours, float) and np.isnan(hours)):
        return None
    return bool(hours <= target)


def wait_bucket(hours):
    if hours is None or (isinstance(hours, float) and np.isnan(hours)):
        return None
    if hours <= 4:
        return "<=4h"
    if hours <= 24:
        return "4-24h"
    if hours <= 72:
        return "1-3d"
    if hours <= 168:
        return "3-7d"
    return ">7d"


def age_bucket(days):
    if days <= 1:
        return "0-1d"
    if days <= 3:
        return "2-3d"
    if days <= 7:
        return "4-7d"
    if days <= 14:
        return "8-14d"
    if days <= 30:
        return "15-30d"
    return "31d+"


def load():
    t = pd.read_csv(ROOT / "data/raw/tickets_SAMPLE.csv")
    ag = pd.read_csv(ROOT / "data/raw/agents_SAMPLE.csv")
    sla = pd.read_csv(ROOT / "data/raw/sla_targets_SAMPLE.csv")
    return enrich(t, ag, sla), ag, sla


def enrich(t, ag, sla):
    d = t.merge(ag, on="agent_id", how="left").merge(sla, on="priority",
                                                     how="left")
    for c in ("created_at", "first_response_at", "resolved_at"):
        d[c] = pd.to_datetime(d[c], errors="coerce")
    d["frt_hours"] = (d.first_response_at - d.created_at).dt.total_seconds() / 3600
    d["resolution_hours"] = (d.resolved_at - d.created_at).dt.total_seconds() / 3600
    d["is_open"] = d.status.isin(OPEN_STATUSES)
    d["frt_sla_met"] = d.frt_hours <= d.frt_target_hours
    d["res_sla_met"] = d.resolution_hours <= d.resolution_target_hours
    d["csat"] = pd.to_numeric(d.csat, errors="coerce")
    d["age_days"] = (SNAPSHOT - d.created_at).dt.total_seconds() / 86400
    d["wait_bucket"] = d.resolution_hours.map(wait_bucket)
    d["age_bucket"] = d.age_days.map(age_bucket)
    d["week_start"] = (d.created_at - pd.to_timedelta(
        d.created_at.dt.weekday, unit="D")).dt.normalize()
    # repeat contact: same customer, earlier ticket within prior 30 days
    d = d.sort_values(["customer_id", "created_at"]).reset_index(drop=True)
    prev = d.groupby("customer_id").created_at.shift(1)
    d["repeat_30d"] = ((d.created_at - prev).dt.total_seconds()
                       <= 30 * 86400).fillna(False)
    return d.sort_values("ticket_id").reset_index(drop=True)


def _pct(x):
    return round(float(x) * 100, 2)


def group_volume(d, col):
    g = d.groupby(col).agg(
        tickets=("ticket_id", "count"),
        open_tickets=("is_open", "sum"),
        frt_sla_pct=("frt_sla_met", lambda s: _pct(s.mean())),
        median_frt_hours=("frt_hours", lambda s: round(s.median(), 2)),
        median_resolution_hours=("resolution_hours",
                                 lambda s: round(s.median(), 1)),
        csat_mean=("csat", lambda s: round(s.mean(), 2)),
        csat_responses=("csat", "count")).reset_index()
    g["share_pct"] = (g.tickets / len(d) * 100).round(2)
    return g.sort_values("tickets", ascending=False).reset_index(drop=True)


def sla_table(d, col):
    rows = []
    for key, g in d.groupby(col):
        r = g[~g.is_open]
        rows.append(dict(
            group=key, tickets=len(g),
            frt_target_hours=(g.frt_target_hours.iloc[0]
                              if col == "priority" else ""),
            frt_sla_pct=_pct(g.frt_sla_met.mean()),
            median_frt_hours=round(g.frt_hours.median(), 2),
            p90_frt_hours=round(g.frt_hours.quantile(0.9), 2),
            resolution_target_hours=(g.resolution_target_hours.iloc[0]
                                     if col == "priority" else ""),
            resolved_tickets=len(r),
            resolution_sla_pct=_pct(r.res_sla_met.mean()) if len(r) else "",
            median_resolution_hours=round(r.resolution_hours.median(), 1),
            p90_resolution_hours=round(r.resolution_hours.quantile(0.9), 1),
            reopen_rate_pct=_pct(r.reopened.mean()) if len(r) else ""))
    order = (["Critical", "High", "Medium", "Low"] if col == "priority"
             else None)
    out = pd.DataFrame(rows)
    if order:
        out["__o"] = out.group.map({p: i for i, p in enumerate(order)})
        out = out.sort_values("__o").drop(columns="__o")
    else:
        out = out.sort_values("resolution_sla_pct")
    return out.rename(columns={"group": col}).reset_index(drop=True)


def csat_table(d, col, order=None):
    r = d[d.csat.notna()]
    g = r.groupby(col).agg(responses=("csat", "count"),
                           csat_mean=("csat", lambda s: round(s.mean(), 3)),
                           csat_5_pct=("csat", lambda s: _pct((s == 5).mean())),
                           csat_1_2_pct=("csat",
                                         lambda s: _pct((s <= 2).mean()))
                           ).reset_index()
    if order:
        g["__o"] = g[col].map({v: i for i, v in enumerate(order)})
        g = g.sort_values("__o").drop(columns="__o")
    else:
        g = g.sort_values("csat_mean")
    return g.reset_index(drop=True)


def build_db(d, ag, sla):
    db = ROOT / "data/processed/bahawalpur_coolpoint_SAMPLE.db"
    db.parent.mkdir(parents=True, exist_ok=True)
    if db.exists():
        db.unlink()
    raw_t = pd.read_csv(ROOT / "data/raw/tickets_SAMPLE.csv")
    with sqlite3.connect(db) as con:
        con.executescript((ROOT / "sql/00_schema.sql").read_text())
        raw_t.to_sql("tickets", con, if_exists="append", index=False)
        ag.to_sql("agents", con, if_exists="append", index=False)
        sla.to_sql("sla_targets", con, if_exists="append", index=False)
    return db


def regression(d):
    """OLS CSAT ~ log10(resolution hours) + reopened + junior (numpy)."""
    r = d[d.csat.notna()].copy()
    X = np.column_stack([np.ones(len(r)),
                         np.log10(r.resolution_hours.clip(lower=0.1)),
                         r.reopened.astype(float),
                         (r.tenure_months < 12).astype(float)])
    y = r.csat.values.astype(float)
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
    return dict(n=int(len(r)), intercept=round(float(beta[0]), 3),
                coef_log10_resolution_hours=round(float(beta[1]), 3),
                coef_reopened=round(float(beta[2]), 3),
                coef_junior_agent=round(float(beta[3]), 3),
                r_squared=round(float(r2), 3),
                corr_resolution_hours_csat=round(
                    float(np.corrcoef(np.log10(
                        r.resolution_hours.clip(lower=0.1)), y)[0, 1]), 3))


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    d, ag, sla = load()
    build_db(d, ag, sla)
    resolved = d[~d.is_open]
    backlog = d[d.is_open]

    tables = {
        "volume_by_channel_SAMPLE.csv": group_volume(d, "channel"),
        "volume_by_category_SAMPLE.csv": group_volume(d, "category"),
        "volume_by_priority_SAMPLE.csv": group_volume(d, "priority"),
        "sla_by_priority_SAMPLE.csv": sla_table(d, "priority"),
        "sla_by_category_SAMPLE.csv": sla_table(d, "category"),
        "csat_by_category_SAMPLE.csv": csat_table(d, "category"),
        "csat_by_tenure_SAMPLE.csv": csat_table(
            d, "tenure_band",
            ["Junior (<12m)", "Mid (12-35m)", "Senior (36m+)"]),
        "csat_by_wait_bucket_SAMPLE.csv": csat_table(
            d, "wait_bucket", WAIT_BUCKETS),
        "csat_by_channel_SAMPLE.csv": csat_table(d, "channel"),
    }
    age = (backlog.groupby("age_bucket").size()
           .reindex(AGE_BUCKETS, fill_value=0).rename("open_tickets")
           .reset_index())
    age["share_pct"] = (age.open_tickets / len(backlog) * 100).round(2)
    tables["backlog_ageing_SAMPLE.csv"] = age
    tables["backlog_by_category_SAMPLE.csv"] = (
        backlog.groupby("category").agg(
            open_tickets=("ticket_id", "count"),
            median_age_days=("age_days", lambda s: round(s.median(), 1)),
            aged_15d_plus=("age_days", lambda s: int((s > 15).sum())))
        .reset_index().sort_values("open_tickets", ascending=False)
        .reset_index(drop=True))
    tables["agent_workload_SAMPLE.csv"] = (
        d.groupby(["agent_id", "tenure_months", "tenure_band"]).agg(
            tickets=("ticket_id", "count"),
            open_tickets=("is_open", "sum"),
            resolved=("is_open", lambda s: int((~s).sum())),
            frt_sla_pct=("frt_sla_met", lambda s: _pct(s.mean())),
            csat_mean=("csat", lambda s: round(s.mean(), 2)),
            csat_responses=("csat", "count"),
            reopen_rate_pct=("reopened", lambda s: _pct(s.mean())))
        .reset_index().sort_values("tickets", ascending=False)
        .reset_index(drop=True))
    weekly = d.groupby("week_start").agg(
        tickets=("ticket_id", "count"),
        frt_sla_pct=("frt_sla_met", lambda s: _pct(s.mean())),
        median_resolution_hours=("resolution_hours",
                                 lambda s: round(s.median(), 1)),
        csat_mean=("csat", lambda s: round(s.mean(), 2)),
        csat_responses=("csat", "count")).reset_index()
    weekly["week_start"] = weekly.week_start.dt.strftime("%Y-%m-%d")
    tables["weekly_trend_SAMPLE.csv"] = weekly
    for name, df in tables.items():
        df.to_csv(OUT / name, index=False)

    # peak/quiet on full Mon-Sun weeks only (edge weeks are partial)
    full_weeks = weekly[(weekly.week_start >= "2025-07-07")
                        & (weekly.week_start <= "2026-06-22")]
    sla_pri = tables["sla_by_priority_SAMPLE.csv"]
    sla_cat = tables["sla_by_category_SAMPLE.csv"]
    wait = tables["csat_by_wait_bucket_SAMPLE.csv"]
    worst_cat = sla_cat.iloc[0]
    summary = dict(
        sample=True,
        business="Bahawalpur CoolPoint Appliances (fictional, SAMPLE)",
        period="2025-07-01 to 2026-06-30",
        snapshot="2026-06-30 23:59",
        tickets=int(len(d)),
        customers=int(d.customer_id.nunique()),
        agents=int(len(ag)),
        resolved_or_closed=int(len(resolved)),
        open_backlog=int(len(backlog)),
        open_backlog_pct=_pct(len(backlog) / len(d)),
        backlog_aged_15d_plus=int((backlog.age_days > 15).sum()),
        backlog_median_age_days=round(float(backlog.age_days.median()), 1),
        frt_sla_pct=_pct(d.frt_sla_met.mean()),
        resolution_sla_pct=_pct(resolved.res_sla_met.mean()),
        median_frt_hours=round(float(d.frt_hours.median()), 2),
        median_resolution_hours=round(
            float(resolved.resolution_hours.median()), 1),
        p90_resolution_hours=round(
            float(resolved.resolution_hours.quantile(0.9)), 1),
        csat_mean=round(float(d.csat.mean()), 3),
        csat_responses=int(d.csat.count()),
        csat_response_rate_pct=_pct(d.csat.count() / len(resolved)),
        reopen_rate_pct=_pct(resolved.reopened.mean()),
        reopened_tickets=int(resolved.reopened.sum()),
        repeat_contact_30d_pct=_pct(d.repeat_30d.mean()),
        repeat_contact_30d_tickets=int(d.repeat_30d.sum()),
        worst_sla_category=str(worst_cat.category),
        worst_sla_category_resolution_sla_pct=float(
            worst_cat.resolution_sla_pct),
        csat_fastest_wait_bucket=str(wait.iloc[0].wait_bucket),
        csat_fastest_wait_mean=float(wait.iloc[0].csat_mean),
        csat_slowest_wait_bucket=str(wait.iloc[-1].wait_bucket),
        csat_slowest_wait_mean=float(wait.iloc[-1].csat_mean),
        regression=regression(d),
        sla_by_priority={r.priority: dict(
            frt_sla_pct=float(r.frt_sla_pct),
            resolution_sla_pct=float(r.resolution_sla_pct))
            for r in sla_pri.itertuples()},
        peak_week=str(full_weeks.loc[full_weeks.tickets.idxmax(),
                                     "week_start"]),
        peak_week_tickets=int(full_weeks.tickets.max()),
        quiet_week=str(full_weeks.loc[full_weeks.tickets.idxmin(),
                                      "week_start"]),
        quiet_week_tickets=int(full_weeks.tickets.min()),
    )
    (OUT / "customer_support_summary_SAMPLE.json").write_text(
        json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
