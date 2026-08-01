"""Public market-data acquisition and deterministic cleaning."""
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
import io
import numpy as np
import time
import urllib.request
import pandas as pd

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={symbol}&cosd={start}&coed={end}"


def download_prices(config: Dict[str, Any], raw_dir: Path, as_of: Optional[pd.Timestamp] = None) -> Tuple[pd.DataFrame, Dict[str, str]]:
    """Download daily observations from FRED and preserve each exact response."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    extracted = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    end = pd.Timestamp(as_of or config["data"].get("end") or pd.Timestamp.utcnow()).tz_localize(None)
    start = pd.Timestamp(config["data"]["start"])
    frames, sources = [], {}
    stamp = extracted[:10]
    for position in config["positions"]:
        instrument, symbol = position["instrument"], position["data_symbol"]
        url = FRED_URL.format(symbol=symbol, start=start.strftime("%Y-%m-%d"), end=end.strftime("%Y-%m-%d"))
        target = raw_dir / f"{instrument}_{stamp}.csv"
        if target.exists() and target.stat().st_size > 0:
            payload = target.read_bytes()
        else:
            request = urllib.request.Request(url, headers={"User-Agent": "MarketRiskEngine/1.0 (educational research)"})
            last_error = None
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(request, timeout=120) as response:
                        payload = response.read()
                    break
                except Exception as exc:
                    last_error = exc
                    if attempt < 2:
                        time.sleep(1.5 * (attempt + 1))
            else:
                raise RuntimeError(f"Download failed for {instrument} from {url}: {last_error}") from last_error
            target.write_bytes(payload)
        frame = pd.read_csv(io.BytesIO(payload))
        date_column = "observation_date" if "observation_date" in frame.columns else "DATE"
        if frame.empty or date_column not in frame.columns or symbol not in frame.columns:
            raise ValueError(f"No usable observations for {instrument} ({symbol})")
        frame = frame.rename(columns={date_column: "date", symbol: "price"})[["date", "price"]]
        frame["instrument"] = instrument
        frames.append(frame)
        sources[instrument] = url
    return clean_prices(pd.concat(frames, ignore_index=True), config), {"source": "Federal Reserve Economic Data (FRED)", "extracted_at": extracted, **sources}


def clean_prices(long_prices: pd.DataFrame, config: Dict[str, Any]) -> pd.DataFrame:
    """Normalize observations without backward-filling future information."""
    frame = long_prices.copy()
    frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
    frame["price"] = pd.to_numeric(frame["price"], errors="coerce")
    frame = frame.dropna().drop_duplicates(["date", "instrument"], keep="last")
    wide = frame.pivot(index="date", columns="instrument", values="price").sort_index()
    # A forward fill uses only information already known; remaining leading gaps are removed.
    wide = wide.ffill(limit=3).dropna()
    inverse = [p["instrument"] for p in config["positions"] if p.get("inverse_quote")]
    for symbol in inverse:
        wide[symbol] = 1.0 / wide[symbol]
    # Convert percentage-yield changes to a causal duration-based price index.
    for position in config["positions"]:
        if position.get("transform") == "yield_duration":
            symbol = position["instrument"]
            dy = wide[symbol].diff().fillna(0.0) / 100.0
            wide[symbol] = 100.0 * np.exp((-float(position["duration"]) * dy).cumsum())
    if (wide <= 0).any().any():
        raise ValueError("Prices must be strictly positive")
    return wide


def calculate_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Arithmetic returns, with no imputation of the initial undefined row."""
    return prices.pct_change(fill_method=None).dropna(how="any")
