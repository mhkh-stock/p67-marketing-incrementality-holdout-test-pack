# Method — P67 Marketing Incrementality & Holdout Test (SAMPLE)

## Design

10 matched geo pairs. Pairs are matched on baseline weekly
revenue (treatment/holdout baseline ratio 0.97-1.03 in the SAMPLE
generator). One geo per pair is treatment, the other holdout.
8 pre weeks: no campaign anywhere. 6 test weeks: treatment geos
run ads in their pair's channel (Search x3 pairs, Social x3,
Video x2, Display x2); holdout geos are intended to see no ads.
Assignment is fixed for the whole test; there is no crossover.

Why geo holdout: it measures total causal lift on revenue,
including view-through and cross-device effects that click
attribution misses, at the cost of fewer, larger clusters.

## Estimators (all reported, headline first)

1. **DiD levels (headline).** (T_test - T_pre) - (H_test - H_pre)
   on mean weekly revenue per geo, PKR per geo-week. Lift % =
   DiD / counterfactual, counterfactual = T_pre + (H_test -
   H_pre). Incremental revenue = DiD x treatment geos x test
   weeks.
2. **DiD ratio.** (T_test/T_pre) / (H_test/H_pre) - 1. Robust to
   proportional rather than additive shocks; reported because
   the two disagree when baselines differ.
3. **Matched-pair mean + t CI.** DiD computed inside each pair,
   then mean, SE = sd(pair DiDs)/sqrt(10), 95% CI with t(9 df) =
   2.262. This treats the pair as the cluster, which is the
   honest unit of randomisation. With equal pair weights the
   pair mean equals headline DiD; the CI is the added value.
4. **Synthetic control.** Non-negative weights over the 10
   holdout donor geos, summing to 1, minimising pre-period MSE
   against the treated aggregate mean (projected gradient,
   deterministic, `src/incrementality_model.py`). Test-period
   gap = estimate; pre-period RMSE states fit quality. A large
   pre-RMSE or one dominant donor would warn against trusting it.
5. **Sensitivity: exclude contaminated pairs.** Recompute DiD on
   clean pairs only. Warning stated wherever used: dropping
   pairs changes channel mix, so this is a sensitivity, not a
   corrected headline.
6. **Placebo.** Same DiD with a fake test window inside the pre
   period (weeks 5-8 vs 1-4). A placebo near the headline would
   kill the parallel-trends story; a placebo near zero supports
   it without proving it.

## Money maths

- iROAS = incremental revenue / treatment test spend.
- Incremental profit = gross margin x incremental revenue -
  spend. Margin 32% is a stated SAMPLE assumption, one number
  for all channels.
- Break-even iROAS = 1 / margin = 3.125. Break-even lift =
  (spend per geo-week / margin) / counterfactual.
- Reallocation scenarios assume marginal iROAS = average iROAS
  per channel (constant returns). They are upper bounds;
  saturation is exactly what a follow-up holdout at the new mix
  would measure.

## Power / MDE

Ex-ante, from the pre period only: sigma_d = pooled SD of weekly
pair differences (treatment - holdout revenue) around each pair's
pre mean. Design SE = sigma_d x sqrt((1/test_weeks + 1/pre_weeks)
 / n_pairs). MDE = (1.959964 + 0.841621) x design SE (5%
two-sided, 80% power). Approx power at the observed effect uses
the normal approximation. Note the design SE assumes independent
weekly pair differences; the pair-cluster CI in estimator 3 makes
no such assumption and is wider when lift is heterogeneous.

## Contamination / spillover

Any ad spend, impressions or spillover orders in a holdout geo
during test weeks is flagged as contamination, quantified as a
share of treatment spend/impressions, and the affected pairs are
named. Contamination biases DiD toward zero (the holdout partly
receives treatment), so a contaminated read-out understates
lift. In the SAMPLE, pairs 4 and 9 are planted contaminated.

## Data quality

Quarantine priority: unknown geo -> invalid week (outside the 14
valid Mondays) -> negative revenue -> missing revenue ->
duplicate geo-week (first clean copy kept). Rules run as code
over every raw row (`src/data_quality.py`); raw = clean +
quarantine must reconcile and quarantine counts must match the
planted-defect ledger in the SAMPLE.

## Verification

Headlines three ways: pandas (`src/metrics.py`), SQL in `sql/`
against the SQLite DB, dict-loop over raw CSVs
(`src/checks.py`). Hand-computed variants cover DiD/ratio
arithmetic, zero denominators, iROAS/break-even, pair SE/CI,
MDE, power at zero effect, and synthetic-control donor
selection. Workbook Dashboard cells are live formulas; docs
headline numbers are machine-checked against the summary JSON.

## Limits

SAMPLE synthetic data with planted lift — method proof, not a
market fact. Parallel trends assumed, placebo-supported, never
proven. 10 clusters = wide CI. Single margin assumption. No
diminishing-returns curve. Weekly aggregates; no user-level
randomisation. Spillover measured from spend/impressions, not a
geo-fence audit. Real delivery must replace margin, revenue
definition and windows with the client's confirmed definitions.
