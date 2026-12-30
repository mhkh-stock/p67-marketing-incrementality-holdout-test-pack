-- Per-pair DiD and per-channel spend, recomputed in SQL.
-- Result set 1: one row per matched pair.
WITH pair_cells AS (
    SELECT m.pair_id, m.channel,
        AVG(CASE WHEN w.assignment = 'treatment' AND w.period = 'pre'
                 THEN w.revenue_pkr END) AS treat_pre,
        AVG(CASE WHEN w.assignment = 'treatment' AND w.period = 'test'
                 THEN w.revenue_pkr END) AS treat_test,
        AVG(CASE WHEN w.assignment = 'holdout' AND w.period = 'pre'
                 THEN w.revenue_pkr END) AS hold_pre,
        AVG(CASE WHEN w.assignment = 'holdout' AND w.period = 'test'
                 THEN w.revenue_pkr END) AS hold_test,
        SUM(CASE WHEN w.assignment = 'treatment' AND w.period = 'test'
                 THEN w.ad_spend_pkr ELSE 0 END) AS treatment_spend,
        SUM(CASE WHEN w.assignment = 'holdout' AND w.period = 'test'
                 THEN w.ad_spend_pkr ELSE 0 END) AS holdout_spend
    FROM weekly_geo w
    JOIN geo_master m ON m.geo_id = w.geo_id
    GROUP BY m.pair_id, m.channel
)
SELECT pair_id, channel, treat_pre, treat_test, hold_pre, hold_test,
    (treat_test - treat_pre) - (hold_test - hold_pre) AS did_per_geo_week,
    treat_pre + (hold_test - hold_pre) AS counterfactual_per_geo_week,
    treatment_spend, holdout_spend
FROM pair_cells
ORDER BY pair_id;
