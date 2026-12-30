# Data (SAMPLE)

All files here are synthetic SAMPLE data for the fictional Okara
Fresh & Home Online, generated deterministically by
`src/generate_data.py` (seed 67). No real customer, order or
campaign is described.

- `raw/geo_master_SAMPLE.csv` — 20 SAMPLE delivery zones in 10
  matched pairs (one treatment, one holdout per pair) with
  channel, baseline weekly revenue, average order value, planted
  lift and planned spend rate.
- `raw/weekly_geo_SAMPLE.csv` — 320 raw geo-week rows: 280 clean
  (20 geos x 14 weeks) plus 40 planted defective rows. Columns:
  revenue, orders, sessions, ad spend, impressions, clicks,
  spillover orders.
- `raw/planted_defects_SAMPLE.csv` — ledger of planted defect
  counts; the quarantine must match it exactly.
- `processed/okara_SAMPLE.db` — SQLite database rebuilt by the
  pipeline from `sql/00_schema.sql`; rebuildable and not shipped
  (gitignored).

Week starts are Mondays, 2026-09-07 to 2026-12-07 (8 pre weeks,
then 6 test weeks). Money is PKR. Definitions:
`../docs/method.md`; columns: `../docs/data_dictionary.md`.
