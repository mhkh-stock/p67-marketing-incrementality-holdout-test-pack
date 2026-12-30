"""Data-quality rules as code over every raw row (P67 SAMPLE)."""
import pandas as pd

import metrics


def run(master, raw, clean, quarantine, ledger):
    rows = []

    def check(name, passed, detail):
        rows.append({"check": name,
                     "status": "PASS" if passed else "FAIL",
                     "detail": detail})

    check("raw = clean + quarantine",
          len(raw) == len(clean) + len(quarantine),
          f"{len(raw)} = {len(clean)} + {len(quarantine)}")
    counts = quarantine.groupby("quarantine_reason").size().to_dict()
    for _, r in ledger.iterrows():
        check(f"quarantine {r.defect_type} matches ledger",
              counts.get(r.defect_type, 0) == r.planted_count,
              f"{counts.get(r.defect_type, 0)} vs planted {r.planted_count}")
    check("clean rows = 20 geos x 14 weeks", len(clean) == 280,
          f"{len(clean)} clean rows")
    per_geo = clean.groupby("geo_id").size()
    check("every geo has 14 clean weeks",
          len(per_geo) == 20 and (per_geo == 14).all(),
          f"min {per_geo.min()}, max {per_geo.max()}")
    check("no duplicate geo-week in clean",
          not clean.duplicated(["geo_id", "week_start"]).any(), "0 duplicates")
    check("clean revenue all positive, none missing",
          clean.revenue_pkr.notna().all() and (clean.revenue_pkr > 0).all(),
          f"min revenue PKR {clean.revenue_pkr.min():,.0f}")
    check("clean weeks all in valid window",
          set(clean.week_start) <= metrics.VALID_WEEKS,
          f"{clean.week_start.nunique()} distinct weeks")
    pre_spend = clean[clean.period == "pre"].ad_spend_pkr.sum()
    check("no ad spend anywhere in pre period", pre_spend == 0,
          f"pre spend PKR {pre_spend:,.0f}")
    treat_test = clean[(clean.assignment == "treatment") &
                       (clean.period == "test")]
    check("every treatment geo-week in test has spend",
          (treat_test.ad_spend_pkr > 0).all() and len(treat_test) == 60,
          f"{len(treat_test)} rows, min spend "
          f"PKR {treat_test.ad_spend_pkr.min():,.0f}")
    hold_test = clean[(clean.assignment == "holdout") &
                      (clean.period == "test")]
    contaminated = hold_test[hold_test.ad_spend_pkr > 0].geo_id.nunique()
    check("holdout contamination is flagged, not hidden",
          contaminated == 2,
          f"{contaminated} holdout geos with spillover spend")
    check("orders and sessions positive in clean",
          (clean.orders > 0).all() and (clean.sessions > 0).all(),
          f"orders {clean.orders.min()}-{clean.orders.max()}")
    check("clicks never exceed impressions",
          (clean.clicks <= clean.impressions).all(), "CTR <= 100%")
    pairs = master.groupby("pair_id").assignment.apply(
        lambda s: sorted(s) == ["holdout", "treatment"])
    check("each pair has one treatment and one holdout geo",
          bool(pairs.all()) and len(pairs) == 10, "10 matched pairs")
    return pd.DataFrame(rows)
