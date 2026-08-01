"""Euler component VaR and concentration analytics."""
import numpy as np
import pandas as pd
from scipy.stats import norm


def parametric_component_var(returns: pd.DataFrame, values: pd.Series, confidence: float = 0.99) -> pd.DataFrame:
    r = returns.loc[:, values.index]
    cov = r.cov().values
    v = values.values.astype(float)
    sigma = float(np.sqrt(v @ cov @ v))
    if sigma == 0:
        raise ValueError("Portfolio volatility must be positive")
    z = float(norm.ppf(confidence))
    marginal = z * (cov @ v) / sigma
    component = v * marginal
    total = float(component.sum())
    result = pd.DataFrame({"instrument": values.index, "market_value": v, "marginal_var": marginal, "component_var": component})
    result["component_share"] = result["component_var"] / total if total else 0.0
    result.attrs["portfolio_var_zero_mean"] = z * sigma
    result.attrs["reconciliation_error"] = total - z * sigma
    return result


def aggregate_asset_class(attribution: pd.DataFrame, config: dict) -> pd.DataFrame:
    mapping = {p["instrument"]: p["asset_class"] for p in config["positions"]}
    out = attribution.assign(asset_class=attribution["instrument"].map(mapping))
    return out.groupby("asset_class", as_index=False)[["market_value", "component_var"]].sum()


def risk_concentration(attribution: pd.DataFrame) -> float:
    positive = attribution["component_var"].clip(lower=0)
    return float(positive.max() / positive.sum()) if positive.sum() else 0.0
