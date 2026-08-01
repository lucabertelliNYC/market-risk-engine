"""Configurable hypothetical and historical stress scenarios."""
from typing import Any, Dict
import numpy as np
import pandas as pd


def hypothetical_stress(config: Dict[str, Any], values: pd.Series, returns: pd.DataFrame) -> pd.DataFrame:
    asset = {p["instrument"]: p["asset_class"] for p in config["positions"]}
    rows = []
    for scenario, shocks in config["stress_scenarios"].items():
        if "parallel_rate_bp" in shocks:
            bp = float(shocks["parallel_rate_bp"])
            duration = {p["instrument"]: float(p.get("duration", 0.0)) for p in config["positions"]}
            position_losses = pd.Series({instrument: value * duration[instrument] * bp / 10000.0 for instrument, value in values.items()})
        elif "correlation_multiplier" in shocks:
            multiplier = float(shocks["correlation_multiplier"])
            corr = returns.corr().values
            stressed_corr = np.eye(len(corr)) + multiplier * (corr - np.eye(len(corr)))
            stressed_corr = np.clip(stressed_corr, -0.99, 0.99)
            np.fill_diagonal(stressed_corr, 1.0)
            vols = returns.std().values
            cov = np.diag(vols) @ stressed_corr @ np.diag(vols)
            base = np.sqrt(values.values @ returns.cov().values @ values.values)
            stressed = np.sqrt(max(values.values @ cov @ values.values, 0.0))
            total_loss = max(stressed-base, 0.0) * 2.326
            shares = values.abs() / values.abs().sum()
            position_losses = shares * total_loss
        else:
            position_losses = pd.Series(index=values.index, dtype=float)
            for instrument, value in values.items():
                shock = shocks.get(instrument, shocks.get(asset[instrument], 0.0))
                position_losses.loc[instrument] = -value * float(shock)
        for instrument, loss in position_losses.items():
            rows.append({"scenario": scenario, "instrument": instrument, "asset_class": asset[instrument], "loss": float(loss)})
    return pd.DataFrame(rows)


def historical_stress(config: Dict[str, Any], prices: pd.DataFrame, values: pd.Series) -> pd.DataFrame:
    asset = {p["instrument"]: p["asset_class"] for p in config["positions"]}
    rows = []
    for scenario, (start, end) in config["historical_periods"].items():
        window = prices.loc[pd.Timestamp(start):pd.Timestamp(end)]
        if len(window) < 2:
            continue
        shocks = window.iloc[-1] / window.iloc[0] - 1.0
        for instrument in values.index:
            rows.append({"scenario": scenario, "instrument": instrument, "asset_class": asset[instrument], "loss": float(-values[instrument]*shocks[instrument])})
    return pd.DataFrame(rows)
