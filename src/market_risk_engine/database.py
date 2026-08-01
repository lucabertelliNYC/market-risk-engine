"""SQLite schema and idempotent persistence helpers."""
from pathlib import Path
import sqlite3
import pandas as pd

TABLES = ("instruments", "positions", "market_prices", "risk_factor_returns", "portfolio_valuations", "risk_metrics", "stress_results", "limit_breaches", "backtest_results", "backtest_summary", "risk_attribution", "risk_attribution_asset_class", "rolling_risk", "correlations", "run_metadata")


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def write_frame(connection: sqlite3.Connection, table: str, frame: pd.DataFrame) -> None:
    if table not in TABLES:
        raise ValueError(f"Unsupported table: {table}")
    frame.to_sql(table, connection, if_exists="replace", index=False)


def read_frame(connection: sqlite3.Connection, table: str) -> pd.DataFrame:
    if table not in TABLES:
        raise ValueError(f"Unsupported table: {table}")
    return pd.read_sql_query(f'SELECT * FROM "{table}"', connection)
