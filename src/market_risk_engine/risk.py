"""One-day VaR, Expected Shortfall, Monte Carlo, and rolling estimates."""
from dataclasses import dataclass
from typing import Dict, Tuple, Union
import numpy as np
import pandas as pd
from scipy import stats


def losses_from_pnl(pnl: Union[pd.Series, np.ndarray]) -> np.ndarray:
    return -np.asarray(pnl, dtype=float)


def historical_var_es(pnl: Union[pd.Series, np.ndarray], confidence: float) -> Tuple[float, float]:
    losses = losses_from_pnl(pnl)
    var = float(np.quantile(losses, confidence, method="linear"))
    tail = losses[losses >= var]
    return max(var, 0.0), max(float(tail.mean()), 0.0)


def parametric_var_es(pnl: Union[pd.Series, np.ndarray], confidence: float) -> Tuple[float, float]:
    values = np.asarray(pnl, dtype=float)
    mu, sigma = float(values.mean()), float(values.std(ddof=1))
    z = stats.norm.ppf(confidence)
    var = -mu + z * sigma
    es = -mu + sigma * stats.norm.pdf(z) / (1.0 - confidence)
    return max(float(var), 0.0), max(float(es), 0.0)


def monte_carlo_var_es(returns: pd.DataFrame, values: pd.Series, confidence: float, *, distribution: str = "normal", simulations: int = 30000, seed: int = 1729) -> Tuple[float, float]:
    matrix = returns.loc[:, values.index]
    mean, cov = matrix.mean().values, matrix.cov().values
    rng = np.random.default_rng(seed)
    if distribution == "normal":
        draws = rng.multivariate_normal(mean, cov, size=simulations)
    elif distribution == "student_t":
        centered = matrix - matrix.mean()
        # A common df preserves the empirical covariance via sqrt((df-2)/df).
        df = max(3.0, min(30.0, float(np.nanmean([stats.t.fit(centered[c].values)[0] for c in centered]))))
        normals = rng.multivariate_normal(np.zeros(len(mean)), cov, size=simulations)
        scale = np.sqrt((df - 2.0) / rng.chisquare(df, size=simulations))[:, None]
        draws = mean + normals * scale
    else:
        raise ValueError("distribution must be 'normal' or 'student_t'")
    pnl = draws @ values.values
    return historical_var_es(pnl, confidence)


def all_metrics(returns: pd.DataFrame, values: pd.Series, seed: int = 1729) -> pd.DataFrame:
    portfolio_pnl = returns.mul(values, axis=1).sum(axis=1)
    rows = []
    for confidence in (0.95, 0.975, 0.99):
        methods: Dict[str, Tuple[float, float]] = {
            "historical": historical_var_es(portfolio_pnl, confidence),
            "parametric": parametric_var_es(portfolio_pnl, confidence),
            "monte_carlo_normal": monte_carlo_var_es(returns, values, confidence, seed=seed),
            "monte_carlo_student_t": monte_carlo_var_es(returns, values, confidence, distribution="student_t", seed=seed),
        }
        for method, (var, es) in methods.items():
            rows.append({"method": method, "confidence": confidence, "var": var, "expected_shortfall": es, "volatility": portfolio_pnl.std(ddof=1)})
    return pd.DataFrame(rows)


def rolling_historical_risk(pnl: pd.Series, window: int, confidence: float) -> pd.DataFrame:
    rows = []
    for end in range(window, len(pnl) + 1):
        sample = pnl.iloc[end-window:end]
        var, es = historical_var_es(sample, confidence)
        rows.append({"date": pnl.index[end-1], "var": var, "expected_shortfall": es})
    return pd.DataFrame(rows).set_index("date")
