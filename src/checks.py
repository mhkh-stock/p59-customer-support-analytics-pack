"""P59 verification suite (SAMPLE). Independent paths:
1. plain dict-loop recomputation from raw CSV (no pandas grouping);
2. SQL files executed against the SQLite DB;
3. group CSVs reconciled to totals, row by row / cell by cell;
4. hand-computed variant inputs through metrics helpers;
5. workbook formulas, PDF/charts, docs-vs-summary, LICENSE, DQ rules.
"""
import csv
import json
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median

import pandas as pd
from openpyxl import load_workbook

import metrics

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
RESULTS = []
OPEN = {"Open", "In Progress", "Pending Customer"}
SNAP = datetime(2026, 6, 30, 23, 59)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), str(detail)))


def close(a, b, tol=0.011):
    return abs(float(a) - float(b)) <= tol


def dict_loop():
    sla = {}
    with open(ROOT / "data/raw/sla_targets_SAMPLE.csv") as f:
        for r in csv.DictReader(f):
            sla[r["priority"]] = (float(r["frt_target_hours"]),
                                  float(r["resolution_target_hours"]))
    agents = {}
    with open(ROOT / "data/raw/agents_SAMPLE.csv") as f:
        for r in csv.DictReader(f):
            agents[r["agent_id"]] = r
    tot = defaultdict(float)
    by = {k: defaultdict(lambda: defaultdict(float)) for k in
          ("channel", "category", "priority", "tenure_band", "wait_bucket",
           "age_bucket", "agent_id")}
    res_hours, frt_hours, ages = [], [], []
    cust_times = defaultdict(list)
    rows = list(csv.DictReader(
        open(ROOT / "data/raw/tickets_SAMPLE.csv")))
    for r in rows:
        created = datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M")
        cust_times[r["customer_id"]].append(created)
    repeat = 0
    for times in cust_times.values():
        times.sort()
        for prev, cur in zip(times, times[1:]):
            if (cur - prev).total_seconds() <= 30 * 86400:
                repeat += 1
    for r in rows:
        created = datetime.strptime(r["created_at"], "%Y-%m-%d %H:%M")
        frt = (datetime.strptime(r["first_response_at"], "%Y-%m-%d %H:%M")
               - created).total_seconds() / 3600
        is_open = r["status"] in OPEN
        res = None
        if r["resolved_at"]:
            res = (datetime.strptime(r["resolved_at"], "%Y-%m-%d %H:%M")
                   - created).total_seconds() / 3600
        ft, rt = sla[r["priority"]]
        csat = float(r["csat"]) if r["csat"] else None
        vals = dict(tickets=1, open_tickets=int(is_open),
                    resolved=int(not is_open),
                    frt_met=int(frt <= ft),
                    res_met=int(res is not None and res <= rt),
                    reopened=int(r["reopened"]),
                    csat_sum=csat or 0, csat_n=int(csat is not None))
        for k, v in vals.items():
            tot[k] += v
        frt_hours.append(frt)
        if res is not None:
            res_hours.append(res)
        keys = dict(channel=r["channel"], category=r["category"],
                    priority=r["priority"],
                    tenure_band=agents[r["agent_id"]]["tenure_band"],
                    agent_id=r["agent_id"],
                    wait_bucket=metrics.wait_bucket(res),
                    age_bucket=(metrics.age_bucket(
                        (SNAP - created).total_seconds() / 86400)
                        if is_open else None))
        if is_open:
            ages.append((SNAP - created).total_seconds() / 86400)
        for dim, key in keys.items():
            if key is None:
                continue
            for k, v in vals.items():
                by[dim][key][k] += v
    tot["repeat_30d"] = repeat
    tot["median_frt"] = median(frt_hours)
    tot["median_res"] = median(res_hours)
    tot["median_age"] = median(ages)
    tot["aged_15"] = sum(1 for a in ages if a > 15)
    return tot, by


