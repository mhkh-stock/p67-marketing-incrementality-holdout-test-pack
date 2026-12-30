-- P67 SAMPLE schema (SQLite). Rebuilt by src/metrics.py from the
-- raw CSVs; the .db is rebuildable and not shipped.
DROP TABLE IF EXISTS geo_master;
DROP TABLE IF EXISTS weekly_geo;
DROP TABLE IF EXISTS quarantine;

CREATE TABLE geo_master (
    geo_id TEXT PRIMARY KEY,
    pair_id INTEGER NOT NULL,
    geo_name TEXT NOT NULL,
    assignment TEXT NOT NULL CHECK (assignment IN ('treatment', 'holdout')),
    channel TEXT NOT NULL,
    baseline_weekly_revenue_pkr REAL NOT NULL,
    avg_order_value_pkr REAL NOT NULL,
    planted_lift_pct REAL NOT NULL,
    planned_spend_rate_pct REAL NOT NULL
);

-- Clean rows only: one row per geo-week, defects quarantined.
CREATE TABLE weekly_geo (
    geo_id TEXT NOT NULL REFERENCES geo_master (geo_id),
    week_start TEXT NOT NULL,
    week_index INTEGER NOT NULL,
    period TEXT NOT NULL CHECK (period IN ('pre', 'test')),
    assignment TEXT NOT NULL,
    revenue_pkr REAL NOT NULL,
    orders INTEGER NOT NULL,
    sessions INTEGER NOT NULL,
    ad_spend_pkr REAL NOT NULL,
    impressions INTEGER NOT NULL,
    clicks INTEGER NOT NULL,
    spillover_orders INTEGER NOT NULL,
    PRIMARY KEY (geo_id, week_start)
);

CREATE TABLE quarantine (
    geo_id TEXT,
    week_start TEXT,
    week_index INTEGER,
    period TEXT,
    assignment TEXT,
    revenue_pkr REAL,
    orders INTEGER,
    sessions INTEGER,
    ad_spend_pkr REAL,
    impressions INTEGER,
    clicks INTEGER,
    spillover_orders INTEGER,
    quarantine_reason TEXT NOT NULL
);
