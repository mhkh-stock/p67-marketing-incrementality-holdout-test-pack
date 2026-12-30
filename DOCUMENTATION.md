# P67 — Documentation

Marketing Incrementality & Holdout Test Pack, SAMPLE delivery on
synthetic data for the fictional Okara Fresh & Home Online
(seed 67). Never claimed as real client work.

## What it does

1. **Generates** deterministic SAMPLE data (`src/generate_data.py`):
   10 matched geo pairs x 14 weeks (8 pre, 6 test), planted lift
   by channel (Search 12%, Social 8%, Video 5%, Display 3.5%),
   spend 2.2-3.0% of baseline, holdout contamination in pairs 4
   and 9, and 40 planted defective raw rows.
2. **Cleans and loads** (`src/metrics.py`): quarantine by priority
   (unknown geo -> invalid week -> negative revenue -> missing
   revenue -> duplicate geo-week), SQLite DB built from
   `sql/00_schema.sql` (rebuildable, not shipped).
3. **Measures** DiD lift (levels + ratio), matched-pair mean with
   t CI, synthetic control over holdout donors, pre-period
   placebo, design power/MDE from pre-period pair noise, iROAS
   and incremental profit at a stated 32% margin, contamination
   and an exclusion sensitivity, channel/pair cuts and
   reallocation scenarios. All formulas live once in
   `src/incrementality_model.py`.
4. **Reports**: summary JSON, tidy CSVs, 4 charts, a live-formula
   Excel workbook (Dashboard formulas over PairResults) and a PDF
   report in `outputs/`.
5. **Verifies** (`src/checks.py`): independent dict-loop
   recomputation from the raw CSVs, SQL recomputation against the
   SQLite DB, workbook formula checks, hand-computed variant
   inputs, and docs numbers machine-checked against the summary.

## How to run

```bash
cd src && python run_all.py
```

Requires the pinned packages in `requirements.txt` (Python 3.12).
The run must finish fully green; it prints the check count and
the headline lift / iROAS / profit line.

## Key files

| Path | What |
|---|---|
| `src/incrementality_model.py` | Every formula that decides a headline, defined once |
| `sql/` | Schema + DiD headline / pair / quarantine recomputation |
| `docs/method.md` | Design, estimators, formulas, limits |
| `docs/data_dictionary.md` | Every input and output column |
| `outputs/incrementality_summary_SAMPLE.json` | Machine-readable headlines |
| `PACKAGE-NOTE.md` | Fiverr-ready tiers ($20 / $65 / $140) |

## Adapting to real client data

Replace the two raw CSVs with the client's geo master and weekly
geo revenue/spend extract in the same shape, confirm definitions
(revenue gross/net, margin, assignment, pre/test windows), and
rerun. The quarantine rules, estimators, placebo/MDE checks,
contamination audit and verification suite carry over unchanged;
planted-pattern statements in the README must be removed for a
real delivery, and the margin must be the client's real margin,
not the 32% SAMPLE assumption.
