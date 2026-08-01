# FRTB-Inspired Multi-Asset Market Risk Engine

A reproducible Python/SQLite market-risk system for a configurable nine-instrument portfolio spanning equity futures exposures, US Treasuries, and foreign exchange. It answers how much the portfolio may lose tomorrow, where risk originates, what extreme scenarios do, whether VaR forecasts pass coverage tests, and which internal limits are breached.

> This project is **FRTB-inspired, not FRTB-compliant**. It borrows sound market-risk practices - expected shortfall, stress testing, attribution, modellability-minded data traceability, and model validation - but it is not a regulatory capital calculator.

![Static dashboard data preview generated from the SQLite results](docs/images/dashboard-overview.png)

## Recruiter quick view

- Three VaR engines: historical simulation, Gaussian variance-covariance, and seeded Monte Carlo with normal and Student-t innovations.
- One-day VaR at 95%/99%, ES at 97.5%/99%, volatility, correlation, rolling estimates, and Euler risk contributions.
- Strictly out-of-sample 500-observation rolling backtest with Kupiec and Christoffersen tests.
- Six configurable hypothetical stresses plus two historical stress periods.
- Six demonstrative internal limits, with every check persisted to SQLite.
- Seven-section Streamlit dashboard and automated tests including independent manual benchmarks.

## Architecture

```text
config/portfolio.yml
        |                         public FRED daily data
        +---------------------------> data.py -> raw timestamped CSV
                                              -> clean prices/returns
                                                        |
 portfolio.py -> valuations/P&L -> risk.py/backtest.py/stress.py/attribution.py
                                                        |
 limits.py ---------------------------------------------+
                                                        v
                      database.py -> SQLite -> app.py (Streamlit)
```

The package lives under `src/market_risk_engine`. The pipeline replaces derived SQL tables atomically per successful run; raw downloads remain date-stamped evidence. Configuration controls positions, limits, samples, seed, and stress shocks.

## Installation and execution

Python 3.9+ is supported. From a clean environment:

```bash
cd MarketRiskEngine
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -e .
python -m market_risk_engine.pipeline
pytest
streamlit run app.py
```

The pipeline requires outbound HTTPS only while downloading public data. It writes `data/raw/<instrument>_<extraction-date>.csv`, normalized CSV files, `data/processed/run_manifest.json`, and `data/database/market_risk.db`. It never silently substitutes fabricated data. A failed or empty download stops the run with the instrument and URL identified.

To regenerate model documentation:

```bash
python scripts/generate_model_pdf.py
```

To refresh the static README preview from the current SQLite run:

```bash
MPLBACKEND=Agg python scripts/generate_dashboard_preview.py
```

## Data provenance

