"""P59 charts (SAMPLE): 4 matplotlib PNGs from outputs CSVs."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY, TEAL, AMBER, RED = "#24507A", "#1B9AAA", "#E8A13A", "#C0392B"
plt.rcParams.update({"figure.dpi": 150, "axes.titlesize": 11,
                     "axes.labelsize": 9, "xtick.labelsize": 8,
                     "ytick.labelsize": 8})


def _save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, bbox_inches="tight")
    plt.close(fig)
    return name


def build():
    names = []
    w = pd.read_csv(OUT / "weekly_trend_SAMPLE.csv",
                    parse_dates=["week_start"])
    fig, ax = plt.subplots(figsize=(8, 3.4))
    ax.plot(w.week_start, w.tickets, color=NAVY, lw=1.8)
    ax.fill_between(w.week_start, w.tickets, alpha=0.15, color=NAVY)
    ax.set_title("Weekly ticket volume — SAMPLE (summer AC-season peak)")
    ax.set_ylabel("Tickets / week")
    ax.grid(alpha=0.3)
    names.append(_save(fig, "weekly_volume_SAMPLE.png"))

    s = pd.read_csv(OUT / "sla_by_priority_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    x = range(len(s))
    ax.bar([i - 0.2 for i in x], s.frt_sla_pct, 0.4, label="First response",
           color=TEAL)
    ax.bar([i + 0.2 for i in x], s.resolution_sla_pct, 0.4,
           label="Resolution", color=NAVY)
    ax.axhline(90, color=RED, ls="--", lw=1, label="90% reference")
    ax.set_xticks(list(x), s.priority)
    ax.set_ylim(0, 105)
    ax.set_ylabel("SLA attainment %")
    ax.set_title("SLA attainment by priority — SAMPLE")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    names.append(_save(fig, "sla_by_priority_SAMPLE.png"))

    c = pd.read_csv(OUT / "csat_by_wait_bucket_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(c.wait_bucket, c.csat_mean, color=[TEAL, TEAL, AMBER, AMBER, RED])
    for i, v in enumerate(c.csat_mean):
        ax.text(i, v + 0.06, f"{v:.2f}", ha="center", fontsize=9)
    ax.set_ylim(0, 5.4)
    ax.set_xlabel("Resolution wait bucket")
    ax.set_ylabel("Mean CSAT (1-5)")
    ax.set_title("CSAT falls as resolution wait grows — SAMPLE")
    ax.grid(axis="y", alpha=0.3)
    names.append(_save(fig, "csat_by_wait_bucket_SAMPLE.png"))

    b = pd.read_csv(OUT / "backlog_ageing_SAMPLE.csv")
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.bar(b.age_bucket, b.open_tickets,
           color=[TEAL, TEAL, AMBER, AMBER, RED, RED])
    for i, v in enumerate(b.open_tickets):
        ax.text(i, v + 4, f"{v:,}", ha="center", fontsize=9)
    ax.set_xlabel("Backlog age at 30 Jun 2026 snapshot")
    ax.set_ylabel("Open tickets")
    ax.set_title("Open backlog ageing — SAMPLE")
    ax.grid(axis="y", alpha=0.3)
    names.append(_save(fig, "backlog_ageing_SAMPLE.png"))
    return names


if __name__ == "__main__":
    print(build())
