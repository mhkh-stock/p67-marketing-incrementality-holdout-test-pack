"""PDF report (P67 SAMPLE) via reportlab."""
import json
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"


def pkr(x):
    return f"PKR {x:,.0f}"


def build():
    s = json.loads((OUT / "incrementality_summary_SAMPLE.json").read_text())
    h = s["headline"]
    pairs = pd.read_csv(OUT / "pair_results_SAMPLE.csv")
    channels = pd.read_csv(OUT / "channel_results_SAMPLE.csv")
    est = pd.read_csv(OUT / "estimator_comparison_SAMPLE.csv")
    styles = getSampleStyleSheet()
    story = []
    add = lambda t, st="Normal": story.append(Paragraph(t, styles[st]))
    add("P67 — Marketing Incrementality &amp; Holdout Test Pack", "Title")
    add("Okara Fresh &amp; Home Online (fictional SAMPLE company) · "
        "10 matched geo pairs · 8 pre weeks + 6 test weeks · seed 67")
    add("<b>What this is and is not.</b> Synthetic SAMPLE data with "
        "openly planted lift by channel (Search 12%, Social 8%, "
        "Video 5%, Display 3.5%), planted holdout contamination in "
        "2 pairs and 40 planted defective rows quarantined openly. "
        "Never claimed as real client work.")
    add("Headline result", "Heading1")
    add(f"Difference-in-differences lift is <b>{h['lift_pct']:.2f}%</b> "
        f"({pkr(h['did_per_geo_week'])} per treatment geo-week on a "
        f"counterfactual of {pkr(h['counterfactual_per_geo_week'])}). "
        f"Over 10 treatment geos and 6 test weeks that is "
        f"<b>{pkr(h['incremental_revenue_pkr'])}</b> incremental "
        f"revenue on {pkr(h['treatment_spend_pkr'])} spend: iROAS "
        f"<b>{h['iroas']:.2f}</b> against a break-even of "
        f"{s['breakeven_iroas']:.2f} at the stated "
        f"{s['gross_margin_assumption']:.0%} gross margin, so "
        f"incremental profit is {pkr(h['incremental_profit_pkr'])}. "
        f"Break-even lift was {s['breakeven_lift_pct']:.2f}%.")
    add(f"Pair-level 95% CI for incremental revenue: "
        f"{pkr(s['incremental_revenue_ci95_pkr'][0])} to "
        f"{pkr(s['incremental_revenue_ci95_pkr'][1])} "
        f"(t = {s['pair_summary']['t_stat']:.2f} across 10 pairs). "
        f"Placebo lift inside the pre period is "
        f"{s['placebo']['lift_pct']:.2f}%, and the design MDE at 80% "
        f"power was {s['power']['mde_lift_pct']:.2f}% lift.")
    add("Estimators agree or disagree honestly", "Heading1")
    data = [["Estimator", "Lift %", "Incremental revenue", "iROAS"]]
    for _, r in est.iterrows():
        data.append([r.estimator, f"{r.lift_pct:.2f}",
                     pkr(r.incremental_revenue_pkr), f"{r.iroas:.2f}"])
    story.append(_table(data))
    add(f"Synthetic control pre-period RMSE is "
        f"{pkr(s['synthetic_control']['pre_rmse_pkr'])} per geo-week; "
        f"largest donor weight is {s['synthetic_control']['top_donor']} "
        f"at {s['synthetic_control']['top_weight']:.2f}. Excluding the "
        f"{len(s['contamination']['contaminated_pairs'])} contaminated "
        f"pairs, lift is {s['sensitivity_excl_contaminated']['lift_pct']:.2f}% "
        f"instead of {h['lift_pct']:.2f}%. Note honestly: dropping "
        "those pairs also changes the channel mix (one Social, one "
        "Display pair leave), so the gap is not a pure contamination "
        "effect; contamination itself biases the headline down.")
    story.append(Image(str(OUT / "weekly_treatment_vs_holdout_SAMPLE.png"),
                       width=170 * mm, height=87 * mm))
    story.append(PageBreak())
    add("Channels: where the money works", "Heading1")
    data = [["Channel", "Pairs", "Lift %", "Spend", "Incr. revenue",
             "iROAS", "Incr. profit"]]
    for _, r in channels.iterrows():
        data.append([r.channel, str(int(r.pairs)), f"{r.lift_pct:.2f}",
                     pkr(r.treatment_spend_pkr),
                     pkr(r.incremental_revenue_pkr), f"{r.iroas:.2f}",
                     pkr(r.incremental_profit_pkr)])
    story.append(_table(data))
    add(f"Recommendation: shift 25% of Video+Display spend "
        f"({pkr(s['reallocation']['shift_25pct_video_display_to_search_pkr'])}) "
        f"to Search. Under a constant-marginal-iROAS assumption that "
        f"gains about {pkr(s['reallocation']['expected_revenue_gain_pkr'])} "
        f"incremental revenue and "
        f"{pkr(s['reallocation']['expected_profit_gain_pkr'])} profit "
        "per test cycle — an upper bound, because Search will saturate. "
        f"Pausing Video+Display entirely changes profit by "
        f"{pkr(s['reallocation']['pause_video_display_profit_change_pkr'])} "
        "on the same assumptions.")
    story.append(Image(str(OUT / "channel_iroas_breakeven_SAMPLE.png"),
                       width=160 * mm, height=92 * mm))
    add("Pairs and contamination", "Heading1")
    data = [["Pair", "Channel", "Lift %", "iROAS", "Incr. profit",
             "Contaminated"]]
    for _, r in pairs.iterrows():
        data.append([str(int(r.pair_id)), r.channel, f"{r.lift_pct:.2f}",
                     f"{r.iroas:.2f}", pkr(r.incremental_profit_pkr),
                     "yes" if r.contaminated else "no"])
    story.append(_table(data))
    add(f"Holdout spillover spend was "
        f"{pkr(s['contamination']['holdout_spend_pkr'])} "
        f"({s['contamination']['holdout_spend_share_of_treatment_pct']:.2f}% "
        f"of treatment spend), holdout impressions "
        f"{s['contamination']['holdout_impressions']:,} "
        f"({s['contamination']['holdout_impression_share_pct']:.2f}% of "
        f"treatment), with {s['contamination']['spillover_orders']:,} "
        "spillover orders recorded in holdout geos.")
    story.append(Image(str(OUT / "pair_lift_by_channel_SAMPLE.png"),
                       width=170 * mm, height=87 * mm))
    story.append(PageBreak())
    add("Method in one page", "Heading1")
    add("Matched pairs were formed on baseline weekly revenue; one geo "
        "per pair ran ads in the test period, the other was the "
        "holdout. Headline estimator is difference-in-differences in "
        "levels; ratio DiD, matched-pair mean with t interval, "
        "synthetic control over holdout donors, a contaminated-pair "
        "exclusion sensitivity and a pre-period placebo are reported "
        "alongside. iROAS = incremental revenue / treatment spend; "
        "incremental profit = margin x incremental revenue - spend. "
        "MDE comes from pre-period pair-difference noise at 5% "
        "two-sided significance and 80% power. Full definitions: "
        "docs/method.md.")
    add("Data quality", "Heading1")
    add(f"{s['raw_rows']} raw rows -> {s['clean_rows']} clean geo-weeks "
        f"after quarantining {s['quarantined_rows']} defective rows "
        f"({s['quarantine_by_reason']}). Rules run as code in "
        "src/data_quality.py; quarantine priority is unknown geo, "
        "invalid week, negative revenue, missing revenue, duplicate "
        "geo-week.")
    add("Limitations, stated plainly", "Heading1")
    add("SAMPLE synthetic data: the lift is planted, so recovering it "
        "proves the method, not a market fact. One margin assumption "
        "for all channels; no diminishing-returns curve, so "
        "reallocation gains are upper bounds; 10 pairs is a small "
        "number of clusters, so the pair CI is wide; weekly "
        "aggregates only, no user-level randomisation; spillover is "
        "measured from spend/impressions, not from a geo-fence audit. "
        f"Verification: {s['verification_checks']} checks in "
        "src/checks.py (pandas, SQL and dict-loop recomputation, "
        "hand-computed variants, workbook formulas, docs numbers).")
    story.append(Image(str(OUT / "estimator_comparison_SAMPLE.png"),
                       width=170 * mm, height=87 * mm))
    path = OUT / "incrementality_report_SAMPLE.pdf"
    SimpleDocTemplate(str(path), pagesize=A4,
                      title="P67 Incrementality SAMPLE").build(story)
    return path


def _table(data):
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E79")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), .4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#EAF0F7")]),
    ]))
    return t


if __name__ == "__main__":
    print(build())
