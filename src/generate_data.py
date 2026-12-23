"""P59 SAMPLE data generator (seed 59, deterministic).

Fictional business: Bahawalpur CoolPoint Appliances — a home-appliances
retailer/service network. Synthetic tickets Jul 2025-Jun 2026 with openly
planted patterns: Repair & Service Visit resolves slowly and breaches SLA,
CSAT falls as resolution wait grows, junior agents reopen more, summer
(AC season) volume spike, a stuck old backlog tail in Repair.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data/raw"
SEED = 59
START = pd.Timestamp("2025-07-01")
END = pd.Timestamp("2026-06-30 23:59")
SNAPSHOT = pd.Timestamp("2026-06-30 23:59")

CATEGORIES = ["Repair & Service Visit", "Warranty Claim", "Installation",
              "Billing & Payment", "Product Enquiry",
              "Complaint & Escalation", "Spare Parts", "Delivery & Returns"]
CAT_P = [0.27, 0.15, 0.13, 0.12, 0.11, 0.07, 0.07, 0.08]
# median resolution hours by category (Repair planted slow)
CAT_RES_MEDIAN = {"Repair & Service Visit": 92, "Warranty Claim": 60,
                  "Installation": 40, "Billing & Payment": 18,
                  "Product Enquiry": 6, "Complaint & Escalation": 48,
                  "Spare Parts": 72, "Delivery & Returns": 30}
CHANNELS = ["Phone", "WhatsApp", "Email", "Walk-in", "Web Form"]
CHAN_P = [0.38, 0.29, 0.13, 0.11, 0.09]
CHAN_FRT_MEDIAN = {"Phone": 0.15, "WhatsApp": 0.6, "Email": 7.0,
                   "Walk-in": 0.3, "Web Form": 5.0}  # hours
PRIORITIES = ["Critical", "High", "Medium", "Low"]
SLA = {  # priority: (first-response target h, resolution target h)
    "Critical": (0.5, 8), "High": (2, 24), "Medium": (8, 72), "Low": (24, 168)}
PRI_RES_FACTOR = {"Critical": 0.12, "High": 0.35, "Medium": 1.0, "Low": 1.6}
PRODUCTS = ["Split AC", "Refrigerator", "Washing Machine", "Deep Freezer",
            "Water Dispenser", "Microwave Oven", "LED TV", "Ceiling Fan"]


def agents():
    tenure = [4, 7, 9, 11, 16, 20, 24, 28, 33, 40, 48, 57, 66, 84]
    rows = []
    for i, t in enumerate(tenure, 1):
        band = "Junior (<12m)" if t < 12 else (
            "Mid (12-35m)" if t < 36 else "Senior (36m+)")
        rows.append(dict(agent_id=f"A-{i:02d}", tenure_months=t,
                         tenure_band=band))
    return pd.DataFrame(rows)


def generate(n=14800):
    rng = np.random.default_rng(SEED)
    RAW.mkdir(parents=True, exist_ok=True)
    ag = agents()
    # day sampling: summer AC-season spike (May-Aug), winter dip
    days = pd.date_range(START, END.normalize(), freq="D")
    month_w = {1: 0.72, 2: 0.75, 3: 0.9, 4: 1.08, 5: 1.38, 6: 1.45,
               7: 1.32, 8: 1.2, 9: 1.0, 10: 0.92, 11: 0.8, 12: 0.74}
    w = np.array([month_w[d.month] * (0.55 if d.weekday() == 6 else 1.0)
                  for d in days], float)
    w /= w.sum()
    day_idx = rng.choice(len(days), size=n, p=w)
    hour_w = np.array(
        [0.4, 0.2, 0.1, 0.1, 0.1, 0.3, 0.8, 1.6, 3, 4.5, 5, 5, 4.2, 3.6,
         3.8, 4.2, 4.4, 4.6, 4.2, 3.4, 2.6, 1.8, 1.1, 0.7])
    hour = rng.choice(24, size=n, p=hour_w / hour_w.sum())
    created = (days[day_idx] + pd.to_timedelta(hour, unit="h")
               + pd.to_timedelta(rng.integers(0, 60, n), unit="m"))
    order = np.argsort(created.values)
    created = created[order]

    cat = rng.choice(CATEGORIES, size=n, p=CAT_P)
    chan = rng.choice(CHANNELS, size=n, p=CHAN_P)
    # priority depends on category (complaints/repairs skew urgent)
    pri = np.empty(n, dtype=object)
    for c in CATEGORIES:
        m = cat == c
        p = ([0.10, 0.38, 0.38, 0.14] if c in
             ("Repair & Service Visit", "Complaint & Escalation")
             else [0.03, 0.20, 0.47, 0.30] if c != "Product Enquiry"
             else [0.01, 0.08, 0.41, 0.50])
        pri[m] = rng.choice(PRIORITIES, size=m.sum(), p=p)
    agent_idx = rng.integers(0, len(ag), n)
    tenure = ag.tenure_months.values[agent_idx]
    junior = tenure < 12
    # customers: pool with a heavy-repeater tail -> repeat contacts
    cust_pool = 8200
    cust_w = 1.0 / (1.0 + np.arange(cust_pool) / 900.0)
    cust_w /= cust_w.sum()
    cust = rng.choice(cust_pool, size=n, p=cust_w) + 1

    frt_med = np.array([CHAN_FRT_MEDIAN[c] for c in chan]) * np.where(
        pri == "Critical", 0.5, np.where(pri == "Low", 1.8, 1.0))
    frt_h = rng.lognormal(np.log(frt_med), 0.85)
    res_med = (np.array([CAT_RES_MEDIAN[c] for c in cat], float)
               * np.array([PRI_RES_FACTOR[p] for p in pri])
               * np.where(junior, 1.35, np.where(tenure >= 36, 0.85, 1.0)))
    res_h = np.maximum(rng.lognormal(np.log(res_med), 0.75), frt_h + 0.05)

    first_resp = created + pd.to_timedelta(frt_h, unit="h")
    resolved = created + pd.to_timedelta(res_h, unit="h")
    # stuck tail: 2.2% never resolve by snapshot (mostly Repair)
    stuck_p = np.where(cat == "Repair & Service Visit", 0.075, 0.02)
    stuck = (rng.random(n) < stuck_p) & (created > pd.Timestamp("2026-02-15"))
    is_open = stuck | (resolved > SNAPSHOT)
    status = np.where(is_open,
                      rng.choice(["Open", "In Progress",
                                  "Pending Customer"], size=n,
                                 p=[0.45, 0.4, 0.15]),
                      rng.choice(["Resolved", "Closed"], size=n,
                                 p=[0.35, 0.65]))
    reopen_p = 0.05 + np.where(cat == "Repair & Service Visit", 0.09, 0) \
        + np.where(junior, 0.05, 0)
    reopened = (~is_open) & (rng.random(n) < reopen_p)
    # CSAT: falls with log resolution wait, reopen penalty, junior penalty
    csat_raw = (4.55 - 0.62 * np.log10(np.maximum(res_h, 1) / 24.0)
                - 0.85 * reopened - 0.30 * junior
                + rng.normal(0, 0.55, n))
    csat = np.clip(np.round(csat_raw), 1, 5)
    responded = (~is_open) & (rng.random(n) < 0.45)

    df = pd.DataFrame(dict(
        ticket_id=[f"T-{i:05d}" for i in range(1, n + 1)],
        customer_id=[f"C-{c:05d}" for c in cust],
        created_at=created.strftime("%Y-%m-%d %H:%M"),
        channel=chan, category=cat,
        product=rng.choice(PRODUCTS, size=n),
        priority=pri,
        agent_id=ag.agent_id.values[agent_idx],
        first_response_at=first_resp.strftime("%Y-%m-%d %H:%M"),
        resolved_at=[("" if o else t.strftime("%Y-%m-%d %H:%M"))
                     for o, t in zip(is_open, resolved)],
        status=status,
        reopened=reopened.astype(int),
        csat=[(int(c) if r else "") for c, r in zip(csat, responded)],
    ))
    df.to_csv(RAW / "tickets_SAMPLE.csv", index=False)
    ag.to_csv(RAW / "agents_SAMPLE.csv", index=False)
    pd.DataFrame([dict(priority=p, frt_target_hours=v[0],
                       resolution_target_hours=v[1])
                  for p, v in SLA.items()]).to_csv(
        RAW / "sla_targets_SAMPLE.csv", index=False)
    return f"{len(df):,} SAMPLE tickets, {len(ag)} agents (seed {SEED})"


if __name__ == "__main__":
    print(generate())
