"""Position valuation and portfolio P&L."""
from typing import Any, Dict
import pandas as pd


def position_values(config: Dict[str, Any], prices: pd.DataFrame) -> pd.Series:
    latest = prices.iloc[-1]
    values = {}
    for p in config["positions"]:
        value = float(p["market_value"]) if "market_value" in p else float(p["quantity"]) * float(latest[p["instrument"]])
        values[p["instrument"]] = value
    return pd.Series(values, name="market_value")


def pnl_from_returns(returns: pd.DataFrame, values: pd.Series) -> pd.DataFrame:
    aligned = returns.loc[:, values.index]
    return aligned.mul(values, axis=1)


def portfolio_weights(values: pd.Series) -> pd.Series:
    gross = values.abs().sum()
    if gross <= 0:
        raise ValueError("Gross portfolio value must be positive")
    return values / gross
