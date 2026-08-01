# Model Documentation

## 1. Purpose and governance boundary

This engine estimates one-day market risk for a configurable multi-asset demonstrative portfolio. It supports risk monitoring, scenario analysis, model comparison, validation diagnostics, and internal limit checks. It is FRTB-inspired and is not FRTB-compliant. Results are not regulatory capital and require independent review before any production use.

## 2. Data and portfolio

Public daily observations are downloaded from FRED for nine equity-index, Treasury-yield and FX risk factors from 2016-01-01 through the extraction date. Every raw response is retained with the extraction date. Metadata records the extraction timestamp, source URLs, cleaned period, and observations. Invalid and duplicate rows are removed, series are aligned, and gaps of no more than three observations are forward-filled using past values only.

Positions are static quantities or market values in a YAML file. Equity futures exposures use their corresponding cash index returns. Treasury yields are converted to causal price indices with a duration approximation. FX notionals use USD-per-foreign-currency quotes; USD/JPY is inverted before valuation. P&L is the current market value times each arithmetic factor return.

## 3. Risk measures

Positive loss equals negative P&L. Historical VaR is the empirical loss quantile; historical ES averages observations at or beyond VaR. Parametric VaR and ES use sample mean and sample volatility with standard Gaussian formulas. Monte Carlo uses empirical factor means and covariance, 30,000 seeded joint draws, and either Gaussian or scaled Student-t shocks. Metrics are reported at 95%, 97.5%, and 99% as applicable.

The primary estimation window is 500 observations. No annualization is applied to one-day results. ES is coherent in theory but finite-sample estimates can be noisy at high confidence. Correlations are sample Pearson correlations.

## 4. Backtesting

The last 250 eligible observations are forecast out of sample. For each date, the 500-observation training slice ends on the previous date. A violation is realized loss strictly greater than forecast VaR. The Kupiec likelihood-ratio test assesses the Bernoulli violation frequency. Christoffersen's independence test uses the four first-order transition counts. Conditional coverage sums both statistics and uses two degrees of freedom. P-values below 5% conventionally indicate rejection; larger p-values do not validate every model assumption.

## 5. Stress testing

Configurable hypothetical stresses cover equity, parallel-rate-inspired price loss, curve steepening, FX, correlation, and combined risk-off effects. Rate stresses are duration-based approximations rather than cash-flow repricing. The correlation stress increases off-diagonal correlations and reports incremental 99% Gaussian VaR as loss. Historical scenarios replay full-period factor moves during the configured 2020 and 2022 intervals on today's static holdings.

## 6. Attribution and limits

Euler component VaR is calculated under the zero-mean parametric covariance model. Marginal VaR is z times covariance-vector contribution divided by portfolio volatility; component VaR multiplies it by position value. Components reconcile numerically to total zero-mean parametric VaR. Negative values represent diversification. Asset-class contributions are sums of components.

Internal demonstration checks cover portfolio VaR, ES, stress loss, risk concentration, asset-class gross exposure, and FX gross exposure. They are not regulatory limits. Every result is persisted with date, observed value, threshold, and status.

## 7. Validation evidence

Automated tests include hand-calculated returns and P&L, controlled historical quantiles, an independent SciPy Gaussian benchmark, deterministic Monte Carlo, explicit no-look-ahead assertions, likelihood-transition checks, stress signs, Euler reconciliation, limit classification, and SQLite round trips. End-to-end execution verifies live public data ingestion and all output tables. Dashboard inspection verifies rendering and navigation.

## 8. Model risks and limitations

- Static, delta-only positions omit options, nonlinearities, liquidity, transaction costs, defaults, and intraday changes.
- Duration-transformed Treasury-yield proxies simplify convexity, curve nodes, futures basis, carry, and roll-down.
- Historical simulation is regime-dependent; Gaussian models understate skew and some tails.
- Student-t degrees of freedom are a shared approximation; Monte Carlo has sampling error.
- Forward-filled closes can suppress measured returns around market-calendar differences.
- Public source outages, revisions, and corporate-action conventions are external dependencies.
- Limit thresholds are illustrative rather than mandate-calibrated.

## 9. Why this is FRTB-inspired, not FRTB-compliant

The framework adopts ES, stress analysis, transparent attribution, backtesting, and data lineage concepts. It does not implement regulatory trading-book boundaries, desk approval, liquidity-horizon scaling, expected-shortfall stress calibration, modellability tests, non-modellable risk-factor capital, default risk charge, standardized sensitivities, formal P&L attribution, or supervisory governance. Accordingly, no output is described or usable as an FRTB capital number.
