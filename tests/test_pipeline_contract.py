from market_risk_engine.database import TABLES


def test_required_sql_tables_are_declared():
    required = {"instruments","positions","market_prices","risk_factor_returns","portfolio_valuations","risk_metrics","stress_results","limit_breaches"}
    assert required.issubset(TABLES)
