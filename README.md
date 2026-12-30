# P67 — Marketing Incrementality & Holdout Test Pack: do the ads actually cause sales, or would they happen anyway?

**Client (SAMPLE):** Okara Fresh & Home Online — fictional
Pakistani online grocery/home retailer · **Data:** 20 delivery
zones in 10 matched geo pairs, 8 pre weeks + 6 test weeks
(7 Sep–7 Dec 2026 week starts), PKR 2,045,065 test ad spend ·
**Status: SAMPLE delivery on DEMO data**
**Tools:** Python (pandas) · SQLite SQL · Excel live formulas ·
reportlab · matplotlib
**Deliverable:** a matched geo holdout read-out — difference-in-
differences (DiD) lift in levels and ratio form, matched-pair
estimate with a t confidence interval, synthetic-control estimate,
pre-period placebo/pre-trend check, design power/MDE, iROAS and
incremental profit against a stated margin, contamination/
spillover checks with an exclusion sensitivity, channel and pair
cuts, quantified spend-reallocation scenarios, and a data-quality
quarantine — as CSVs + summary JSON +
`outputs/incrementality_workbook_SAMPLE.xlsx` (live-formula
dashboard) + `outputs/incrementality_report_SAMPLE.pdf` +
4 charts + rerunnable pipeline with an independent verification
suite (131 checks)

> ⚠️ **What this is and is not.** Okara Fresh & Home Online is a
> fictional company and every number comes from synthetic weekly
> data (seed 67) with openly planted patterns: true lift by
> channel (Search 12%, Social 8%, Video 5%, Display 3.5% of
> baseline revenue), spend at 2.2–3.0% of baseline by channel,
> holdout contamination in 2 of 10 pairs (spillover spend at 6%
> of the pair's treatment spend, carrying 20% of the channel
> lift), and 40 planted defective raw rows quarantined openly.
> Recovering the planted lift proves the method, not a market
> fact. This is never claimed as real client work and no real
> customer, order or campaign is described.

Every headline is computed three ways — pandas, the SQL in `sql/`
run against the SQLite database, and a plain dict-loop
recomputation in `src/checks.py` — plus hand-computed variant
inputs (DiD levels/ratio arithmetic, zero denominators, iROAS and
break-even, pair mean/SE/CI, design MDE, power at zero effect, a
synthetic control that must pick the exact donor).

## Business question it answers

> "If we switched the ads off in some areas and kept them on in
> matched areas, how much revenue would we actually lose — and is
> the incremental profit worth the spend, channel by channel?"

## Findings (computed from the SAMPLE data)

- **Scale & data quality:** 320 raw rows → **280 clean geo-weeks**
  (20 geos × 14 weeks) after quarantining **40** defective rows
  (14 duplicate geo-weeks, 8 missing revenue, 7 invalid week,
  6 negative revenue, 5 unknown geo). Raw = clean + quarantine
  reconciles exactly, and the quarantine matches the planted-
  defect ledger reason by reason.
- **Headline lift:** DiD lift is **7.00%** — PKR 94,906 per
  treatment geo-week on a counterfactual of PKR 1,355,047. Over
  10 treatment geos × 6 test weeks that is **PKR 5,694,345**
  incremental revenue on **PKR 2,045,065** spend, so iROAS is
  **2.78**. At the stated 32% gross-margin assumption break-even
  iROAS is 3.13 (break-even lift 7.86%), so the campaign as a
  whole **loses PKR 222,875** of incremental profit over the
  test. The ads cause real sales; at this spend mix they do not
  pay for themselves.
- **Uncertainty:** across the 10 matched pairs the DiD t-statistic
  is 4.77 and the 95% CI for incremental revenue is
  PKR 2,992,915 to PKR 8,395,774 — the lift is clearly positive,
  but 10 clusters is few, so the interval is honestly wide. The
  design MDE at 80% power was **2.20%** lift (PKR 29,799 per
  geo-week, from pre-period pair-difference noise of
  PKR 62,280), well below the observed 7.00%, so the test was
  powered to see an effect this size.
- **Estimators agree:** ratio DiD gives 7.03%, the matched-pair
  mean 7.00% (identical to levels DiD here because pairs are
  equally weighted), and synthetic control over the 10 holdout
  donor geos gives 6.99% (pre-period RMSE PKR 9,983 per
  geo-week; largest donor weight 0.20, Citrus Belt). Three
  different estimators landing within 0.04 points is the
  strongest sign the headline is not an artefact of one formula.
- **Placebo / pre-trend check:** a fake test split inside the pre
  period (weeks 5–8 vs 1–4, no ads anywhere) gives a placebo lift
  of **0.64%** — an order of magnitude below the headline, so
  treatment and holdout geos were not already drifting apart
  before the test. It is not exactly zero; weekly noise at this
  scale produces placebo readings of roughly this size, which is
  why the MDE matters.
- **Channels decide everything:** Search (3 pairs) lifts 11.68%
  at iROAS **5.37** and earns PKR 410,493 incremental profit —
  the only profitable channel. Social (3 pairs) lifts 5.76% at
  iROAS 2.32 (−PKR 157,180), Video (2 pairs) 6.15% at iROAS
  2.08 (−PKR 146,908), Display (2 pairs) 1.91% at iROAS 0.70
  (−PKR 329,279). Estimated channel lifts sit near the planted
  truths (12/8/5/3.5%) with honest sampling noise — Social reads
  low partly because one of its pairs is contaminated.
