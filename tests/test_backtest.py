import numpy as np
import pandas as pd
from market_risk_engine.backtest import christoffersen_test, kupiec_test, rolling_backtest


def test_kupiec_manual_likelihood_ratio():
    x = np.array([1] + [0]*99)
    result = kupiec_test(x, .99)
    assert result["observed"] == 1
    assert np.isclose(result["statistic"], 0.0, atol=1e-12)
    assert np.isclose(result["p_value"], 1.0)


def test_christoffersen_detects_transitions():
    result = christoffersen_test(np.array([0,0,1,1,0]))
    assert (result["n00"],result["n01"],result["n10"],result["n11"]) == (1,1,1,1)
    assert 0 <= result["p_value"] <= 1


def test_rolling_backtest_has_no_lookahead():
    pnl = pd.Series([0.0]*20 + [-1000.0], index=pd.date_range("2024-01-01", periods=21))
    detail, _ = rolling_backtest(pnl, window=20, confidence=.99, days=1)
    assert (detail["training_end"] < detail["date"]).all()
    assert (detail["var"] == 0).all()
    assert (detail["violation"] == 1).all()


def test_rolling_backtest_includes_monte_carlo_when_factors_supplied():
    rng = np.random.default_rng(9)
    factors = pd.DataFrame(rng.normal(0,.01,(31,2)), index=pd.date_range("2024-01-01", periods=31), columns=["A","B"])
    values = pd.Series({"A":1000.0,"B":500.0})
    pnl = factors.mul(values).sum(axis=1)
    detail, summary = rolling_backtest(pnl, window=20, days=2, factor_returns=factors, values=values, seed=1)
    assert "monte_carlo_normal" in set(detail.method)
    assert "monte_carlo_normal" in set(summary.method)
    assert (detail.training_end < detail.date).all()
