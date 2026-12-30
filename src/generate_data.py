"""Deterministic SAMPLE data (seed 67) for the fictional Okara
Fresh & Home Online, a Pakistani online grocery/home retailer.

Design planted openly: 10 matched geo pairs (20 delivery zones),
8 pre weeks with no campaign anywhere, 6 test weeks where the
treatment geo in each pair runs ads and the holdout geo is meant
to see none. Planted true lift differs by channel (Search 12%,
Social 8%, Video 5%, Display 3.5% of baseline revenue); spend is
2.2-3.0% of baseline by channel. Two holdout geos are contaminated
by spillover (6% of their pair's treatment spend, 20% of the
channel lift) so the contamination check has something real to
find. 40 defective raw rows are planted and ledgered.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SEED = 67
WEEK_STARTS = pd.date_range("2026-09-07", periods=14, freq="W-MON")
PRE_WEEKS, TEST_WEEKS = 8, 6

# pair: (channel, planted lift, spend rate, cpm PKR, ctr)
CHANNELS = {
    "Search":  (0.120, 0.022, 900.0, 0.045),
    "Social":  (0.080, 0.026, 450.0, 0.012),
    "Video":   (0.050, 0.030, 650.0, 0.008),
    "Display": (0.035, 0.028, 300.0, 0.004),
}
PAIR_CHANNEL = ["Search", "Search", "Search", "Social", "Social",
                "Social", "Video", "Video", "Display", "Display"]
ZONE_NAMES = [
    ("Northgate", "Riverside"), ("Old Town", "Canal Side"),
    ("University", "Station Road"), ("Garden Town", "Mill Road"),
    ("Lakeview", "Harbour Road"), ("Hillcrest", "Valley Road"),
    ("Market Square", "Clock Tower"), ("Palm Grove", "Citrus Belt"),
    ("Brick Kiln Road", "Warehouse District"),
    ("Canal Colony", "Railway Colony"),
]
CONTAMINATED_PAIRS = {4, 9}   # 1-based pair ids, holdout spillover
SPILLOVER_SPEND_SHARE = 0.06
SPILLOVER_LIFT_SHARE = 0.20

DEFECTS = {"duplicate_geo_week": 14, "missing_revenue": 8,
           "negative_revenue": 6, "unknown_geo": 5, "invalid_week": 7}


def generate():
    rng = np.random.default_rng(SEED)
    master_rows, weekly_rows = [], []
    week_shock = rng.normal(0, 0.020, 14)
    for p in range(10):
        pair_id = p + 1
        channel = PAIR_CHANNEL[p]
        lift, spend_rate, cpm, ctr = CHANNELS[channel]
        pair_base = float(rng.uniform(850_000, 1_600_000))
        match_ratio = float(rng.uniform(0.97, 1.03))  # treat/hold base
        geos = []
        for side, assignment in enumerate(["treatment", "holdout"]):
            geo_id = f"GEO-{2 * p + side + 1:02d}"
            base = pair_base * (match_ratio if side == 0 else 1.0)
            aov = float(rng.uniform(2_800, 4_200))
            cvr = float(rng.uniform(0.025, 0.045))
            master_rows.append({
                "geo_id": geo_id, "pair_id": pair_id,
                "geo_name": ZONE_NAMES[p][side],
                "assignment": assignment, "channel": channel,
                "baseline_weekly_revenue_pkr": round(base, 2),
                "avg_order_value_pkr": round(aov, 2),
                "planted_lift_pct": round(100 * lift, 2),
                "planned_spend_rate_pct": round(100 * spend_rate, 2),
            })
            geos.append((geo_id, assignment, base, aov, cvr))
        for w in range(14):
            period = "pre" if w < PRE_WEEKS else "test"
            trend = 1.004 ** w
            season = 1 + 0.03 * np.sin(2 * np.pi * w / 13)
            common = trend * season * float(np.exp(week_shock[w]))
            treat_spend = 0.0
            for geo_id, assignment, base, aov, cvr in geos:
                noise = float(np.exp(rng.normal(0, 0.035)))
                revenue = base * common * noise
                spend = impressions = clicks = 0.0
                spillover_orders = 0
                if period == "test" and assignment == "treatment":
                    revenue *= 1 + lift
                    spend = base * spend_rate * float(rng.uniform(0.92, 1.08))
                    treat_spend = spend
                elif (period == "test" and assignment == "holdout"
                      and pair_id in CONTAMINATED_PAIRS):
                    revenue *= 1 + lift * SPILLOVER_LIFT_SHARE
                    spend = treat_spend * SPILLOVER_SPEND_SHARE
                    spillover_orders = int(round(revenue / aov * 0.02))
                if spend > 0:
                    impressions = spend / cpm * 1000 * float(rng.uniform(0.95, 1.05))
                    clicks = impressions * ctr * float(rng.uniform(0.9, 1.1))
                orders = revenue / aov * float(np.exp(rng.normal(0, 0.01)))
                sessions = orders / cvr * float(np.exp(rng.normal(0, 0.02)))
                weekly_rows.append({
                    "geo_id": geo_id,
                    "week_start": WEEK_STARTS[w].strftime("%Y-%m-%d"),
                    "week_index": w + 1, "period": period,
                    "assignment": assignment,
                    "revenue_pkr": round(revenue, 2),
                    "orders": int(round(orders)),
                    "sessions": int(round(sessions)),
                    "ad_spend_pkr": round(spend, 2),
                    "impressions": int(round(impressions)),
                    "clicks": int(round(clicks)),
                    "spillover_orders": spillover_orders,
                })
    master = pd.DataFrame(master_rows)
    clean = pd.DataFrame(weekly_rows)
    raw = _plant_defects(clean, rng)
    raw_dir = ROOT / "data/raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    master.to_csv(raw_dir / "geo_master_SAMPLE.csv", index=False)
    raw.to_csv(raw_dir / "weekly_geo_SAMPLE.csv", index=False)
    pd.DataFrame([{"defect_type": k, "planted_count": v}
                  for k, v in DEFECTS.items()]).to_csv(
        raw_dir / "planted_defects_SAMPLE.csv", index=False)
    return {"geos": len(master), "clean_rows": len(clean),
            "raw_rows": len(raw), "planted_defects": sum(DEFECTS.values())}


def _plant_defects(clean, rng):
    rows = [clean]
    idx = rng.choice(len(clean), size=60, replace=False)
    dup = clean.iloc[idx[:14]].copy()
    missing = clean.iloc[idx[14:22]].copy()
    missing["revenue_pkr"] = np.nan
    negative = clean.iloc[idx[22:28]].copy()
    negative["revenue_pkr"] = -negative["revenue_pkr"].abs()
    unknown = clean.iloc[idx[28:33]].copy()
    unknown["geo_id"] = [f"GEO-9{i}" for i in range(5)]
    invalid = clean.iloc[idx[33:40]].copy()
    invalid["week_start"] = ["2026-08-03", "2026-08-10", "2026-08-17",
                             "2026-08-24", "2026-08-31", "2026-12-21",
                             "2026-12-28"]
    invalid["week_index"] = [0, 0, 0, 0, 0, 15, 16]
    rows += [dup, missing, negative, unknown, invalid]
    raw = pd.concat(rows, ignore_index=True)
    return raw.sample(frac=1.0, random_state=SEED).reset_index(drop=True)


if __name__ == "__main__":
    print(generate())