- **Contamination found, not hidden:** pairs 4 (Social) and 9
  (Display) have holdout spillover spend totalling PKR 25,593
  (1.25% of treatment spend), 71,039 holdout impressions (1.74%
  of treatment) and 103 recorded spillover orders. Excluding
  those 2 pairs, lift reads 8.33% at iROAS 3.31 — but note
  honestly that dropping them also changes the channel mix (one
  Social and one Display pair leave), so the gap is not a pure
  contamination effect. Contamination itself biases the headline
  lift down, because the holdout partly got the treatment.
- **Reallocation (upper bounds, constant marginal iROAS):**
  shifting 25% of Video+Display spend (PKR 216,108) to Search
  gains about PKR 857,963 incremental revenue and PKR 274,548
  profit per 6-week cycle. Pausing Video+Display entirely
  changes profit by +PKR 476,188; pausing Social by
  +PKR 157,180. Search will saturate as spend rises, so treat
  these as ceilings to test toward, not promises — the right
  next step is a second holdout at the new mix.

## Definitions that decide the numbers

One row = one geo in one week. **Matched pair** = two zones with
similar baseline weekly revenue; one is **treatment** (ads on in
test weeks), the other **holdout** (ads intended off). **DiD
levels** = (treatment test mean − treatment pre mean) −
(holdout test mean − holdout pre mean), PKR per geo-week;
**counterfactual** = treatment pre mean + (holdout test −
holdout pre); **lift %** = DiD ÷ counterfactual. **Ratio DiD** =
(treatment test/pre) ÷ (holdout test/pre) − 1. **Incremental
revenue** = DiD × treatment geos × test weeks. **iROAS** =
incremental revenue ÷ treatment spend; **incremental profit** =
gross margin (32%, stated assumption) × incremental revenue −
spend; **break-even iROAS** = 1 ÷ margin = 3.13. **Pair CI** =
mean pair DiD ± t(9 df) × SE across pairs. **Synthetic control**
= non-negative donor weights summing to 1 that minimise
pre-period MSE against the treated aggregate; gap in test weeks
is the estimate. **Placebo** = same DiD with a fake test window
inside the pre period. **MDE** = (z0.975 + z0.80) × design SE,
where design SE comes from pre-period pair-difference noise:
sigma_d × sqrt((1/6 + 1/8) ÷ 10). **Contamination** = any spend,
impressions or spillover orders recorded in a holdout geo during
test weeks. Quarantine priority: unknown geo → invalid week →
negative revenue → missing revenue → duplicate geo-week.

## How to run

```bash
cd src && python run_all.py
```

Requires the pinned packages in `requirements.txt` (Python 3.12).
The run regenerates the SAMPLE data (seed 67), rebuilds the
SQLite DB from `sql/00_schema.sql`, recomputes every output,
and must finish fully green, printing the check count and the
headline lift / iROAS / profit line.

## Outputs

| Path | What |
|---|---|
| `outputs/incrementality_summary_SAMPLE.json` | Machine-readable headlines |
| `outputs/pair_results_SAMPLE.csv` | DiD, lift, iROAS, profit, contamination per pair |
| `outputs/channel_results_SAMPLE.csv` | Same per channel |
| `outputs/estimator_comparison_SAMPLE.csv` | Levels / ratio / pair / synthetic / sensitivity / placebo |
| `outputs/weekly_totals_SAMPLE.csv` | Treatment vs holdout mean revenue and spend by week |
| `outputs/synthetic_control_weights_SAMPLE.csv` | Donor weights |
| `outputs/recommendations_SAMPLE.csv` | Quantified reallocation scenarios |
| `outputs/data_quality_SAMPLE.csv` | DQ rules as code, PASS/FAIL |
| `outputs/quarantine_SAMPLE.csv` | Every quarantined row with reason |
| `outputs/incrementality_workbook_SAMPLE.xlsx` | Live-formula dashboard |
| `outputs/incrementality_report_SAMPLE.pdf` | PDF report |
| `outputs/*.png` | 4 charts (weekly trend, pair lift, channel iROAS, estimators) |

## Limitations, stated plainly

- **SAMPLE synthetic data.** The lift is planted by channel, so
  this proves the measurement method works; it says nothing
  about any real market, platform or campaign.
- **One margin for everything.** 32% gross margin is a single
  stated assumption; real channel margins (returns, delivery
  subsidy, payment fees) would move break-even per channel.
- **No diminishing returns.** Reallocation gains assume marginal
  iROAS equals average iROAS; they are upper bounds until a
  second holdout at the new mix measures saturation.
- **Few clusters.** 10 pairs give a wide CI; more geos or a
  longer test would tighten it. Weekly aggregates only — no
  user-level randomisation, no view-through or cross-device
  attribution, and spillover is measured from spend/impressions,
  not from a geo-fence audit.
- **Parallel trends is an assumption,** supported here by the
  placebo check, never proven. A local shock hitting treatment
  geos during test weeks would still bias DiD.

**SAMPLE data, generated with seed 67.** No real company,
customer or campaign is described. Definitions:
`docs/method.md`; columns: `docs/data_dictionary.md`; service
tiers: `PACKAGE-NOTE.md`.