Daily observations come from [Federal Reserve Economic Data (FRED)](https://fred.stlouisfed.org/) via its public CSV endpoint. The configured period begins 2016-01-01 and ends on the extraction date. The exact extraction timestamp, per-instrument URL, cleaned date range, and observation count are stored in `run_metadata` and the run manifest. Raw payloads are retained unchanged.

The demonstrative portfolio contains E-mini S&P 500, Nasdaq and Dow futures exposures; 30-, 10- and 2-year US Treasury exposures; and EUR/USD, GBP/USD and USD/JPY. Futures/Treasury exposures use configurable market values. Treasury constant-maturity yields are converted causally to price indices with `exp(-duration × daily yield change)`. FX quantities represent foreign-currency notionals valued using USD-per-foreign-currency quotes; the USD/JPY source quote is inverted. A negative GBP position is a short exposure. Positions are editable in `config/portfolio.yml`.

Cleaning parses dates/observations, removes invalid and duplicate rows, sorts chronologically, and forward-fills at most three observations. Forward fill uses only past information; leading gaps are dropped. Treasury yields are transformed causally and arithmetic returns are computed only after alignment.

## Models and interpretation

Loss is defined as `-P&L`, so positive VaR and ES are loss amounts. Historical simulation takes the empirical loss quantile and averages losses at or beyond it. Parametric VaR/ES uses sample mean and volatility under a Gaussian assumption. Monte Carlo estimates the factor mean/covariance, generates 30,000 seeded joint draws, and supports Gaussian or scaled multivariate Student-t shocks. All are one-day, static-position estimates.

The 500-observation window is approximately two trading years: long enough for covariance stability while remaining responsive. Rolling forecasts for date *t* use observations ending at *t-1*. The last 250 eligible days form the out-of-sample comparison. A violation occurs only when realized loss is strictly greater than VaR. Kupiec tests unconditional coverage; Christoffersen tests violation independence; their likelihood ratios sum for conditional coverage. A low p-value (conventionally below 5%) rejects the relevant null - it does not prove a model is “correct” when high.

Parametric component VaR uses Euler allocation: `CVaR_i = value_i × z × (Σv)_i / sqrt(v'Σv)`. Its sum reconciles to zero-mean portfolio parametric VaR up to floating-point error. Negative components indicate diversification. Concentration uses the largest positive component divided by total positive components.

## Stress testing and limits

Hypothetical scenarios include a 20% equity fall, 100-bp-inspired parallel rates loss approximation, curve steepening, USD rally, correlation increase, and combined risk-off. Historical stresses replay instrument moves over the configured COVID-19 selloff and 2022 inflation/rates selloff intervals present in the dataset. These are full-period, static-position shocks, not one-day forecasts.

Limits are internal demonstration thresholds only: 99% portfolio VaR, 97.5% ES, maximum stress loss, component-risk concentration, asset-class gross exposure, and gross FX exposure. Values and thresholds are fractions of gross market value where applicable. Every check is written with date, metric, value, threshold, and `OK`/`BREACH` status.

## Database and data dictionary

See [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) for field-level definitions. Required core tables are `instruments`, `positions`, `market_prices`, `risk_factor_returns`, `portfolio_valuations`, `risk_metrics`, `stress_results`, and `limit_breaches`. Additional tables retain backtest detail/summary, attribution, and run metadata.

## Model validation

The test suite checks returns and P&L against hand calculations; historical and parametric VaR/ES against controlled or independent SciPy formulas; deterministic Monte Carlo; strict training-date separation; Kupiec/Christoffersen transition logic; stress signs; Euler reconciliation; breaches; and SQLite round trips. The pipeline and dashboard are separately smoke-tested after data extraction. Test success means implementation checks passed in the tested environment, not regulatory validation.

## Assumptions and limitations

- Static holdings, delta-only price shocks, no intraday risk, transaction costs, liquidity horizons, options/nonlinear Greeks, or P&L attribution test.
- Treasury constant-maturity yields proxy fixed-income risk through duration-based price indices. Rate shocks are approximations, not full cash-flow repricing; convexity, futures basis, curve nodes, carry, and roll-down are simplified.
- FX conversion assumes quote conventions documented above; no cross-currency funding or carry.
- Historical regimes may not represent future tails. Gaussian covariance misses skew and dynamic volatility; the Student-t implementation uses a common degrees-of-freedom approximation.
- Public-source availability and revisions are external dependencies. Raw files and extraction metadata support audit, but this is not an enterprise market-data control framework.
- Fixed 30,000-draw Monte Carlo has sampling error; the seed makes runs reproducible, not exact.
- Internal limits are illustrative and not calibrated to a legal entity, mandate, or regulation.

## Why this is FRTB-inspired, not FRTB-compliant

FRTB compliance requires extensive regulatory specifications absent here: trading-book boundary governance, desk-level approval, risk-factor eligibility and modellability, prescribed liquidity horizons, stressed ES calibration, non-modellable risk-factor capital, default risk charge, standardized-approach sensitivities, formal P&L attribution, and supervisory reporting/control infrastructure. This project adopts selected analytical ideas for education and portfolio engineering only. No output should be interpreted as regulatory capital or an attestation of compliance.

## Repository map

```text
MarketRiskEngine/
├── app.py                    # Streamlit application
├── config/portfolio.yml      # positions, samples, limits, scenarios
├── src/market_risk_engine/   # production modules and CLI
├── tests/                    # deterministic unit/integration tests
├── docs/                     # methodology, dictionary, screenshots
├── output/pdf/               # rendered model documentation
├── data/                     # raw/processed/SQLite outputs
├── requirements.txt
└── pyproject.toml
```
