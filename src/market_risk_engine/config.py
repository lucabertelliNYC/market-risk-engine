"""Configuration loading and validation."""
from pathlib import Path
from typing import Any, Dict, Optional
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def load_config(path: Optional[Path] = None) -> Dict[str, Any]:
    target = path or PROJECT_ROOT / "config" / "portfolio.yml"
    with target.open(encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    required = {"base_currency", "data", "positions", "limits", "stress_scenarios"}
    missing = required - set(config)
    if missing:
        raise ValueError(f"Missing configuration sections: {sorted(missing)}")
    symbols = [p["instrument"] for p in config["positions"]]
    if len(symbols) != len(set(symbols)):
        raise ValueError("Position instruments must be unique")
    return config
