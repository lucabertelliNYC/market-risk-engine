# Data Dictionary

All dates are ISO-8601. Monetary values are USD unless stated otherwise. Returns, shocks, and ratios are decimals.

| Table | Grain | Principal fields |
|---|---|---|
| `instruments` | instrument | `instrument`, FRED `data_symbol`, `asset_class`, quote `currency` |
| `positions` | instrument/as-of run | instrument attributes, signed `quantity`, `risk_limit`, optional duration/inversion flag, `market_value` |
| `market_prices` | date/instrument | cleaned daily `price` |
| `risk_factor_returns` | date/instrument | arithmetic daily `return` |
| `portfolio_valuations` | date | position P&L columns, aggregate `portfolio_pnl`, cumulative `portfolio_value` |
| `risk_metrics` | model/confidence/as-of | one-day `var`, `expected_shortfall`, `volatility`, `method`, `confidence` |
| `stress_results` | scenario/instrument | `asset_class`, positive-loss `loss` |
| `limit_breaches` | date/metric | realized `value`, `limit_value`, `status` (`OK` or `BREACH`) |
| `backtest_results` | date/model | forecast `var`, realized `loss`, binary `violation`, `training_end` |
| `backtest_summary` | model | expected/observed violations, rate, three likelihood-ratio tests and clustering count |
| `risk_attribution` | instrument | value, marginal/component VaR, component share, asset class |
| `risk_attribution_asset_class` | asset class | aggregated market value and component VaR |
| `run_metadata` | key | base currency, sample dates, extraction timestamp, source, source URLs, window |

Raw CSV files retain FRED's observation date and series value. The normalized SQL layer contains market levels, FX rates, or duration-transformed Treasury price indices used by the delta-only model.
