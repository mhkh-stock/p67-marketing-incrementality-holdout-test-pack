"""Independent verification (P67 SAMPLE).

Headlines recomputed three ways: pandas outputs (summary JSON),
SQL in sql/ against the SQLite DB, and a plain dict-loop over the
raw CSVs here. Plus hand-computed variant inputs, workbook formula
checks, and docs numbers machine-checked against the summary.
"""
import csv
import json
import math
import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl import load_workbook

import incrementality_model as model
import metrics

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
TOL = 0.01


def _close(a, b, tol=TOL):
    return abs(float(a) - float(b)) <= tol


def run_checks():
    failures = []
    total = 0

    def check(name, ok):
        nonlocal total
        total += 1
        if not ok:
            failures.append(name)

    s = json.loads((OUT / "incrementality_summary_SAMPLE.json").read_text())
    h = s["headline"]
    master, raw, clean, quarantine = metrics.load()

    # --- dict-loop recomputation from raw CSVs ---
    known = {}
    with open(ROOT / "data/raw/geo_master_SAMPLE.csv") as f:
        for r in csv.DictReader(f):
            known[r["geo_id"]] = r
    cells, seen, qcount = {}, set(), {}
    spend = {"treatment": 0.0, "holdout": 0.0}
    pair_cells, pair_spend = {}, {}
    for r in raw.to_dict("records"):
        key = (r["geo_id"], r["week_start"])
        if r["geo_id"] not in known:
            reason = "unknown_geo"
        elif r["week_start"] not in metrics.VALID_WEEKS:
            reason = "invalid_week"
        elif pd.notna(r["revenue_pkr"]) and r["revenue_pkr"] < 0:
            reason = "negative_revenue"
        elif pd.isna(r["revenue_pkr"]):
            reason = "missing_revenue"
        elif key in seen:
            reason = "duplicate_geo_week"
        else:
            reason = None
            seen.add(key)
        if reason:
            qcount[reason] = qcount.get(reason, 0) + 1
            continue
        ck = (r["assignment"], r["period"])
        tot, cnt = cells.get(ck, (0.0, 0))
        cells[ck] = (tot + r["revenue_pkr"], cnt + 1)
        pid = int(known[r["geo_id"]]["pair_id"])
        pk = (pid, r["assignment"], r["period"])
        tot, cnt = pair_cells.get(pk, (0.0, 0))
        pair_cells[pk] = (tot + r["revenue_pkr"], cnt + 1)
        if r["period"] == "test":
            spend[r["assignment"]] += r["ad_spend_pkr"]
            if r["assignment"] == "treatment":
                pair_spend[pid] = pair_spend.get(pid, 0.0) + r["ad_spend_pkr"]
    mean = {k: t / c for k, (t, c) in cells.items()}
    did = ((mean[("treatment", "test")] - mean[("treatment", "pre")])
           - (mean[("holdout", "test")] - mean[("holdout", "pre")]))
    cf = mean[("treatment", "pre")] + (mean[("holdout", "test")]
                                       - mean[("holdout", "pre")])
    check("dict-loop DiD matches summary", _close(did, h["did_per_geo_week"]))
    check("dict-loop counterfactual matches", _close(cf, h["counterfactual_per_geo_week"]))
    check("dict-loop lift matches", _close(100 * did / cf, h["lift_pct"], 1e-6))
    check("dict-loop treatment spend matches",
          _close(spend["treatment"], h["treatment_spend_pkr"]))
    check("dict-loop holdout spend matches",
          _close(spend["holdout"], s["contamination"]["holdout_spend_pkr"]))
    check("dict-loop incremental revenue matches",
          _close(did * 60, h["incremental_revenue_pkr"], 1.0))
    check("dict-loop iROAS matches",
          _close(did * 60 / spend["treatment"], h["iroas"], 1e-6))
    check("dict-loop quarantine counts match summary",
          qcount == s["quarantine_by_reason"])
    check("raw = clean + quarantine (dict-loop)",
          len(raw) == len(seen) + sum(qcount.values()))

    # --- SQL recomputation ---
    con = sqlite3.connect(ROOT / "data/processed/okara_SAMPLE.db")
    con.row_factory = sqlite3.Row
    row = con.execute((ROOT / "sql/01_did_headlines.sql").read_text()).fetchone()
    check("sql DiD matches summary", _close(row["did_per_geo_week"], h["did_per_geo_week"]))
    check("sql counterfactual matches",
          _close(row["counterfactual_per_geo_week"], h["counterfactual_per_geo_week"]))
    check("sql treatment spend matches",
          _close(row["treatment_spend"], h["treatment_spend_pkr"]))
    check("sql holdout spend matches",
          _close(row["holdout_spend"], s["contamination"]["holdout_spend_pkr"]))
    check("sql placebo matches",
          _close(row["placebo_did_per_geo_week"], s["placebo"]["did_per_geo_week"]))
    check("sql clean rows = 280", row["clean_rows"] == 280 == s["clean_rows"])
    check("sql holdout impressions match",
          row["holdout_impressions"] == s["contamination"]["holdout_impressions"])
    check("sql spillover orders match",
          row["spillover_orders"] == s["contamination"]["spillover_orders"])
    sql_pairs = con.execute((ROOT / "sql/02_pair_channel.sql").read_text()).fetchall()
    check("sql pair rows = 10", len(sql_pairs) == 10)
    pairs = pd.read_csv(OUT / "pair_results_SAMPLE.csv")
    for sp in sql_pairs:
        pr = pairs[pairs.pair_id == sp["pair_id"]].iloc[0]
        check(f"sql pair {sp['pair_id']} DiD matches csv",
              _close(sp["did_per_geo_week"], pr.did_per_geo_week_pkr))
        check(f"sql pair {sp['pair_id']} spend matches csv",
              _close(sp["treatment_spend"], pr.treatment_spend_pkr))
        # dict-loop pair DiD too
        m = {(a, p): pair_cells[(sp["pair_id"], a, p)][0]
             / pair_cells[(sp["pair_id"], a, p)][1]
             for a in ("treatment", "holdout") for p in ("pre", "test")}
        d_did = ((m[("treatment", "test")] - m[("treatment", "pre")])
                 - (m[("holdout", "test")] - m[("holdout", "pre")]))
        check(f"dict-loop pair {sp['pair_id']} DiD matches csv",
              _close(d_did, pr.did_per_geo_week_pkr))
        check(f"pair {sp['pair_id']} iROAS arithmetic",
              _close(pr.incremental_revenue_pkr / pr.treatment_spend_pkr,
                     pr.iroas, 1e-9))
        check(f"pair {sp['pair_id']} profit arithmetic",
              _close(pr.incremental_revenue_pkr * 0.32
                     - pr.treatment_spend_pkr,
                     pr.incremental_profit_pkr, 0.01))
    sql_q = {r["quarantine_reason"]: r["n"] for r in
             con.execute((ROOT / "sql/03_quarantine.sql").read_text())}
    check("sql quarantine matches summary", sql_q == s["quarantine_by_reason"])
    con.close()

    # --- pandas outputs internal consistency ---
    channels = pd.read_csv(OUT / "channel_results_SAMPLE.csv")
    check("channel spend sums to headline spend",
          _close(channels.treatment_spend_pkr.sum(), h["treatment_spend_pkr"], 0.1))
    check("channel incremental revenue sums to pair total",
          _close(channels.incremental_revenue_pkr.sum(),
                 pairs.incremental_revenue_pkr.sum(), 1.0))
    check("pair incremental revenue sums to headline",
          _close(pairs.incremental_revenue_pkr.sum(),
                 h["incremental_revenue_pkr"], 1.0))
    for _, r in channels.iterrows():
        check(f"channel {r.channel} iROAS arithmetic",
              _close(r.incremental_revenue_pkr / r.treatment_spend_pkr,
                     r.iroas, 1e-9))
    est = pd.read_csv(OUT / "estimator_comparison_SAMPLE.csv")
    check("estimator table has 6 rows incl placebo",
          len(est) == 6 and est.estimator.str.contains("Placebo").any())
    check("headline estimator row matches summary",
          _close(est.iloc[0].lift_pct, h["lift_pct"], 1e-9))
    weights = pd.read_csv(OUT / "synthetic_control_weights_SAMPLE.csv")
    check("synthetic weights sum to 1", _close(weights.weight.sum(), 1.0, 1e-6))
    check("synthetic weights non-negative", (weights.weight >= -1e-9).all())
    check("contaminated pairs are 4 and 9",
          s["contamination"]["contaminated_pairs"] == [4, 9])
    check("sensitivity lift above headline (contamination bias down)",
          s["sensitivity_excl_contaminated"]["lift_pct"] > h["lift_pct"])
    check("placebo lift smaller than headline lift in abs",
          abs(s["placebo"]["lift_pct"]) < abs(h["lift_pct"]))
    check("CI contains headline incremental revenue",
          s["incremental_revenue_ci95_pkr"][0] <= h["incremental_revenue_pkr"]
          <= s["incremental_revenue_ci95_pkr"][1])
    check("MDE below observed DiD (design was powered for it)",
          s["power"]["mde_per_geo_week_pkr"] < h["did_per_geo_week"])
    check("approx power at observed above 80%",
          s["power"]["approx_power_at_observed"] > 0.80)
    dq = pd.read_csv(OUT / "data_quality_SAMPLE.csv")
    check("data quality all PASS", (dq.status == "PASS").all() and len(dq) >= 15)
    for name in ["weekly_treatment_vs_holdout_SAMPLE.png",
                 "pair_lift_by_channel_SAMPLE.png",
                 "channel_iroas_breakeven_SAMPLE.png",
                 "estimator_comparison_SAMPLE.png",
                 "incrementality_report_SAMPLE.pdf",
                 "incrementality_workbook_SAMPLE.xlsx"]:
        p = OUT / name
        check(f"output exists and non-trivial: {name}",
              p.exists() and p.stat().st_size > 5000)
    check("LICENSE is canonical 270 bytes",
          (ROOT / "LICENSE").stat().st_size == 270)

    # --- hand-computed variant inputs ---
    d, c, l = model.did_levels(100, 130, 90, 100)
    check("hand DiD levels: did=20 cf=110 lift=18.1818",
          d == 20 and c == 110 and _close(l, 100 * 20 / 110, 1e-9))
    check("hand DiD zero counterfactual guarded",
          model.did_levels(0, 10, 5, 5) == (10, 0, 0.0))
    check("hand ratio DiD: (130/100)/(100/90)-1 = 17%",
          _close(model.did_ratio_pct(100, 130, 90, 100), 17.0, 1e-9))
    check("hand ratio DiD zero denominator guarded",
          model.did_ratio_pct(0, 1, 1, 1) == 0.0)
    check("hand iROAS 500/125=4, zero spend guarded",
          model.iroas(500, 125) == 4.0 and model.iroas(500, 0) == 0.0)
    check("hand profit 1000*.32-200=120",
          _close(model.incremental_profit(1000, 200), 120.0, 1e-9))
    check("hand breakeven iROAS 1/.32=3.125",
          _close(model.breakeven_iroas(), 3.125, 1e-12))
    check("hand breakeven lift: spend 32, cf 1000, margin .32 -> 10%",
          _close(model.breakeven_lift_pct(32, 1000), 10.0, 1e-9))
    ps = model.pair_summary([10.0] * 10)
    check("hand pair summary constant: mean 10 se 0 ci 10-10",
          ps["mean_did"] == 10 and ps["se_did"] == 0
          and ps["ci_low"] == 10 and ps["ci_high"] == 10)
    ps2 = model.pair_summary([0.0, 20.0])
    check("hand pair summary [0,20]: mean 10 sd 14.142 se 10",
          _close(ps2["mean_did"], 10) and _close(ps2["se_did"], 10, 1e-9))
    mde, se = model.design_mde(100.0, 10)
    exp_se = 100 * math.sqrt((1 / 6 + 1 / 8) / 10)
    check("hand design MDE arithmetic",
          _close(se, exp_se, 1e-9)
          and _close(mde, (1.959964 + 0.841621) * exp_se, 1e-6))
    check("hand power at zero effect approx 5%",
          _close(model.approx_power(0.0, 10.0), 0.05, 0.001))
    check("hand power huge effect approx 100%",
          model.approx_power(1000.0, 10.0) > 0.999)
    w = model.synthetic_control_weights(
        [10.0, 20.0, 30.0], [[10.0, 0.0], [20.0, 5.0], [30.0, 9.0]])
    check("hand synthetic control picks exact donor",
          _close(w[0], 1.0, 1e-4) and _close(w[1], 0.0, 1e-4))

    # --- workbook live formulas ---
    wb = load_workbook(OUT / "incrementality_workbook_SAMPLE.xlsx")
    ws = wb["Dashboard"]
    for cell in ["B5", "B6", "B7", "B8", "B9", "B10", "B12"]:
        v = ws[cell].value
        check(f"workbook {cell} is a live formula",
              isinstance(v, str) and v.startswith("="))
    check("workbook sheets present",
          set(wb.sheetnames) == {"Dashboard", "PairResults", "Channels",
                                 "Weekly", "Estimators"})
    check("workbook PairResults rows = 10 pairs",
          wb["PairResults"].max_row == 11)

    # --- docs numbers machine-checked ---
    readme = (ROOT / "README.md").read_text()
    for token in [f"{h['lift_pct']:.2f}%", f"{h['iroas']:.2f}",
                  f"PKR {h['incremental_revenue_pkr']:,.0f}",
                  f"PKR {h['treatment_spend_pkr']:,.0f}",
                  f"{s['placebo']['lift_pct']:.2f}%",
                  f"{s['power']['mde_lift_pct']:.2f}%",
                  "Okara Fresh & Home Online", "SAMPLE", "seed 67"]:
        check(f"readme contains {token!r}", token in readme)
    check("summary verification_checks recorded",
          s["verification_checks"] > 0)
    check("readme check count", str(s["verification_checks"]) in readme)
    pkg = (ROOT / "PACKAGE-NOTE.md").read_text()
    for token in ["$20", "$65", "$140"]:
        check(f"package note contains {token}", token in pkg)

    return total - len(failures), total, failures


if __name__ == "__main__":
    passed, total, failures = run_checks()
    print(f"{passed}/{total}")
    for f in failures:
        print("FAIL:", f)
