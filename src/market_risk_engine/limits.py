"""Demonstrative internal risk limits; these are not regulatory limits."""
from typing import Any, Dict
import pandas as pd
from .attribution import risk_concentration


def evaluate_limits(as_of: pd.Timestamp, config: Dict[str, Any], values: pd.Series, metrics: pd.DataFrame, stress: pd.DataFrame, attribution: pd.DataFrame) -> pd.DataFrame:
    gross = float(values.abs().sum())
    limits = config["limits"]
    hs99 = metrics[(metrics.method == "historical") & (metrics.confidence == 0.99)].iloc[0]
    hs975 = metrics[(metrics.method == "historical") & (metrics.confidence == 0.975)].iloc[0]
    asset_map = {p["instrument"]: p["asset_class"] for p in config["positions"]}
    asset_exposure = values.abs().groupby(pd.Series(asset_map)).sum() / gross
    fx_exposure = values[[i for i in values.index if asset_map[i] == "FX"]].abs().sum() / gross
    scenario_losses = stress.groupby("scenario")["loss"].sum().clip(lower=0) / gross
    checks = [
        ("portfolio_var_99", hs99["var"]/gross, limits["portfolio_var_99"]),
        ("expected_shortfall_975", hs975["expected_shortfall"]/gross, limits["expected_shortfall_975"]),
        ("stress_loss", scenario_losses.max(), limits["stress_loss"]),
        ("concentration", risk_concentration(attribution), limits["concentration"]),
        ("asset_class_exposure", asset_exposure.max(), limits["asset_class_exposure"]),
        ("fx_exposure", fx_exposure, limits["fx_exposure"]),
    ]
    return pd.DataFrame([{"date": pd.Timestamp(as_of).date().isoformat(), "metric": metric, "value": float(value), "limit_value": float(limit), "status": "BREACH" if value > limit else "OK"} for metric, value, limit in checks])
