"""Every formula that decides a P67 headline, defined once.

Design: matched geo pairs. One geo per pair is treatment (ads on in
the test period), the other is holdout (ads intended off). 8 pre
weeks, 6 test weeks. Money is PKR. SAMPLE data, seed 67.
"""
import math

import numpy as np

GROSS_MARGIN = 0.32          # stated assumption, SAMPLE company
PRE_WEEKS = 8
TEST_WEEKS = 6
Z_975 = 1.959964             # two-sided 5% significance
Z_80 = 0.841621              # 80% power
T_CRIT_DF9 = 2.262157        # t 97.5th pct, 9 df (10 pairs)


def did_levels(treat_pre, treat_test, hold_pre, hold_test):
    """Difference-in-differences, PKR per geo-week.

    Inputs are mean weekly revenue per geo in each cell.
    Returns (did, counterfactual_treat_test_mean, lift_pct).
    Zero counterfactual -> lift 0.0 (guarded, tested by hand).
    """
    did = (treat_test - treat_pre) - (hold_test - hold_pre)
    counterfactual = treat_pre + (hold_test - hold_pre)
    lift_pct = 100.0 * did / counterfactual if counterfactual else 0.0
    return did, counterfactual, lift_pct


def did_ratio_pct(treat_pre, treat_test, hold_pre, hold_test):
    """Ratio (multiplicative) DiD lift in percent; 0.0 if any
    denominator cell is zero."""
    if not treat_pre or not hold_pre or not hold_test:
        return 0.0
    return 100.0 * ((treat_test / treat_pre) / (hold_test / hold_pre) - 1.0)


def iroas(incremental_revenue, spend):
    """Incremental return on ad spend; 0.0 on zero spend."""
    return incremental_revenue / spend if spend else 0.0


def incremental_profit(incremental_revenue, spend, margin=GROSS_MARGIN):
    return incremental_revenue * margin - spend


def breakeven_iroas(margin=GROSS_MARGIN):
    return 1.0 / margin if margin else 0.0


def breakeven_lift_pct(spend_per_geo_week, counterfactual, margin=GROSS_MARGIN):
    """Lift % at which incremental gross profit exactly covers spend."""
    if not counterfactual or not margin:
        return 0.0
    return 100.0 * (spend_per_geo_week / margin) / counterfactual


def pair_summary(pair_dids):
    """Mean, SE, t and 95% CI across matched-pair DiD estimates."""
    x = np.asarray(pair_dids, dtype=float)
    n = len(x)
    mean = float(x.mean()) if n else 0.0
    sd = float(x.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n) if n else 0.0
    t_stat = mean / se if se else 0.0
    # t critical: exact table value for 9 df, normal approx otherwise.
    tcrit = T_CRIT_DF9 if n - 1 == 9 else Z_975
    return {"n_pairs": n, "mean_did": mean, "sd_did": sd, "se_did": se,
            "t_stat": t_stat, "ci_low": mean - tcrit * se,
            "ci_high": mean + tcrit * se}


def norm_cdf(z):
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def design_mde(sigma_pair_diff, n_pairs, pre_weeks=PRE_WEEKS,
               test_weeks=TEST_WEEKS):
    """Ex-ante MDE (PKR per geo-week) from pre-period pair-difference
    noise. Var(mean pair DiD) = sigma_d^2*(1/test + 1/pre)/n_pairs
    under independent weekly pair differences."""
    if not n_pairs:
        return 0.0, 0.0
    se = sigma_pair_diff * math.sqrt((1.0 / test_weeks + 1.0 / pre_weeks)
                                     / n_pairs)
    return (Z_975 + Z_80) * se, se


def approx_power(effect, se):
    """Two-sided normal-approx power at a given effect size."""
    if not se:
        return 0.0
    lam = abs(effect) / se
    return norm_cdf(lam - Z_975) + norm_cdf(-lam - Z_975)


def _project_simplex(v):
    u = np.sort(v)[::-1]
    css = np.cumsum(u) - 1.0
    rho = np.nonzero(u - css / (np.arange(len(v)) + 1) > 0)[0][-1]
    theta = css[rho] / (rho + 1.0)
    return np.maximum(v - theta, 0.0)


def synthetic_control_weights(y_pre, x_pre, iters=4000):
    """Non-negative weights summing to 1 minimising pre-period MSE
    between the treated aggregate y_pre and donor matrix x_pre
    (weeks x donors). Projected gradient, deterministic."""
    y = np.asarray(y_pre, dtype=float)
    x = np.asarray(x_pre, dtype=float)
    n = x.shape[1]
    w = np.full(n, 1.0 / n)
    lip = 2.0 * float(np.linalg.eigvalsh(x.T @ x)[-1])
    if lip <= 0:
        return w
    for _ in range(iters):
        grad = -2.0 * x.T @ (y - x @ w)
        w = _project_simplex(w - grad / lip)
    return w
