# P67 — Package Note (Fiverr-ready)

**Gig title:** I will measure your true ad incrementality with a
geo holdout test — difference-in-differences lift, iROAS vs
break-even by channel, placebo and contamination checks, verified
three ways

**What the client gets:** from their weekly geo-level revenue and
ad-spend export (treatment and holdout areas, pre and test
periods): DiD lift in levels and ratio form, matched-pair
estimate with confidence interval, synthetic-control estimate,
pre-period placebo/pre-trend check, design power/MDE so they know
what effect size the test could even see, iROAS and incremental
profit against their real margin, break-even lift, holdout
contamination/spillover audit with an exclusion sensitivity,
channel and pair cuts, quantified spend-reallocation scenarios
with assumptions stated, and a data-quality quarantine — as a
live-formula Excel workbook, a PDF report, tidy CSVs, SQL that
recomputes every headline, and a rerunnable pipeline with a
verification suite.

**Honest note (in the repo, stated plainly):** this is a sample
delivery on synthetic data — Okara Fresh & Home Online, a
fictional retailer, 10 matched geo pairs over 8 pre + 6 test
weeks (seed 67), planted lift by channel, planted contamination
and defects stated openly. The skill and method are real, the
company is not. The sample proves the method works: 40 defective
rows quarantined, headline lift 7.00% recovered by three
estimators within 0.04 points, placebo 0.64%, contamination in
2 pairs found and priced, and the uncomfortable answer delivered
plainly — iROAS 2.78 against break-even 3.13, with only Search
profitable.

## Tiers (Hashir's band)

| Tier | Price | Delivery | Includes |
|---|---|---|---|
| Basic | $20 | 2 days | Holdout read-out from the client's geo export: DiD lift (levels + ratio), iROAS vs break-even at their margin, tidy CSVs, definitions sheet, reconciliation check |
| Standard | $65 | 4 days | Everything in Basic + matched-pair CI, placebo/pre-trend check, power/MDE, channel and pair cuts, contamination audit, live-formula Excel workbook, PDF report + charts, SQL recomputation of headlines |
| Premium | $140 | 6 days | Everything in Standard + synthetic-control estimate, exclusion sensitivities, quantified reallocation scenarios, next-test design (geo count, duration, MDE target), data-quality quarantine rules as code, rerunnable pipeline + verification suite for the next read-out, and 1 revision round |

**What's NOT included:** running the ads or setting up geo
targeting in the ad platform — work runs on exports the client
provides; user-level attribution modelling (MMM, multi-touch);
a guarantee that reallocation gains repeat exactly (saturation
must be re-measured); creative or landing-page work.

**Delivery time note:** counts from the day the client shares the
weekly geo revenue/spend extract and confirms the definitions
that decide the numbers — revenue definition (gross/net of
returns), margin, treatment/holdout assignment, pre/test
windows — not from order placement.

**Proof this service works:** this repo's SAMPLE — raw = clean +
quarantine reconciles exactly, headlines recomputed independently
by dict-loop, SQL and pandas, every pair and channel row checked,
hand-computed variant inputs (DiD arithmetic, zero denominators,
iROAS/break-even, MDE, power, synthetic control) checked,
workbook formulas live, headline numbers in the docs
machine-checked against the computed summary, data-quality rules
as code over every raw row.