def run_checks():
    RESULTS.clear()
    s = json.loads((OUT / "customer_support_summary_SAMPLE.json").read_text())
    tot, by = dict_loop()

    # 1. headlines vs dict-loop
    check("tickets", tot["tickets"] == s["tickets"])
    check("resolved", tot["resolved"] == s["resolved_or_closed"])
    check("backlog", tot["open_tickets"] == s["open_backlog"])
    check("frt_sla_pct", close(tot["frt_met"] / tot["tickets"] * 100,
                               s["frt_sla_pct"]))
    check("resolution_sla_pct",
          close(tot["res_met"] / tot["resolved"] * 100,
                s["resolution_sla_pct"]))
    check("csat_mean", close(tot["csat_sum"] / tot["csat_n"],
                             s["csat_mean"], 0.0011))
    check("csat_responses", tot["csat_n"] == s["csat_responses"])
    check("reopen_rate", close(tot["reopened"] / tot["resolved"] * 100,
                               s["reopen_rate_pct"]))
    check("repeat_30d", tot["repeat_30d"] == s["repeat_contact_30d_tickets"])
    check("median_frt", close(tot["median_frt"], s["median_frt_hours"]))
    check("median_resolution", close(tot["median_res"],
                                     s["median_resolution_hours"], 0.06))
    check("backlog_median_age", close(tot["median_age"],
                                      s["backlog_median_age_days"], 0.06))
    check("backlog_aged_15", tot["aged_15"] == s["backlog_aged_15d_plus"])

    # 2. group CSVs cell-by-cell vs dict-loop
    def group_checks(fname, dim, keycol):
        df = pd.read_csv(OUT / fname)
        check(f"{fname} rows", len(df) == len(by[dim]),
              f"{len(df)} vs {len(by[dim])}")
        check(f"{fname} tickets sum", df.tickets.sum() == s["tickets"]
              if "tickets" in df else True)
        for row in df.itertuples(index=False):
            g = by[dim][getattr(row, keycol)]
            check(f"{dim}:{getattr(row, keycol)} tickets",
                  row.tickets == g["tickets"])
            if hasattr(row, "open_tickets"):
                check(f"{dim}:{getattr(row, keycol)} open",
                      row.open_tickets == g["open_tickets"])
            if hasattr(row, "frt_sla_pct"):
                check(f"{dim}:{getattr(row, keycol)} frt_sla",
                      close(row.frt_sla_pct,
                            g["frt_met"] / g["tickets"] * 100))
            if hasattr(row, "resolution_sla_pct") and \
                    pd.notna(row.resolution_sla_pct):
                check(f"{dim}:{getattr(row, keycol)} res_sla",
                      close(row.resolution_sla_pct,
                            g["res_met"] / g["resolved"] * 100))
            if hasattr(row, "csat_mean") and pd.notna(row.csat_mean) \
                    and g["csat_n"]:
                check(f"{dim}:{getattr(row, keycol)} csat",
                      close(row.csat_mean, g["csat_sum"] / g["csat_n"],
                            0.011))
    group_checks("volume_by_channel_SAMPLE.csv", "channel", "channel")
    group_checks("volume_by_category_SAMPLE.csv", "category", "category")
    group_checks("volume_by_priority_SAMPLE.csv", "priority", "priority")
    group_checks("sla_by_priority_SAMPLE.csv", "priority", "priority")
    group_checks("sla_by_category_SAMPLE.csv", "category", "category")

    for fname, dim, keycol in [
            ("csat_by_category_SAMPLE.csv", "category", "category"),
            ("csat_by_tenure_SAMPLE.csv", "tenure_band", "tenure_band"),
            ("csat_by_wait_bucket_SAMPLE.csv", "wait_bucket", "wait_bucket"),
            ("csat_by_channel_SAMPLE.csv", "channel", "channel")]:
        df = pd.read_csv(OUT / fname)
        check(f"{fname} responses sum",
              df.responses.sum() == s["csat_responses"])
        for row in df.itertuples(index=False):
            g = by[dim][getattr(row, keycol)]
            check(f"{fname}:{getattr(row, keycol)} n",
                  row.responses == g["csat_n"])
            check(f"{fname}:{getattr(row, keycol)} mean",
                  close(row.csat_mean, g["csat_sum"] / g["csat_n"], 0.0011))

    age = pd.read_csv(OUT / "backlog_ageing_SAMPLE.csv")
    check("backlog ageing sum", age.open_tickets.sum() == s["open_backlog"])
    for row in age.itertuples(index=False):
        check(f"age {row.age_bucket}",
              row.open_tickets == by["age_bucket"][row.age_bucket]
              ["open_tickets"])
    agents = pd.read_csv(OUT / "agent_workload_SAMPLE.csv")
    check("agent tickets sum", agents.tickets.sum() == s["tickets"])
    check("agent count", len(agents) == s["agents"])
    for row in agents.itertuples(index=False):
        g = by["agent_id"][row.agent_id]
        check(f"agent {row.agent_id} tickets", row.tickets == g["tickets"])
        check(f"agent {row.agent_id} open",
              row.open_tickets == g["open_tickets"])
        check(f"agent {row.agent_id} csat_n",
              row.csat_responses == g["csat_n"])
    weekly = pd.read_csv(OUT / "weekly_trend_SAMPLE.csv")
    check("weekly tickets sum", weekly.tickets.sum() == s["tickets"])
    check("weekly csat responses sum",
          weekly.csat_responses.sum() == s["csat_responses"])
    check("peak week", weekly.tickets.max() == s["peak_week_tickets"])

    # 3. SQL files against the DB
    db = ROOT / "data/processed/bahawalpur_coolpoint_SAMPLE.db"
    check("db exists", db.exists())
    with sqlite3.connect(db) as con:
        n = con.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
        check("sql ticket count", n == s["tickets"])
        frt = con.execute(
            "SELECT ROUND(100.0*AVG(frt_hours<=frt_target_hours),2) "
            "FROM enriched").fetchone()[0]
        check("sql frt sla", close(frt, s["frt_sla_pct"]))
        res = con.execute(
            "SELECT ROUND(100.0*AVG(resolution_hours<="
            "resolution_target_hours),2) FROM enriched WHERE is_open=0"
        ).fetchone()[0]
        check("sql resolution sla", close(res, s["resolution_sla_pct"]))
        for fname in ("01_volume.sql", "02_sla.sql", "03_csat_backlog.sql",
                      "04_weekly_agents.sql"):
            sql = (ROOT / "sql" / fname).read_text()
            stmts = [x for x in sql.split(";") if "SELECT" in x.upper()]
            for i, stmt in enumerate(stmts):
                rows = con.execute(stmt).fetchall()
                check(f"sql {fname} stmt{i} rows", len(rows) > 0)
        # weekly SQL total matches
        rows = con.execute(
            [x for x in (ROOT / "sql/04_weekly_agents.sql").read_text()
             .split(";") if "SELECT" in x.upper()][0]).fetchall()
        check("sql weekly sum", sum(r[1] for r in rows) == s["tickets"])

    # 4. hand-computed variants
    check("sla_met at target", metrics.sla_met(8, 8) is True)
    check("sla_met just over", metrics.sla_met(8.01, 8) is False)
    check("sla_met missing", metrics.sla_met(None, 8) is None)
    check("sla_met nan", metrics.sla_met(float("nan"), 8) is None)
    for hours, want in [(0, "<=4h"), (4, "<=4h"), (4.01, "4-24h"),
                        (24, "4-24h"), (72, "1-3d"), (168, "3-7d"),
                        (168.01, ">7d")]:
        check(f"wait_bucket {hours}", metrics.wait_bucket(hours) == want)
    check("wait_bucket None", metrics.wait_bucket(None) is None)
    for days, want in [(0, "0-1d"), (1, "0-1d"), (3, "2-3d"), (7, "4-7d"),
                       (14, "8-14d"), (30, "15-30d"), (30.01, "31d+")]:
        check(f"age_bucket {days}", metrics.age_bucket(days) == want)
    # planted patterns actually present
    check("planted: worst category is Repair",
          s["worst_sla_category"] == "Repair & Service Visit")
    check("planted: CSAT drops with wait",
          s["csat_fastest_wait_mean"] > s["csat_slowest_wait_mean"] + 0.5)
    check("planted: regression wait coef negative",
          s["regression"]["coef_log10_resolution_hours"] < 0)
    check("planted: reopen coef negative",
          s["regression"]["coef_reopened"] < 0)
    check("planted: summer peak > winter quiet",
          s["peak_week_tickets"] > 1.4 * s["quiet_week_tickets"])

    # 5. workbook / PDF / charts / docs / license / DQ
    wb = load_workbook(OUT / "customer_support_workbook_SAMPLE.xlsx")
    check("workbook sheets", len(wb.sheetnames) >= 10, wb.sheetnames)
    ws = wb["Dashboard"]
    formulas = [c.value for row in ws.iter_rows() for c in row
                if isinstance(c.value, str) and c.value.startswith("=")]
    check("workbook live formulas >=5", len(formulas) >= 5, formulas)
    check("workbook no post-2007 functions",
          not any(any(f in x.upper() for f in
                      ("AGGREGATE", "MINIFS", "MAXIFS", "XLOOKUP"))
                  for x in formulas))
    check("dashboard tickets value", ws["B4"].value == s["tickets"])
    check("dashboard backlog formula", ws["B6"].value == "=B4-B5")
    pdf = OUT / "customer_support_report_SAMPLE.pdf"
    check("pdf exists >20KB", pdf.exists() and pdf.stat().st_size > 20000)
    check("pdf header", pdf.read_bytes()[:4] == b"%PDF")
    for png in ("weekly_volume_SAMPLE.png", "sla_by_priority_SAMPLE.png",
                "csat_by_wait_bucket_SAMPLE.png",
                "backlog_ageing_SAMPLE.png"):
        p = OUT / png
        check(f"chart {png}", p.exists() and p.stat().st_size > 5000)
    dq = pd.read_csv(OUT / "data_quality_SAMPLE.csv")
    check("dq rules >=18", len(dq) >= 18)
    check("dq all pass", bool(dq.passed.all()))
    lic = (ROOT / "LICENSE").read_bytes()
    check("LICENSE 270 bytes", len(lic) == 270)
    check("LICENSE all rights reserved", b"All Rights Reserved" in lic)
    for doc in ("README.md", "DOCUMENTATION.md", "PACKAGE-NOTE.md",
                "docs/data_dictionary.md", "docs/method.md",
                "data/README.md"):
        text = (ROOT / doc).read_text()
        check(f"{doc} mentions SAMPLE", "SAMPLE" in text)
    readme = (ROOT / "README.md").read_text()
    check("README tickets number", f"{s['tickets']:,}" in readme)
    check("README resolution SLA number",
          f"{s['resolution_sla_pct']:.2f}" in readme)
    check("README CSAT number", f"{s['csat_mean']:.2f}" in readme)
    if "verification_checks" in s:
        check("summary check count recorded",
              s["verification_checks"] == len(RESULTS) + 1,
              f"{s['verification_checks']} vs {len(RESULTS) + 1}")
    passed = sum(1 for _, ok, _ in RESULTS if ok)
    failures = [f"{n} {d}" for n, ok, d in RESULTS if not ok]
    return passed, len(RESULTS), failures


if __name__ == "__main__":
    p, t, f = run_checks()
    for x in f:
        print("FAIL:", x)
    print(f"{'ALL CHECKS PASSED' if not f else 'FAILURES'}: "
          f"{p}/{t} checks")
    raise SystemExit(1 if f else 0)
