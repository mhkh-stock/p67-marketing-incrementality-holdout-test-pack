"""Clean, load SQLite, compute every P67 headline and output.

Quarantine priority: unknown_geo -> invalid_week ->
negative_revenue -> missing_revenue -> duplicate_geo_week.
Valid weeks are the 14 Mondays 2026-09-07 .. 2026-12-07.
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

import incrementality_model as model

ROOT = Path(__file__).resolve().parent.parent
VALID_WEEKS = {d.strftime("%Y-%m-%d") for d in
               pd.date_range("2026-09-07", periods=14, freq="W-MON")}


def load():
    master = pd.read_csv(ROOT / "data/raw/geo_master_SAMPLE.csv")
    raw = pd.read_csv(ROOT / "data/raw/weekly_geo_SAMPLE.csv")
    known = set(master["geo_id"])
    reasons = []
    seen = set()
    for _, r in raw.iterrows():
        key = (r["geo_id"], r["week_start"])
        if r["geo_id"] not in known:
            reasons.append("unknown_geo")
        elif r["week_start"] not in VALID_WEEKS:
            reasons.append("invalid_week")
        elif pd.notna(r["revenue_pkr"]) and r["revenue_pkr"] < 0:
            reasons.append("negative_revenue")
        elif pd.isna(r["revenue_pkr"]):
            reasons.append("missing_revenue")
        elif key in seen:
            reasons.append("duplicate_geo_week")
        else:
            reasons.append(None)
            seen.add(key)
    raw = raw.assign(quarantine_reason=reasons)
    clean = raw[raw["quarantine_reason"].isna()].drop(
        columns="quarantine_reason").reset_index(drop=True)
    quarantine = raw[raw["quarantine_reason"].notna()].reset_index(drop=True)
    return master, raw, clean, quarantine


def build_db(master, clean, quarantine):
    db_path = ROOT / "data/processed/okara_SAMPLE.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.executescript((ROOT / "sql/00_schema.sql").read_text())
    master.to_sql("geo_master", con, if_exists="append", index=False)
    clean.to_sql("weekly_geo", con, if_exists="append", index=False)
    quarantine.to_sql("quarantine", con, if_exists="append", index=False)
    con.commit()
    return con


def _cells(df):
    g = df.groupby(["assignment", "period"])["revenue_pkr"].mean()
    return (g[("treatment", "pre")], g[("treatment", "test")],
            g[("holdout", "pre")], g[("holdout", "test")])


def _estimate(df, n_treat, test_weeks=6):
    tp, tt, hp, ht = _cells(df)
    did, cf, lift = model.did_levels(tp, tt, hp, ht)
    spend = df[(df.assignment == "treatment") &
               (df.period == "test")]["ad_spend_pkr"].sum()
    inc_rev = did * n_treat * test_weeks
    return {"treat_pre": tp, "treat_test": tt, "hold_pre": hp,
            "hold_test": ht, "did_per_geo_week": did,
            "counterfactual_per_geo_week": cf, "lift_pct": lift,
            "ratio_lift_pct": model.did_ratio_pct(tp, tt, hp, ht),
            "incremental_revenue_pkr": inc_rev,
            "treatment_spend_pkr": float(spend),
            "iroas": model.iroas(inc_rev, spend),
            "incremental_profit_pkr": model.incremental_profit(inc_rev, spend)}


def build():
    master, raw, clean, quarantine = load()
    con = build_db(master, clean, quarantine)
    con.close()
    df = clean.merge(master[["geo_id", "pair_id", "channel", "geo_name"]],
                     on="geo_id", how="left")
    n_treat = int((master.assignment == "treatment").sum())
    head = _estimate(df, n_treat)

    # Per-pair results.
    pair_rows = []
    for (pair_id, channel), sub in df.groupby(["pair_id", "channel"]):
        est = _estimate(sub, 1)
        hold_spend = sub[(sub.assignment == "holdout") &
                         (sub.period == "test")]["ad_spend_pkr"].sum()
        pair_rows.append({
            "pair_id": int(pair_id), "channel": channel,
            "treatment_geo": sub[sub.assignment == "treatment"]["geo_name"].iloc[0],
            "holdout_geo": sub[sub.assignment == "holdout"]["geo_name"].iloc[0],
            "treat_pre_mean_pkr": est["treat_pre"],
            "treat_test_mean_pkr": est["treat_test"],
            "hold_pre_mean_pkr": est["hold_pre"],
            "hold_test_mean_pkr": est["hold_test"],
            "did_per_geo_week_pkr": est["did_per_geo_week"],
            "counterfactual_per_geo_week_pkr": est["counterfactual_per_geo_week"],
            "lift_pct": est["lift_pct"],
            "incremental_revenue_pkr": est["incremental_revenue_pkr"],
            "treatment_spend_pkr": est["treatment_spend_pkr"],
            "holdout_spend_pkr": float(hold_spend),
            "iroas": est["iroas"],
            "incremental_profit_pkr": est["incremental_profit_pkr"],
            "contaminated": bool(hold_spend > 0),
        })
    pairs = pd.DataFrame(pair_rows).sort_values("pair_id")
    ps = model.pair_summary(pairs["did_per_geo_week_pkr"].tolist())
    scale = n_treat * model.TEST_WEEKS

    # Placebo: fake test split inside the pre period (weeks 5-8 vs 1-4).
    pre = df[df.period == "pre"].copy()
    pre["period"] = np.where(pre.week_index <= 4, "pre", "test")
    placebo = _estimate(pre.assign(ad_spend_pkr=0.0), n_treat, test_weeks=4)

    # Synthetic control: treated aggregate vs holdout donor geos.
    treat_wk = (df[df.assignment == "treatment"]
                .groupby("week_index")["revenue_pkr"].mean())
    hold_wide = (df[df.assignment == "holdout"]
                 .pivot(index="week_index", columns="geo_id",
                        values="revenue_pkr").sort_index())
    w = model.synthetic_control_weights(
        treat_wk.iloc[:8].values, hold_wide.iloc[:8].values)
    synth = hold_wide.values @ w
    sc_gap_test = float(np.mean(treat_wk.iloc[8:].values - synth[8:]))
    sc_pre_rmse = float(np.sqrt(np.mean(
        (treat_wk.iloc[:8].values - synth[:8]) ** 2)))
    sc_cf = float(np.mean(synth[8:]))
    sc_inc = sc_gap_test * scale
    weights = pd.DataFrame({
        "geo_id": hold_wide.columns, "weight": w}).merge(
        master[["geo_id", "geo_name", "pair_id", "channel"]], on="geo_id")
    weights = weights.sort_values("weight", ascending=False)

    # Sensitivity: drop contaminated pairs entirely.
    clean_pairs = pairs[~pairs.contaminated]["pair_id"]
    sens = _estimate(df[df.pair_id.isin(clean_pairs)],
                     int(len(clean_pairs)))

    # Power / MDE from pre-period pair differences.
    piv = df.pivot_table(index=["pair_id", "week_index"],
                         columns="assignment", values="revenue_pkr")
    piv["diff"] = piv["treatment"] - piv["holdout"]
    pre_diff = piv.reset_index()
    pre_diff = pre_diff[pre_diff.week_index <= 8]
    sigma_d = float(pre_diff.groupby("pair_id")["diff"].apply(
        lambda s: s - s.mean()).std(ddof=1))
    mde, design_se = model.design_mde(sigma_d, 10)
    power_obs = model.approx_power(head["did_per_geo_week"], design_se)

    # Channels.
    chan_rows = []
    for channel, sub in df.groupby("channel"):
        n_ch = int(master[(master.channel == channel) &
                          (master.assignment == "treatment")].shape[0])
        est = _estimate(sub, n_ch)
        chan_rows.append({
            "channel": channel, "pairs": n_ch,
            "did_per_geo_week_pkr": est["did_per_geo_week"],
            "lift_pct": est["lift_pct"],
            "ratio_lift_pct": est["ratio_lift_pct"],
            "incremental_revenue_pkr": est["incremental_revenue_pkr"],
            "treatment_spend_pkr": est["treatment_spend_pkr"],
            "iroas": est["iroas"],
            "incremental_profit_pkr": est["incremental_profit_pkr"],
            "profitable": bool(est["incremental_profit_pkr"] > 0),
        })
    channels = pd.DataFrame(chan_rows).sort_values(
        "iroas", ascending=False).reset_index(drop=True)

    # Contamination.
    test = df[df.period == "test"]
    hold_spend = float(test[test.assignment == "holdout"]["ad_spend_pkr"].sum())
    hold_imp = int(test[test.assignment == "holdout"]["impressions"].sum())
    treat_imp = int(test[test.assignment == "treatment"]["impressions"].sum())
    spill_orders = int(df["spillover_orders"].sum())

    # Reallocation scenarios (constant marginal iROAS assumption).
    src = channels[channels.channel.isin(["Video", "Display"])]
    search = channels[channels.channel == "Search"].iloc[0]
    src_spend = float(src.treatment_spend_pkr.sum())
    src_iroas = float(src.incremental_revenue_pkr.sum() / src_spend)
    shift = 0.25 * src_spend
    shift_gain_rev = shift * (float(search.iroas) - src_iroas)
    shift_gain_profit = shift_gain_rev * model.GROSS_MARGIN
    pause_profit = src_spend - model.GROSS_MARGIN * float(
        src.incremental_revenue_pkr.sum())

    weekly = (df.groupby(["week_index", "week_start", "period", "assignment"])
              .agg(mean_revenue_pkr=("revenue_pkr", "mean"),
                   total_spend_pkr=("ad_spend_pkr", "sum"),
                   total_orders=("orders", "sum")).reset_index())
    weekly_pivot = weekly.pivot_table(
        index=["week_index", "week_start", "period"],
        columns="assignment",
        values=["mean_revenue_pkr", "total_spend_pkr"]).reset_index()
    weekly_pivot.columns = ["week_index", "week_start", "period",
                            "holdout_mean_revenue_pkr",
                            "treatment_mean_revenue_pkr",
                            "holdout_spend_pkr", "treatment_spend_pkr"]
    weekly_pivot["gap_pkr"] = (weekly_pivot.treatment_mean_revenue_pkr
                               - weekly_pivot.holdout_mean_revenue_pkr)

    estimators = pd.DataFrame([
        {"estimator": "DiD levels (headline)",
         "did_per_geo_week_pkr": head["did_per_geo_week"],
         "lift_pct": head["lift_pct"],
         "incremental_revenue_pkr": head["incremental_revenue_pkr"],
         "iroas": head["iroas"]},
        {"estimator": "DiD ratio",
         "did_per_geo_week_pkr": head["counterfactual_per_geo_week"]
         * head["ratio_lift_pct"] / 100,
         "lift_pct": head["ratio_lift_pct"],
         "incremental_revenue_pkr": head["counterfactual_per_geo_week"]
         * head["ratio_lift_pct"] / 100 * scale,
         "iroas": model.iroas(head["counterfactual_per_geo_week"]
                              * head["ratio_lift_pct"] / 100 * scale,
                              head["treatment_spend_pkr"])},
        {"estimator": "Matched-pair mean",
         "did_per_geo_week_pkr": ps["mean_did"],
         "lift_pct": 100 * ps["mean_did"]
         / head["counterfactual_per_geo_week"],
         "incremental_revenue_pkr": ps["mean_did"] * scale,
         "iroas": model.iroas(ps["mean_did"] * scale,
                              head["treatment_spend_pkr"])},
        {"estimator": "Synthetic control",
         "did_per_geo_week_pkr": sc_gap_test,
         "lift_pct": 100 * sc_gap_test / sc_cf if sc_cf else 0.0,
         "incremental_revenue_pkr": sc_inc,
         "iroas": model.iroas(sc_inc, head["treatment_spend_pkr"])},
        {"estimator": "DiD excl. contaminated pairs",
         "did_per_geo_week_pkr": sens["did_per_geo_week"],
         "lift_pct": sens["lift_pct"],
         "incremental_revenue_pkr": sens["incremental_revenue_pkr"],
         "iroas": sens["iroas"]},
        {"estimator": "Placebo (pre-period split)",
         "did_per_geo_week_pkr": placebo["did_per_geo_week"],
         "lift_pct": placebo["lift_pct"],
         "incremental_revenue_pkr": 0.0, "iroas": 0.0},
    ])

    recommendations = pd.DataFrame([
        {"recommendation": "Shift 25% of Video+Display spend to Search "
         "(constant marginal iROAS assumption)",
         "spend_moved_pkr": shift,
         "expected_incremental_revenue_change_pkr": shift_gain_rev,
         "expected_profit_change_pkr": shift_gain_profit,
         "basis": "Channel iROAS from matched-pair DiD"},
        {"recommendation": "Pause Video+Display entirely for one test "
         "cycle and re-measure",
         "spend_moved_pkr": src_spend,
         "expected_incremental_revenue_change_pkr":
         -float(src.incremental_revenue_pkr.sum()),
         "expected_profit_change_pkr": pause_profit,
         "basis": "Spend saved minus margin on lost incremental revenue"},
        {"recommendation": "Pause Social for one cycle or cut spend "
         "until iROAS clears break-even, then retest clean",
         "spend_moved_pkr": float(
             channels[channels.channel == "Social"]
             .treatment_spend_pkr.iloc[0]),
         "expected_incremental_revenue_change_pkr": -float(
             channels[channels.channel == "Social"]
             .incremental_revenue_pkr.iloc[0]),
         "expected_profit_change_pkr": -float(
             channels[channels.channel == "Social"]
             .incremental_profit_pkr.iloc[0]),
         "basis": "Spend saved minus margin on lost incremental revenue"},
    ])

    out = ROOT / "outputs"
    out.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(out / "pair_results_SAMPLE.csv", index=False)
    channels.to_csv(out / "channel_results_SAMPLE.csv", index=False)
    weekly_pivot.to_csv(out / "weekly_totals_SAMPLE.csv", index=False)
    estimators.to_csv(out / "estimator_comparison_SAMPLE.csv", index=False)
    weights.to_csv(out / "synthetic_control_weights_SAMPLE.csv", index=False)
    recommendations.to_csv(out / "recommendations_SAMPLE.csv", index=False)
    quarantine.to_csv(out / "quarantine_SAMPLE.csv", index=False)

    summary = {
        "company_SAMPLE": "Okara Fresh & Home Online (fictional)",
        "seed": 67, "geos": int(len(master)), "pairs": 10,
        "pre_weeks": 8, "test_weeks": 6,
        "raw_rows": int(len(raw)), "clean_rows": int(len(clean)),
        "quarantined_rows": int(len(quarantine)),
        "quarantine_by_reason": quarantine.groupby(
            "quarantine_reason").size().to_dict(),
        "gross_margin_assumption": model.GROSS_MARGIN,
        "breakeven_iroas": model.breakeven_iroas(),
        "headline": {k: float(v) for k, v in head.items()},
        "breakeven_lift_pct": model.breakeven_lift_pct(
            head["treatment_spend_pkr"] / scale,
            head["counterfactual_per_geo_week"]),
        "pair_summary": ps,
        "incremental_revenue_ci95_pkr": [ps["ci_low"] * scale,
                                         ps["ci_high"] * scale],
        "placebo": {"did_per_geo_week": float(placebo["did_per_geo_week"]),
                    "lift_pct": float(placebo["lift_pct"])},
        "synthetic_control": {
            "gap_per_geo_week_pkr": sc_gap_test, "pre_rmse_pkr": sc_pre_rmse,
            "counterfactual_per_geo_week_pkr": sc_cf,
            "lift_pct": 100 * sc_gap_test / sc_cf if sc_cf else 0.0,
            "incremental_revenue_pkr": sc_inc,
            "top_donor": str(weights.iloc[0].geo_name),
            "top_weight": float(weights.iloc[0].weight)},
        "sensitivity_excl_contaminated": {
            "pairs_used": int(len(clean_pairs)),
            "did_per_geo_week": float(sens["did_per_geo_week"]),
            "lift_pct": float(sens["lift_pct"]),
            "iroas": float(sens["iroas"])},
        "power": {"sigma_pair_diff_pkr": sigma_d, "design_se_pkr": design_se,
                  "mde_per_geo_week_pkr": mde,
                  "mde_lift_pct": 100 * mde
                  / head["counterfactual_per_geo_week"],
                  "approx_power_at_observed": power_obs},
        "contamination": {
            "contaminated_pairs": pairs[pairs.contaminated].pair_id.tolist(),
            "holdout_spend_pkr": hold_spend,
            "holdout_spend_share_of_treatment_pct":
            100 * hold_spend / head["treatment_spend_pkr"],
            "holdout_impressions": hold_imp,
            "treatment_impressions": treat_imp,
            "holdout_impression_share_pct": 100 * hold_imp / treat_imp,
            "spillover_orders": spill_orders},
        "channels": channels.to_dict("records"),
        "reallocation": {
            "shift_25pct_video_display_to_search_pkr": shift,
            "expected_revenue_gain_pkr": shift_gain_rev,
            "expected_profit_gain_pkr": shift_gain_profit,
            "pause_video_display_profit_change_pkr": pause_profit},
        "verification_checks": 0,
    }
    (out / "incrementality_summary_SAMPLE.json").write_text(
        json.dumps(summary, indent=2, default=float) + "\n")
    return summary


if __name__ == "__main__":
    s = build()
    print(s["headline"])
