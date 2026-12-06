import numpy as np
from dataclasses import replace

from bot.backtest import run_backtest, write_report
from bot.config import SETTINGS


def test_backtest_runs(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300, backtest_retrain_every=126)
    result = run_backtest(prices, settings)
    m = result.metrics()
    assert set(m.index) == {"ML Depot", "SPY", "Alle gleich"}
    assert np.isfinite(m.values).all()
    assert result.n_retrains >= 2
    write_report(result, settings)
    assert (tmp_project / "reports" / "backtest.md").exists()


def test_backtest_with_sector_cap(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300,
                       backtest_retrain_every=126, max_per_sector=3)
    sectors = {s: f"Branche{i % 4}" for i, s in enumerate(prices.close.columns)}
    result = run_backtest(prices, settings, sectors=sectors)
    assert np.isfinite(result.metrics().values).all()
