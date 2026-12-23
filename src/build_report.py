"""P59 PDF report (SAMPLE) via reportlab."""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, Paragraph, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
NAVY = colors.HexColor("#24507A")


def _table(df, widths=None):
    data = [[str(c) for c in df.columns]] + [
        [str(v) for v in row] for row in df.itertuples(index=False)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B9C6D4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EEF3F8")]),
    ]))
    return t


def build():
    s = json.loads((OUT / "customer_support_summary_SAMPLE.json").read_text())
    reg = s["regression"]
    ss = getSampleStyleSheet()
    story = [
        Paragraph("Customer Support Analytics Pack — SAMPLE",
                  ss["Title"]),
        Paragraph(
            "Bahawalpur CoolPoint Appliances (fictional home-appliances "
            "business) · Jul 2025–Jun 2026 · synthetic tickets (seed 59), "
            "planted patterns stated openly. Never real client work.",
            ss["Normal"]),
        Spacer(1, 4 * mm),
        Paragraph("Headlines (computed from the SAMPLE data)", ss["Heading2"]),
        Paragraph(
            f"{s['tickets']:,} tickets from {s['customers']:,} customers, "
            f"{s['agents']} agents. First-response SLA "
            f"<b>{s['frt_sla_pct']:.2f}%</b> (median "
            f"{s['median_frt_hours']:.2f}h); resolution SLA "
            f"<b>{s['resolution_sla_pct']:.2f}%</b> of "
            f"{s['resolved_or_closed']:,} resolved/closed (median "
            f"{s['median_resolution_hours']:.1f}h, p90 "
            f"{s['p90_resolution_hours']:.1f}h). Worst category: "
            f"<b>{s['worst_sla_category']}</b> at "
            f"{s['worst_sla_category_resolution_sla_pct']:.2f}% resolution "
            f"SLA. CSAT <b>{s['csat_mean']:.2f}/5</b> from "
            f"{s['csat_responses']:,} responses "
            f"({s['csat_response_rate_pct']:.2f}% of resolved); CSAT falls "
            f"from {s['csat_fastest_wait_mean']:.2f} (wait "
            f"{s['csat_fastest_wait_bucket']}) to "
            f"{s['csat_slowest_wait_mean']:.2f} (wait "
            f"{s['csat_slowest_wait_bucket']}). Open backlog "
            f"<b>{s['open_backlog']:,}</b> ({s['open_backlog_pct']:.2f}%), "
            f"{s['backlog_aged_15d_plus']:,} aged 15d+ (median age "
            f"{s['backlog_median_age_days']:.1f}d). Reopen rate "
            f"{s['reopen_rate_pct']:.2f}%; repeat contact within 30 days "
            f"{s['repeat_contact_30d_pct']:.2f}% of tickets. Peak week "
            f"{s['peak_week']} ({s['peak_week_tickets']:,} tickets) vs "
            f"quiet week {s['quiet_week']} ({s['quiet_week_tickets']:,}).",
            ss["Normal"]),
        Spacer(1, 3 * mm),
        Paragraph(
            f"CSAT drivers (OLS, n={reg['n']:,}, honestly scoped): CSAT ~ "
            f"log10(resolution hours) coef {reg['coef_log10_resolution_hours']}"
            f" per 10x wait, reopened {reg['coef_reopened']}, junior agent "
            f"{reg['coef_junior_agent']}; R²={reg['r_squared']}, correlation "
            f"(log wait, CSAT) {reg['corr_resolution_hours_csat']}. "
            "Association on synthetic data — not a causal claim; a real "
            "engagement would control for category/priority mix and "
            "survey non-response.", ss["Normal"]),
        Spacer(1, 4 * mm),
        Paragraph("SLA by priority — SAMPLE", ss["Heading2"]),
        _table(pd.read_csv(OUT / "sla_by_priority_SAMPLE.csv")),
        Spacer(1, 4 * mm),
        Paragraph("SLA by category (worst first) — SAMPLE", ss["Heading2"]),
        _table(pd.read_csv(OUT / "sla_by_category_SAMPLE.csv")),
        Spacer(1, 4 * mm),
        Image(str(OUT / "weekly_volume_SAMPLE.png"), 170 * mm, 72 * mm),
        Image(str(OUT / "sla_by_priority_SAMPLE.png"), 150 * mm, 77 * mm),
        Image(str(OUT / "csat_by_wait_bucket_SAMPLE.png"),
              150 * mm, 77 * mm),
        Image(str(OUT / "backlog_ageing_SAMPLE.png"), 150 * mm, 77 * mm),
        Spacer(1, 4 * mm),
        Paragraph("Method & honesty", ss["Heading2"]),
        Paragraph(
            "Resolution SLA scored on resolved/closed only; open tickets "
            "are backlog at the 30 Jun 2026 snapshot, never silently met "
            "or breached. Every headline is recomputed three ways — "
            "pandas, the SQL in sql/ against SQLite, and a plain dict-loop "
            "in src/checks.py — plus hand-computed variant inputs. "
            "Verification checks: "
            f"{s.get('verification_checks', 'see run_all output')}. "
            "SAMPLE synthetic data throughout; finding "
            "the planted patterns proves the method detects them, not "
            "that any real business has them.", ss["Normal"]),
    ]
    path = OUT / "customer_support_report_SAMPLE.pdf"
    SimpleDocTemplate(str(path), pagesize=A4,
                      title="P59 Customer Support Analytics — SAMPLE",
                      author="Muhammad Hashir").build(story)
    return path


if __name__ == "__main__":
    print(build().name)
