"""Strictly out-of-sample rolling VaR backtesting and coverage diagnostics."""
from typing import Callable, Dict, Tuple
import numpy as np
import pandas as pd
from scipy.stats import chi2
from .risk import historical_var_es, parametric_var_es, monte_carlo_var_es


def _xlogy_count(count: int, probability: float) -> float:
    if count == 0:
        return 0.0
    if probability <= 0.0:
        return -np.inf
    return count * np.log(probability)


def kupiec_test(violations, confidence: float) -> Dict[str, float]:
    x = np.asarray(violations, dtype=int)
    n, observed = len(x), int(x.sum())
    if n == 0:
        raise ValueError("At least one backtest observation is required")
    p = 1.0 - confidence
    phat = observed / n
    ll_null = _xlogy_count(observed, p) + _xlogy_count(n-observed, 1-p)
    ll_alt = _xlogy_count(observed, phat) + _xlogy_count(n-observed, 1-phat)
    lr = max(0.0, -2.0 * (ll_null - ll_alt))
    return {"statistic": lr, "p_value": float(chi2.sf(lr, 1)), "observed": observed, "expected": n*p, "violation_rate": phat}


def christoffersen_test(violations) -> Dict[str, float]:
    x = np.asarray(violations, dtype=int)
    if len(x) < 2:
        raise ValueError("At least two observations are required")
    n00 = int(((x[:-1] == 0) & (x[1:] == 0)).sum())
    n01 = int(((x[:-1] == 0) & (x[1:] == 1)).sum())
    n10 = int(((x[:-1] == 1) & (x[1:] == 0)).sum())
    n11 = int(((x[:-1] == 1) & (x[1:] == 1)).sum())
    pi01 = n01 / (n00+n01) if n00+n01 else 0.0
    pi11 = n11 / (n10+n11) if n10+n11 else 0.0
    pi = (n01+n11) / (n00+n01+n10+n11)
    ll_ind = sum((_xlogy_count(n00, 1-pi01), _xlogy_count(n01, pi01), _xlogy_count(n10, 1-pi11), _xlogy_count(n11, pi11)))
    ll_iid = _xlogy_count(n00+n10, 1-pi) + _xlogy_count(n01+n11, pi)
    lr = max(0.0, -2.0 * (ll_iid - ll_ind))
    return {"statistic": lr, "p_value": float(chi2.sf(lr, 1)), "n00": n00, "n01": n01, "n10": n10, "n11": n11}


def rolling_backtest(pnl: pd.Series, window: int = 500, confidence: float = 0.99, days: int = 250, factor_returns: pd.DataFrame = None, values: pd.Series = None, seed: int = 1729) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Forecast day t only from observations [t-window, t), preventing leakage."""
    estimators: Dict[str, Callable] = {"historical": historical_var_es, "parametric": parametric_var_es}
    start = max(window, len(pnl)-days)
    rows = []
    for i in range(start, len(pnl)):
        training = pnl.iloc[i-window:i]
        for method, estimator in estimators.items():
            var, _ = estimator(training, confidence)
            loss = -float(pnl.iloc[i])
            rows.append({"date": pnl.index[i], "method": method, "var": var, "loss": loss, "violation": int(loss > var), "training_end": pnl.index[i-1]})
        if factor_returns is not None and values is not None:
            training_factors = factor_returns.loc[training.index, values.index]
            var, _ = monte_carlo_var_es(training_factors, values, confidence, simulations=5000, seed=seed+i)
            loss = -float(pnl.iloc[i])
            rows.append({"date": pnl.index[i], "method": "monte_carlo_normal", "var": var, "loss": loss, "violation": int(loss > var), "training_end": pnl.index[i-1]})
    detail = pd.DataFrame(rows)
    summaries = []
    for method, group in detail.groupby("method"):
        kup = kupiec_test(group["violation"], confidence)
        if len(group) >= 2:
            ind = christoffersen_test(group["violation"])
            cc = kup["statistic"] + ind["statistic"]
            cc_p = float(chi2.sf(cc, 2))
        else:
            ind = {"statistic": np.nan, "p_value": np.nan, "n11": 0}
            cc, cc_p = np.nan, np.nan
        summaries.append({"method": method, "confidence": confidence, **{f"kupiec_{k}": v for k,v in kup.items()}, "independence_statistic": ind["statistic"], "independence_p_value": ind["p_value"], "conditional_coverage_statistic": cc, "conditional_coverage_p_value": cc_p, "clustered_violations": ind["n11"]})
    return detail, pd.DataFrame(summaries)
