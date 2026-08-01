import numpy as np
import pandas as pd
from scipy.stats import norm
from market_risk_engine.risk import historical_var_es, parametric_var_es, monte_carlo_var_es


def test_historical_var_es_controlled_dataset():
    pnl = np.array([-10,-5,0,5,10], dtype=float)
    var, es = historical_var_es(pnl, .8)
    assert np.isclose(var, 6.0)
    assert np.isclose(es, 10.0)


def test_parametric_matches_independent_manual_formula():
    pnl = np.array([-2,-1,0,1,2], dtype=float)
    confidence = .95
    var, es = parametric_var_es(pnl, confidence)
    sigma = np.std(pnl, ddof=1)
    assert np.isclose(var, norm.ppf(confidence)*sigma)
    assert np.isclose(es, sigma*norm.pdf(norm.ppf(confidence))/(1-confidence))


def test_monte_carlo_is_reproducible():
    rng = np.random.default_rng(1)
    returns = pd.DataFrame(rng.normal(0,.01,(1000,2)), columns=["A","B"])
    values = pd.Series({"A":1000.0,"B":500.0})
    first = monte_carlo_var_es(returns, values, .99, simulations=5000, seed=42)
    second = monte_carlo_var_es(returns, values, .99, simulations=5000, seed=42)
    assert first == second
