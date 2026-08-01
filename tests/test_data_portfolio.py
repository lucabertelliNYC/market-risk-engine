import numpy as np
import pandas as pd
from market_risk_engine.data import calculate_returns, clean_prices
from market_risk_engine.portfolio import pnl_from_returns


def test_returns_and_pnl_manual_benchmark():
    prices = pd.DataFrame({"A":[100.0,110.0,99.0],"B":[50.0,50.0,55.0]}, index=pd.date_range("2024-01-01", periods=3))
    returns = calculate_returns(prices)
    np.testing.assert_allclose(returns.iloc[0], [0.10,0.0])
    np.testing.assert_allclose(returns.iloc[1], [-0.10,0.10])
    pnl = pnl_from_returns(returns, pd.Series({"A":1000.0,"B":-500.0}))
    np.testing.assert_allclose(pnl.sum(axis=1), [100.0,-150.0])


def test_clean_prices_forward_fill_only_and_duplicates():
    raw = pd.DataFrame({"date":["2024-01-01","2024-01-01","2024-01-02","2024-01-02"],"instrument":["A","A","A","B"],"price":[9,10,11,20]})
    out = clean_prices(raw, {"positions":[{"instrument":"A"},{"instrument":"B"}]})
    assert list(out.index) == [pd.Timestamp("2024-01-02")]
    assert out.iloc[0].to_dict() == {"A":11,"B":20}
