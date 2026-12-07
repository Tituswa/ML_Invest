import numpy as np
from dataclasses import replace

import pandas as pd

from bot.backtest import default_variants, run_backtest, write_report
from bot.config import SETTINGS


def test_backtest_runs(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300, backtest_retrain_every=126)
    result = run_backtest(prices, settings)
    m = result.metrics()
    assert set(m.index) == {"ML Depot", "SPY", "Alle gleich", "Alle gleich, nur ruhigere 80%"}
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


def test_all_variants_in_one_run(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300,
                       backtest_retrain_every=126, max_per_sector=3)
    sectors = {s: f"Branche{i % 4}" for i, s in enumerate(prices.close.columns)}
    variants = default_variants(settings)
    result = run_backtest(prices, settings, sectors=sectors, variants=variants)
    assert set(variants) | {"SPY", "Alle gleich", "Alle gleich, nur ruhigere 80%"} == set(result.returns.columns)
    # Zwei Lernziele -> zwei Modelle, IC für beide gemessen
    assert set(result.ic["target"]) == {"return", "risk_adjusted"}
    assert result.ic["IC"].between(-1, 1).all()
    # Wöchentlich umschichten erzeugt mehr Umschichtungen, aber jede einzeln mit ähnlichem Umsatz
    assert all(np.isfinite(v) for v in result.turnover.values())
    write_report(result, settings)
    report = (tmp_project / "reports" / "backtest.md").read_text()
    assert "Umsatz p.a." in report and "6 Neues Ziel, alle Grenzen" in report and "Ø IC" in report

    # Eine Variante im Mehrfachlauf muss genau dasselbe ergeben wie allein gerechnet
    name = "5 Neues Ziel + Vola Grenze"
    alone = run_backtest(prices, settings, sectors=sectors, variants={name: variants[name]})
    pd.testing.assert_series_equal(alone.returns[name], result.returns[name])


def test_backtest_only_uses_members(prices, tmp_project):
    """Aktien außerhalb des Index dürfen nie gekauft werden und nicht in 'Alle gleich' zählen."""
    settings = replace(SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300, backtest_retrain_every=126)
    close = prices.close.drop(columns=["SPY"])
    membership = pd.DataFrame(True, index=close.index, columns=close.columns)
    membership.loc[:, ["S00", "S01", "S02", "S03", "S04"]] = False      # nie Mitglied
    membership.loc[close.index[600]:, "S05"] = False                       # fliegt später raus
    # S00 bis S04 steigen absurd stark: würden sie zählen, wäre "Alle gleich" riesig
    boosted = prices.close.copy()
    boosted[["S00", "S01", "S02", "S03", "S04"]] *= np.exp(np.arange(len(boosted)) * 0.05)[:, None]
    from bot.data import PriceData
    result = run_backtest(PriceData(boosted, prices.volume), settings, membership=membership)
    assert result.metrics().loc["Alle gleich", "Rendite p.a."] < 1.0
    assert result.metrics().loc["ML Depot", "Rendite p.a."] < 1.0


def test_report_has_yearly_table_and_summary(prices, tmp_project):
    import json
    settings = replace(SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300, backtest_retrain_every=126)
    result = run_backtest(prices, settings, variants=default_variants(settings))
    result.holdout_hidden = True
    write_report(result, settings)
    text = (tmp_project / "reports" / "backtest.md").read_text()
    assert "Sharpe Ratio je Jahr" in text and "IC je Jahr" in text and "ausgeblendet" in text
    summary = json.loads((tmp_project / "reports" / "backtest_summary.json").read_text())
    assert "Alle gleich" in summary["metrics"] and set(summary["ic"]) == {"return", "risk_adjusted"}
