import numpy as np
from dataclasses import replace

import pandas as pd

from bot.backtest import default_variants, run_backtest, write_report
from bot.config import SETTINGS as LIVE_SETTINGS

# Die Backtest Mechanik wird mit reinen Kursmerkmalen getestet (ohne Fundamentaldaten),
# der Fundamental Fall hat eigene Tests weiter unten.
SETTINGS = replace(LIVE_SETTINGS, feature_set="base")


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
    assert "Alle gleich" in summary["metrics"] and set(summary["ic"]) == {"Rendite", "Rendite je Risiko"}


def test_backtest_main_end_to_end(prices, tmp_project, monkeypatch):
    """Spielt `python -m bot.backtest` komplett mit Testdaten durch (ohne Internet)."""
    import bot.backtest as bt
    from bot import universe
    from bot.data import PriceData
    from bot.features import SECTOR_ETFS

    stocks = [c for c in prices.close.columns if c != "SPY"]
    raw = pd.DataFrame({"date": ["2015-01-02", "2021-06-01"],
                        "tickers": [",".join(stocks[:35]), ",".join(stocks[5:] + ["GONE"])]})
    monkeypatch.setattr(universe, "load_sp500_history", lambda refresh=False: universe.parse_history(raw))
    monkeypatch.setattr(universe, "load_sp500_sectors", lambda refresh=False: {s: "Energy" for s in stocks})
    monkeypatch.setattr(universe, "load_sp500_tickers", lambda refresh=False: stocks)

    rng = np.random.default_rng(1)
    etf = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(0, 0.01, (len(prices.close), len(SECTOR_ETFS))), axis=0)),
                       index=prices.close.index, columns=list(SECTOR_ETFS))
    requested = {}

    def fake_load(symbols, start, end=None, provider="alpaca"):
        requested["symbols"], requested["end"] = symbols, end
        assert pd.Timestamp(start).tzinfo is None
        close = prices.close.join(etf)
        cols = [c for c in symbols if c in close.columns]          # "GONE" hat keine Kurse
        return PriceData(close[cols], prices.volume.reindex(columns=cols).fillna(1e6))

    monkeypatch.setattr(bt, "load_prices", fake_load)
    small = replace(SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300, backtest_retrain_every=126)
    monkeypatch.setattr(bt, "SETTINGS", small)
    monkeypatch.setattr(bt, "experiment_variants", lambda name, settings=small: {
        bt.LIVE: small, "B + Branchenmerkmale": replace(small, feature_set="sector")})
    bt.main(["--years", "11", "--experiment", "branche"])

    assert "GONE" in requested["symbols"] and "XLK" in requested["symbols"]
    assert requested["end"] == pd.Timestamp(small.backtest_holdout_start)
    text = (tmp_project / "reports" / "backtest.md").read_text()
    assert "Damalige Zusammensetzung" in text and "Ohne Kurse: 1 Aktien" in text
    assert "B + Branchenmerkmale" in text and "Branchenzuordnung über ETFs" in text


def test_new_options_in_backtest(prices, tmp_project):
    """Horizont Ensemble, Gewichtung nach Risiko und Glättung laufen und unterscheiden sich."""
    # 20 Aktien wie live: bei nur 10 lägen alle Gewichte an der Obergrenze von 8 %
    settings = replace(SETTINGS, top_n=20, keep_rank=30, backtest_min_train_days=300, backtest_retrain_every=126)
    variants = {
        "A": settings,
        "B": replace(settings, ensemble_horizons=(5, 20, 60)),
        "C": replace(settings, weighting="inverse_vol"),
        "D": replace(settings, score_smoothing_days=5),
    }
    result = run_backtest(prices, settings, variants=variants)
    m = result.metrics()
    assert np.isfinite(m.loc[list(variants)].values).all()
    assert m.loc["A", "Sharpe Ratio"] != m.loc["C", "Sharpe Ratio"]
    assert result.ic["model"].nunique() == 3      # A und C teilen sich dieselbe Punktzahl
    write_report(result, settings)
    text = (tmp_project / "reports" / "backtest.md").read_text()
    assert "Horizonte 5/20/60" in text and "geglättet 5 Tage" in text and "nach Risiko gewichtet" in text


def test_backtest_main_fundamental_experiment(prices, tmp_project, monkeypatch):
    """Experiment 'fundamental': lädt unbereinigte Kurse und SEC Daten, vergleicht auf gleichen Aktien."""
    import bot.backtest as bt
    import bot.fundamentals as fu
    from bot import universe
    from bot.data import PriceData

    stocks = [c for c in prices.close.columns if c != "SPY"]
    raw_hist = pd.DataFrame({"date": ["2015-01-02"], "tickers": [",".join(stocks)]})
    monkeypatch.setattr(universe, "load_sp500_history", lambda refresh=False: universe.parse_history(raw_hist))
    monkeypatch.setattr(universe, "load_sp500_sectors", lambda refresh=False: {s: "Energy" for s in stocks})

    rng = np.random.default_rng(4)
    rows = []
    for sym in stocks[:30]:                                    # 10 Aktien ohne SEC Daten
        for year in range(2019, 2024):
            end, filed = f"{year}-12-31", f"{year + 1}-02-15"
            for metric, val in {"net_income": rng.normal(10, 5), "revenue": 100, "gross_profit": rng.uniform(20, 60),
                                "assets": rng.uniform(150, 250), "liabilities": 100, "equity": rng.uniform(20, 120),
                                "shares": 10}.items():
                rows.append((sym, metric, end, filed, val))
    fund = pd.DataFrame(rows, columns=["symbol", "metric", "end", "filed", "val"])
    fund["end"], fund["filed"] = pd.to_datetime(fund["end"]), pd.to_datetime(fund["filed"])
    monkeypatch.setattr(fu, "load_fundamentals", lambda symbols, refresh=False: fund)

    adjustments = []

    def fake_load(symbols, start, end=None, provider="alpaca", adjustment="all"):
        adjustments.append(adjustment)
        cols = [c for c in symbols if c in prices.close.columns]
        return PriceData(prices.close[cols], prices.volume[cols])

    monkeypatch.setattr(bt, "load_prices", fake_load)
    small = replace(bt.SETTINGS, top_n=10, keep_rank=20, backtest_min_train_days=300, backtest_retrain_every=126)
    monkeypatch.setattr(bt, "SETTINGS", small)
    monkeypatch.setattr(bt, "experiment_variants", lambda name, settings=small: {
        bt.LIVE: small, "B + Fundamentaldaten": replace(small, feature_set="fundamental")})
    bt.main(["--experiment", "fundamental"])

    assert adjustments == ["all", "raw"]
    text = (tmp_project / "reports" / "backtest.md").read_text()
    assert "B + Fundamentaldaten" in text and "Fairer Vergleich für Fundamentaldaten" in text
    assert "Kurs + Fundamentalmerkmale" in text


def test_fundamental_experiment_compares_with_and_without_fundamentals():
    # Die Live Einstellung nutzt selbst Fundamentaldaten: A muss trotzdem ohne sie rechnen
    from bot.backtest import experiment_variants
    live = replace(LIVE_SETTINGS, feature_set="fundamental")
    variants = experiment_variants("fundamental", live)
    feature_sets = sorted(v.feature_set for v in variants.values())
    assert feature_sets == ["base", "fundamental"]
