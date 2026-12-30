-- Headline DiD cells, spend, contamination and placebo, recomputed
-- in SQL against the SQLite DB. One row, named columns.
WITH cells AS (
    SELECT
        AVG(CASE WHEN assignment = 'treatment' AND period = 'pre'
                 THEN revenue_pkr END) AS treat_pre,
        AVG(CASE WHEN assignment = 'treatment' AND period = 'test'
                 THEN revenue_pkr END) AS treat_test,
        AVG(CASE WHEN assignment = 'holdout' AND period = 'pre'
                 THEN revenue_pkr END) AS hold_pre,
        AVG(CASE WHEN assignment = 'holdout' AND period = 'test'
                 THEN revenue_pkr END) AS hold_test,
        AVG(CASE WHEN assignment = 'treatment' AND week_index <= 4
                 THEN revenue_pkr END) AS treat_pre_early,
        AVG(CASE WHEN assignment = 'treatment' AND week_index BETWEEN 5 AND 8
                 THEN revenue_pkr END) AS treat_pre_late,
        AVG(CASE WHEN assignment = 'holdout' AND week_index <= 4
                 THEN revenue_pkr END) AS hold_pre_early,
        AVG(CASE WHEN assignment = 'holdout' AND week_index BETWEEN 5 AND 8
                 THEN revenue_pkr END) AS hold_pre_late,
        SUM(CASE WHEN assignment = 'treatment' AND period = 'test'
                 THEN ad_spend_pkr ELSE 0 END) AS treatment_spend,
        SUM(CASE WHEN assignment = 'holdout' AND period = 'test'
                 THEN ad_spend_pkr ELSE 0 END) AS holdout_spend,
        SUM(CASE WHEN assignment = 'holdout' AND period = 'test'
                 THEN impressions ELSE 0 END) AS holdout_impressions,
        SUM(CASE WHEN assignment = 'treatment' AND period = 'test'
                 THEN impressions ELSE 0 END) AS treatment_impressions,
        SUM(spillover_orders) AS spillover_orders,
        COUNT(*) AS clean_rows,
        SUM(revenue_pkr) AS total_revenue
    FROM weekly_geo
)
SELECT *,
    (treat_test - treat_pre) - (hold_test - hold_pre) AS did_per_geo_week,
    treat_pre + (hold_test - hold_pre) AS counterfactual_per_geo_week,
    (treat_pre_late - treat_pre_early)
        - (hold_pre_late - hold_pre_early) AS placebo_did_per_geo_week
FROM cells;
