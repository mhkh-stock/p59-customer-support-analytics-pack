"""P59 live-formula workbook (SAMPLE). Derived cells are Excel formulas
(SUM/IF/ROUND only — no post-2007 functions), inputs are values."""
import json
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
HDR = PatternFill("solid", fgColor="24507A")
HFONT = Font(bold=True, color="FFFFFF")
BOLD = Font(bold=True)


def _sheet(wb, title, df):
    ws = wb.create_sheet(title)
    for j, col in enumerate(df.columns, 1):
        c = ws.cell(row=1, column=j, value=str(col))
        c.fill, c.font = HDR, HFONT
        ws.column_dimensions[get_column_letter(j)].width = max(
            14, min(34, len(str(col)) + 4))
    for i, row in enumerate(df.itertuples(index=False), 2):
        for j, v in enumerate(row, 1):
            ws.cell(row=i, column=j, value=v)
    ws.freeze_panes = "A2"
    return ws


def build():
    s = json.loads((OUT / "customer_support_summary_SAMPLE.json").read_text())
    wb = Workbook()
    ws = wb.active
    ws.title = "Dashboard"
    ws.column_dimensions["A"].width = 48
    ws.column_dimensions["B"].width = 22
    ws["A1"] = "P59 Customer Support Analytics — SAMPLE"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A2"] = ("Bahawalpur CoolPoint Appliances (fictional), "
                "Jul 2025–Jun 2026 — synthetic data, not real client work")
    rows = [
        ("Tickets (input)", s["tickets"]),
        ("Resolved / closed (input)", s["resolved_or_closed"]),
        ("Open backlog = tickets − resolved (formula)", "=B4-B5"),
        ("Open backlog % (formula)", "=ROUND(B6/B4*100,2)"),
        ("First-response SLA % (input)", s["frt_sla_pct"]),
        ("Resolution SLA % of resolved (input)", s["resolution_sla_pct"]),
        ("Resolution breaches ≈ resolved × (1−SLA) (formula)",
         "=ROUND(B5*(1-B9/100),0)"),
        ("Median first-response hours (input)", s["median_frt_hours"]),
        ("Median resolution hours (input)", s["median_resolution_hours"]),
        ("CSAT mean 1–5 (input)", s["csat_mean"]),
        ("CSAT responses (input)", s["csat_responses"]),
        ("CSAT response rate % (formula)", "=ROUND(B14/B5*100,2)"),
        ("Reopen rate % (input)", s["reopen_rate_pct"]),
        ("Repeat-contact (30d) % (input)", s["repeat_contact_30d_pct"]),
        ("Backlog aged 15d+ (input)", s["backlog_aged_15d_plus"]),
        ("Backlog 15d+ share of backlog % (formula)",
         "=ROUND(B18/B6*100,2)"),
        ("Worst-SLA category (input)", s["worst_sla_category"]),
        ("Its resolution SLA % (input)",
         s["worst_sla_category_resolution_sla_pct"]),
        ("Verification checks passed (input)",
         s.get("verification_checks", "see run_all")),
    ]
    r = 4
    for label, val in rows:
        ws.cell(row=r, column=1, value=label)
        c = ws.cell(row=r, column=2, value=val)
        if isinstance(val, str) and val.startswith("="):
            c.font = BOLD
        r += 1
    ws.cell(row=r + 1, column=1,
            value="Bold cells are live Excel formulas. Definitions: "
                  "docs/method.md. SAMPLE data throughout.")
    for title, fname in [
            ("SLA by priority", "sla_by_priority_SAMPLE.csv"),
            ("SLA by category", "sla_by_category_SAMPLE.csv"),
            ("Volume by channel", "volume_by_channel_SAMPLE.csv"),
            ("Volume by category", "volume_by_category_SAMPLE.csv"),
            ("CSAT by wait", "csat_by_wait_bucket_SAMPLE.csv"),
            ("CSAT by tenure", "csat_by_tenure_SAMPLE.csv"),
            ("Backlog ageing", "backlog_ageing_SAMPLE.csv"),
            ("Agent workload", "agent_workload_SAMPLE.csv"),
            ("Weekly trend", "weekly_trend_SAMPLE.csv")]:
        _sheet(wb, title, pd.read_csv(OUT / fname))
    ws2 = wb.create_sheet("Notes & definitions")
    ws2.column_dimensions["A"].width = 110
    notes = [
        "SAMPLE: Bahawalpur CoolPoint Appliances is fictional; synthetic "
        "tickets (seed 59), planted patterns stated in README.md.",
        "Resolution SLA is scored on resolved/closed tickets only; open "
        "tickets are backlog, never counted as met or breached.",
        "CSAT is the mean of 1–5 survey responses; response rate is on "
        "the Dashboard — non-response bias is a stated limitation.",
        "Backlog ageing is at the 30 Jun 2026 23:59 snapshot.",
        "Repeat-contact = same customer with an earlier ticket within "
        "the prior 30 days.",
        "Full definitions: docs/method.md; columns: "
        "docs/data_dictionary.md.",
    ]
    for i, n in enumerate(notes, 1):
        ws2.cell(row=i, column=1, value=n)
    path = OUT / "customer_support_workbook_SAMPLE.xlsx"
    wb.save(path)
    return path


if __name__ == "__main__":
    print(build().name)
