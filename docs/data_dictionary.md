# Data dictionary — P67 (SAMPLE)

Money is PKR. Week starts are Mondays. One row = one geo-week
unless stated.

## Inputs (data/raw/)

### geo_master_SAMPLE.csv (20 rows, one per geo)
| Column | Meaning |
|---|---|
| geo_id | GEO-01..GEO-20 |
| pair_id | Matched pair 1-10 |
| geo_name | Fictional delivery-zone name |
| assignment | treatment / holdout |
| channel | Channel run in the pair's treatment geo |
| baseline_weekly_revenue_pkr | Generator baseline (SAMPLE truth) |
| avg_order_value_pkr | Generator AOV assumption |
| planted_lift_pct | Planted true lift for the channel (SAMPLE truth, stated openly) |
| planned_spend_rate_pct | Planned spend as % of baseline |

### weekly_geo_SAMPLE.csv (320 raw rows incl. 40 planted defects)
| Column | Meaning |
|---|---|
| geo_id | Geo (unknown ids are quarantined) |
| week_start | Monday date; valid window 2026-09-07..2026-12-07 |
| week_index | 1-14 (1-8 pre, 9-14 test) |
| period | pre / test |
| assignment | treatment / holdout |
| revenue_pkr | Weekly geo revenue (missing/negative quarantined) |
| orders | Weekly orders |
| sessions | Weekly sessions |
| ad_spend_pkr | Weekly ad spend; 0 in pre, treatment-only in test except planted holdout spillover |
| impressions | Weekly ad impressions |
| clicks | Weekly ad clicks |
| spillover_orders | Orders recorded as spillover in holdout geos |

### planted_defects_SAMPLE.csv
defect_type, planted_count — ledger the quarantine must match.

## Outputs (outputs/)
| File | Contents |
|---|---|
| incrementality_summary_SAMPLE.json | All headlines: DiD cells, lift, iROAS, profit, CI, placebo, synthetic control, sensitivity, power/MDE, contamination, channels, reallocation, check count |
| pair_results_SAMPLE.csv | Per pair: cell means, DiD, counterfactual, lift %, incremental revenue, spend (treatment + holdout), iROAS, profit, contaminated flag |
| channel_results_SAMPLE.csv | Per channel: pairs, DiD, lift % (levels + ratio), incremental revenue, spend, iROAS, profit, profitable flag |
| estimator_comparison_SAMPLE.csv | Levels / ratio / pair mean / synthetic / excl-contaminated / placebo: DiD, lift %, incremental revenue, iROAS |
| weekly_totals_SAMPLE.csv | Per week: treatment/holdout mean revenue, spend, gap |
| synthetic_control_weights_SAMPLE.csv | Donor geo, weight, pair, channel |
| recommendations_SAMPLE.csv | Scenario, spend moved, expected revenue/profit change, basis |
| data_quality_SAMPLE.csv | DQ rule, PASS/FAIL, detail |
| quarantine_SAMPLE.csv | Every quarantined raw row + quarantine_reason |
| incrementality_workbook_SAMPLE.xlsx | Dashboard (live formulas) + PairResults/Channels/Weekly/Estimators |
| incrementality_report_SAMPLE.pdf | PDF report |
| *.png (4) | Weekly trend, pair lift, channel iROAS vs break-even, estimator comparison |

## Definitions
DiD, counterfactual, lift %, iROAS, break-even, MDE, placebo and
contamination are defined in `docs/method.md` and the README.
Gross margin assumption: 32% (SAMPLE).
