"""
Gemeinsame Test Hilfsmittel.

Die Tests nutzen KÜNSTLICHE Kursdaten (Zufallspfade). Damit prüfen wir, ob
der Code richtig rechnet. Über die Qualität der Strategie sagen sie nichts.
"""

import numpy as np
import pandas as pd
import pytest

from bot import config
from bot.data import PriceData


def make_prices(n_symbols: int = 40, n_days: int = 900, seed: int = 0) -> PriceData:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2020-01-01", periods=n_days)
    symbols = [f"S{i:02d}" for i in range(n_symbols)] + ["SPY"]
    drift = rng.normal(0.0003, 0.0004, size=len(symbols))
    vol = rng.uniform(0.01, 0.03, size=len(symbols))
    rets = rng.normal(drift, vol, size=(n_days, len(symbols)))
    close = pd.DataFrame(50 * np.exp(np.cumsum(rets, axis=0)), index=dates, columns=symbols)
    volume = pd.DataFrame(rng.integers(1e5, 1e6, size=close.shape).astype(float), index=dates, columns=symbols)
    return PriceData(close, volume)


@pytest.fixture
def prices() -> PriceData:
    return make_prices()


@pytest.fixture
def tmp_project(tmp_path, monkeypatch):
    """Leitet alle Dateien des Bots in einen temporären Ordner um."""
    for name, rel in {
        "DATA_DIR": "data", "MODEL_DIR": "models", "STATE_DIR": "state", "REPORT_DIR": "reports",
        "MODEL_FILE": "models/model.txt", "MODEL_INFO_FILE": "models/model_info.json",
        "STATE_FILE": "state/state.json", "EQUITY_LOG_FILE": "reports/equity_log.csv",
        "TRADE_LOG_FILE": "reports/trade_log.csv", "REPORT_FILE": "reports/README.md",
    }.items():
        monkeypatch.setattr(config, name, tmp_path / rel)
    return tmp_path
