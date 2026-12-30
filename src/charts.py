"""Four SAMPLE charts for P67 (matplotlib, PNG)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"
TREAT, HOLD, ACCENT = "#1b7a43", "#b03a2e", "#2456a6"


def build():
    s = json.loads((OUT / "incrementality_summary_SAMPLE.json").read_text())
    weekly = pd.read_csv(OUT / "weekly_totals_SAMPLE.csv")
    pairs = pd.read_csv(OUT / "pair_results_SAMPLE.csv")
    channels = pd.read_csv(OUT / "channel_results_SAMPLE.csv")
    est = pd.read_csv(OUT / "estimator_comparison_SAMPLE.csv")
    names = []

    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.axvspan(8.5, 14.5, color="#f2e3c6", label="Test period (ads on)")
    ax.plot(weekly.week_index, weekly.treatment_mean_revenue_pkr / 1e6,
            marker="o", color=TREAT, label="Treatment geos (mean)")
    ax.plot(weekly.week_index, weekly.holdout_mean_revenue_pkr / 1e6,
            marker="s", color=HOLD, label="Holdout geos (mean)")
    ax.set_xlabel("Week index (1-8 pre, 9-14 test)")
    ax.set_ylabel("Mean weekly revenue per geo (PKR m)")
    ax.set_title("P67 SAMPLE: treatment vs holdout revenue by week")
    ax.legend(fontsize=8); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "weekly_treatment_vs_holdout_SAMPLE.png", dpi=150)
    names.append("weekly_treatment_vs_holdout_SAMPLE.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.6))
    colors = [HOLD if c else ACCENT for c in pairs.contaminated]
    ax.bar(pairs.pair_id.astype(str), pairs.lift_pct, color=colors)
    ax.axhline(s["headline"]["lift_pct"], color=TREAT, linestyle="--",
               label=f"Headline lift {s['headline']['lift_pct']:.2f}%")
    ax.axhline(0, color="black", linewidth=.8)
    for _, r in pairs.iterrows():
        ax.text(str(r.pair_id), r.lift_pct + .3, r.channel[:4],
                ha="center", fontsize=7)
    ax.set_xlabel("Matched pair (red = contaminated holdout)")
    ax.set_ylabel("Pair DiD lift (%)")
    ax.set_title("P67 SAMPLE: lift by matched pair and channel")
    ax.legend(fontsize=8); ax.grid(axis="y", alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "pair_lift_by_channel_SAMPLE.png", dpi=150)
    names.append("pair_lift_by_channel_SAMPLE.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.6))
    ch = channels.sort_values("iroas")
    ax.barh(ch.channel, ch.iroas,
            color=[TREAT if v >= s["breakeven_iroas"] else HOLD
                   for v in ch.iroas])
    ax.axvline(s["breakeven_iroas"], color="black", linestyle="--",
               label=f"Break-even iROAS {s['breakeven_iroas']:.3f} "
                     f"(margin {s['gross_margin_assumption']:.0%})")
    for _, r in ch.iterrows():
        ax.text(r.iroas + .08, r.channel, f"{r.iroas:.2f}", va="center")
    ax.set_xlabel("iROAS (incremental revenue / spend)")
    ax.set_title("P67 SAMPLE: channel iROAS vs break-even")
    ax.legend(fontsize=8); ax.grid(axis="x", alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "channel_iroas_breakeven_SAMPLE.png", dpi=150)
    names.append("channel_iroas_breakeven_SAMPLE.png"); plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4.6))
    e = est.copy()
    ax.barh(e.estimator, e.lift_pct,
            color=[HOLD if "Placebo" in x else ACCENT for x in e.estimator])
    ax.axvline(0, color="black", linewidth=.8)
    for _, r in e.iterrows():
        ax.text(r.lift_pct + .15, r.estimator, f"{r.lift_pct:.2f}%",
                va="center", fontsize=8)
    ax.set_xlabel("Estimated lift (%)")
    ax.set_title("P67 SAMPLE: estimator comparison incl. placebo")
    ax.grid(axis="x", alpha=.3)
    fig.tight_layout(); fig.savefig(OUT / "estimator_comparison_SAMPLE.png", dpi=150)
    names.append("estimator_comparison_SAMPLE.png"); plt.close(fig)
    return names
