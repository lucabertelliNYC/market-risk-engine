"""End-to-end command-line orchestration."""
import argparse
import json
from pathlib import Path
from typing import Any, Dict
import pandas as pd
from .attribution import aggregate_asset_class, parametric_component_var
from .backtest import rolling_backtest
from .config import PROJECT_ROOT, load_config
from .data import calculate_returns, download_prices
from .database import connect, write_frame
from .limits import evaluate_limits
from .portfolio import pnl_from_returns, position_values
from .risk import all_metrics, rolling_historical_risk
from .stress import historical_stress, hypothetical_stress


def run(config_path: Path = None, db_path: Path = None) -> Dict[str, Any]:
    config = load_config(config_path)
    prices, provenance = download_prices(config, PROJECT_ROOT / "data" / "raw")
    returns = calculate_returns(prices)
    values = position_values(config, prices)
    pnl = pnl_from_returns(returns, values)
    lookback = int(config["data"]["lookback_days"])
    analysis_returns = returns.tail(lookback)
    metrics = all_metrics(analysis_returns, values, seed=int(config["data"]["seed"]))
    attribution = parametric_component_var(analysis_returns, values)
    attribution["asset_class"] = attribution["instrument"].map({p["instrument"]: p["asset_class"] for p in config["positions"]})
    asset_attribution = aggregate_asset_class(attribution, config)
    stress = pd.concat([hypothetical_stress(config, values, analysis_returns), historical_stress(config, prices, values)], ignore_index=True)
    stress_totals = stress.groupby("scenario")["loss"].sum()
    stress["limit_breached"] = stress["scenario"].map((stress_totals / values.abs().sum()) > config["limits"]["stress_loss"])
    portfolio_pnl = pnl.sum(axis=1)
    detail, summary = rolling_backtest(portfolio_pnl, window=lookback, confidence=0.99, days=int(config["data"]["backtest_days"]), factor_returns=returns, values=values, seed=int(config["data"]["seed"]))
    rolling = rolling_historical_risk(portfolio_pnl, lookback, 0.99).reset_index()
    breaches = evaluate_limits(prices.index[-1], config, values, metrics, stress, attribution)
    target = db_path or PROJECT_ROOT / "data" / "database" / "market_risk.db"
    connection = connect(target)
    position_config = pd.DataFrame(config["positions"])
    instruments = position_config[["instrument", "data_symbol", "asset_class", "currency"]].copy()
    write_frame(connection, "instruments", instruments)
    write_frame(connection, "positions", position_config.assign(market_value=position_config["instrument"].map(values)))
    write_frame(connection, "market_prices", prices.rename_axis("date").reset_index().melt("date", var_name="instrument", value_name="price"))
    write_frame(connection, "risk_factor_returns", returns.rename_axis("date").reset_index().melt("date", var_name="instrument", value_name="return"))
    valuations = pnl.assign(portfolio_pnl=portfolio_pnl, portfolio_value=values.sum()+portfolio_pnl.cumsum()).rename_axis("date").reset_index()
    write_frame(connection, "portfolio_valuations", valuations)
    write_frame(connection, "risk_metrics", metrics.assign(as_of=prices.index[-1].date().isoformat()))
    write_frame(connection, "stress_results", stress)
    write_frame(connection, "limit_breaches", breaches)
    write_frame(connection, "backtest_results", detail)
    write_frame(connection, "backtest_summary", summary)
    write_frame(connection, "risk_attribution", attribution)
    write_frame(connection, "risk_attribution_asset_class", asset_attribution)
    write_frame(connection, "rolling_risk", rolling)
    correlations = analysis_returns.corr().rename_axis("instrument").reset_index().melt("instrument", var_name="other_instrument", value_name="correlation")
    write_frame(connection, "correlations", correlations)
    metadata = pd.DataFrame([{"key": "base_currency", "value": config["base_currency"]}, {"key": "data_start", "value": prices.index.min().date().isoformat()}, {"key": "data_end", "value": prices.index.max().date().isoformat()}, {"key": "lookback_days", "value": lookback}, *({"key": k, "value": v} for k,v in provenance.items())])
    write_frame(connection, "run_metadata", metadata)
    connection.commit()
    connection.close()
    processed = PROJECT_ROOT / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    prices.to_csv(processed / "prices.csv")
    returns.to_csv(processed / "returns.csv")
    manifest = {"database": str(target.relative_to(PROJECT_ROOT)), "as_of": prices.index[-1].date().isoformat(), "observations": len(returns), "gross_market_value": float(values.abs().sum()), "breaches": int((breaches.status == "BREACH").sum()), "provenance": provenance}
    (processed / "run_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the FRTB-inspired market risk pipeline")
    parser.add_argument("--config", type=Path)
    parser.add_argument("--database", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.config, args.database), indent=2))


if __name__ == "__main__":
    main()
