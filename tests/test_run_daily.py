"""Kompletter Tageslauf mit simuliertem Broker und künstlichen Kursen."""

from dataclasses import replace
from datetime import date

import pandas as pd

from bot.broker import SimulatedBroker
from bot.config import SETTINGS
from bot.run_daily import run
from bot.state import load_state


def make_loader(prices):
    def loader(symbols, start, adjustment="all"):
        sub = prices.subset(symbols)
        sub.close = sub.close[sub.close.index >= pd.Timestamp(start)]
        sub.volume = sub.volume.loc[sub.close.index]
        return sub
    return loader


def test_full_daily_cycle(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10)
    last_prices = prices.close.iloc[-1].to_dict()
    broker = SimulatedBroker(cash=100_000, prices=last_prices)
    universe = [s for s in prices.close.columns if s != "SPY"]
    today = prices.close.index[-1].date()

    # Erster Tag: trainiert und kauft
    out = run(broker, make_loader(prices), universe, today, settings)
    assert out["retrained"] and out["rebalanced"]
    assert len(broker.positions()) == 10
    # 10 Aktien x max. 8 % = 80 % investiert, 20 % bleiben Bargeld
    assert abs(broker.cash - 20_000) < 1

    state = load_state()
    assert state.last_train == today.isoformat()
    assert (tmp_project / "reports" / "README.md").exists()
    assert (tmp_project / "reports" / "equity_log.csv").exists()
    assert (tmp_project / "reports" / "depot.md").exists()
    assert (tmp_project / "reports" / "depot.json").exists()

    # Am nächsten Tag: nichts fällig
    out2 = run(broker, make_loader(prices), universe, date.fromordinal(today.toordinal() + 1), settings)
    assert not out2["retrained"] and not out2["rebalanced"]

    # Eine Woche später: noch nichts fällig (Rhythmus 2 Wochen)
    out3 = run(broker, make_loader(prices), universe, date.fromordinal(today.toordinal() + 7), settings)
    assert not out3["rebalanced"]

    # Zwei Wochen später: Umschichtung, aber kein Training
    out4 = run(broker, make_loader(prices), universe, date.fromordinal(today.toordinal() + 14), settings)
    assert out4["rebalanced"] and not out4["retrained"]


def test_market_closed_does_nothing(prices, tmp_project):
    broker = SimulatedBroker(prices=prices.close.iloc[-1].to_dict(), is_open=False)
    out = run(broker, make_loader(prices), ["S01"], date(2024, 1, 1))
    assert out["status"] == "market_closed"


def test_late_start_catches_up_last_trading_day(prices, tmp_project):
    # GitHub startet erst nach Börsenschluss: der Bot holt den letzten Börsentag nach
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10)
    day = prices.close.index[-6].date()  # danach gibt es noch Kurse, die er nicht sehen darf
    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-6].to_dict(),
                             is_open=False, last_closed=day)
    seen = []

    def loader(symbols, start, adjustment="all"):
        data = make_loader(prices)(symbols, start, adjustment)
        seen.append(data.close.index.max())
        return data

    universe = [s for s in prices.close.columns if s != "SPY"]
    out = run(broker, loader, universe, date.fromordinal(day.toordinal() + 1), settings)
    assert out["status"] == "ok" and out["rebalanced"] and len(broker.positions()) == 10
    assert max(seen) > pd.Timestamp(day)  # der Datenlieferant hätte spätere Kurse ...
    log_days = pd.read_csv(tmp_project / "reports" / "equity_log.csv")["date"]
    assert log_days.iloc[-1] == day.isoformat()  # ... der Bot rechnet aber nur bis zum nachgeholten Tag
    state = load_state()
    assert state.last_run == state.last_rebalance == day.isoformat()
    assert "Nachgeholter Lauf" in (tmp_project / "reports" / "README.md").read_text()

    # Ein weiterer verspäteter Lauf für denselben Tag tut nichts mehr
    out2 = run(broker, loader, universe, date.fromordinal(day.toordinal() + 1), settings)
    assert out2 == {"status": "market_closed"}


def test_dry_run_sends_no_orders(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10)
    broker = SimulatedBroker(cash=50_000, prices=prices.close.iloc[-1].to_dict())
    universe = [s for s in prices.close.columns if s != "SPY"]
    out = run(broker, make_loader(prices), universe, prices.close.index[-1].date(), settings, dry_run=True)
    assert out["orders"] and broker.positions() == {}
    assert not (tmp_project / "state" / "state.json").exists()


def test_daily_run_respects_sector_cap(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10, max_per_sector=3)
    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict())
    universe = [s for s in prices.close.columns if s != "SPY"]
    sectors = {s: f"Branche{i % 4}" for i, s in enumerate(universe)}
    run(broker, make_loader(prices), universe, prices.close.index[-1].date(), settings, sectors=sectors)
    held = list(broker.positions())
    assert len(held) == 10
    assert pd.Series([sectors[s] for s in held]).value_counts().max() <= 3
    assert "Branche" in (tmp_project / "reports" / "README.md").read_text()


def test_target_change_forces_retrain(prices, tmp_project):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10, target="return")
    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict())
    universe = [s for s in prices.close.columns if s != "SPY"]
    today = prices.close.index[-1].date()
    run(broker, make_loader(prices), universe, today, settings)
    from bot import model as ml
    assert ml.saved_target() == "return"

    # Am nächsten Tag mit neuem Lernziel: sofort neu trainieren
    new = replace(settings, target="risk_adjusted")
    out = run(broker, make_loader(prices), universe, date.fromordinal(today.toordinal() + 1), new)
    assert out["retrained"] and ml.saved_target() == "risk_adjusted"


def test_second_run_same_day_trades_nothing(prices, tmp_project):
    """Reserveläufe am selben Tag dürfen nicht noch einmal kaufen."""
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10)
    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict())
    universe = [s for s in prices.close.columns if s != "SPY"]
    today = prices.close.index[-1].date()
    first = run(broker, make_loader(prices), universe, today, settings)
    positions_after_first = broker.positions()
    second = run(broker, make_loader(prices), universe, today, settings)
    assert first["rebalanced"] and first["orders"]
    assert second == {"status": "already_done"}
    assert broker.positions() == positions_after_first


def test_all_new_options_live(prices, tmp_project):
    """Alle neuen Optionen eingeschaltet: Branchenmerkmale, 3 Horizonte, Risikogewichtung, Glättung."""
    import numpy as np
    from bot import config, model as ml
    from bot.data import PriceData
    from bot.features import SECTOR_ETFS

    rng = np.random.default_rng(2)
    etf = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(0, 0.01, (len(prices.close), len(SECTOR_ETFS))), axis=0)),
                       index=prices.close.index, columns=list(SECTOR_ETFS))
    full = PriceData(prices.close.join(etf), prices.volume.join(etf * 0 + 1e6))
    universe = [s for s in prices.close.columns if s != "SPY"]
    today = prices.close.index[-1].date()
    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict())

    # Zuerst mit den heutigen Live Einstellungen
    base = replace(SETTINGS, top_n=20, keep_rank=30, history_years=10)
    run(broker, make_loader(full), universe, today, base)
    assert not (tmp_project / "models" / "model_h5.txt").exists()

    # Dann alles einschalten: muss neu trainieren, weil sich das Modell ändert
    new = replace(base, feature_set="sector", ensemble_horizons=(5, 20, 60),
                  weighting="inverse_vol", score_smoothing_days=5)
    out = run(broker, make_loader(full), universe, date.fromordinal(today.toordinal() + 1), new)
    assert out["retrained"] and out["rebalanced"]
    assert (tmp_project / "models" / "model_h5.txt").exists() and (tmp_project / "models" / "model_h60.txt").exists()
    assert ml.saved_horizons() == [5, 20, 60] and "sector_mom_63" in ml.saved_features()
    values = pd.Series(broker.positions())
    assert len(values) == 20 and values.max() / values.min() > 1.2   # nicht mehr gleich gewichtet
    assert not any(e in values.index for e in SECTOR_ETFS)           # ETFs werden nie gekauft


def test_chart_after_two_days(prices, tmp_project):
    from bot.chart import performance_svg
    log = pd.DataFrame({"date": ["2026-12-04", "2026-12-07", "2026-12-08"],
                        "equity": [100000, 101000, 99500], "benchmark": [700, 707, 700]})
    svg = performance_svg(log)
    assert svg.startswith("<svg") and "ML Bot" in svg and "SPY (S&amp;P 500)" in svg
    assert "+1,0 %" not in svg and "−0,5 %" in svg and "±" not in svg
    assert performance_svg(log.iloc[:1]) is None          # ein Tag reicht noch nicht


def test_fundamental_feature_set_live(prices, tmp_project, monkeypatch):
    """Mit Fundamentaldaten kauft der Bot nur Aktien, für die es SEC Daten gibt."""
    import numpy as np
    import bot.fundamentals as fu
    from bot import model as ml

    universe = [s for s in prices.close.columns if s != "SPY"]
    with_data = universe[:30]
    rng = np.random.default_rng(6)
    rows = []
    for sym in with_data:
        for year in range(2019, 2024):
            for metric, val in {"net_income": rng.normal(10, 5), "revenue": 100, "gross_profit": 50,
                                "assets": rng.uniform(150, 250), "liabilities": 100,
                                "equity": rng.uniform(20, 120), "shares": 10}.items():
                rows.append((sym, metric, pd.Timestamp(f"{year}-12-31"), pd.Timestamp(f"{year + 1}-02-15"), val))
    fund = pd.DataFrame(rows, columns=["symbol", "metric", "end", "filed", "val"])
    monkeypatch.setattr(fu, "load_fundamentals", lambda symbols, refresh=False: fund)

    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict())
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10, feature_set="fundamental")
    out = run(broker, make_loader(prices), universe, prices.close.index[-1].date(), settings)
    assert out["retrained"] and "fund_roe" in ml.saved_features()
    assert set(broker.positions()) <= set(with_data)



def test_equity_gaps_are_filled_from_alpaca_history(tmp_project):
    from bot.report import update_equity_log
    from bot.run_daily import fill_equity_gaps

    update_equity_log("2026-12-04", 100000.0, 728.08)   # Start
    update_equity_log("2026-12-11", 94953.67, 705.29)
    spy = pd.Series([728.08, 700.0, 705.29, 698.0, 688.57],
                    index=pd.to_datetime(["2026-12-04", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15"]))
    history = {date(2026, 12, 4): 99990.0, date(2026, 12, 10): 95935.65,
               date(2026, 12, 14): 95827.56, date(2026, 12, 15): 94482.32}
    log = fill_equity_gaps(history, spy, "2026-12-14", "2026-12-04")
    rows = dict(zip(log["date"], log["equity"]))
    assert rows["2026-12-14"] == 95827.56 and rows["2026-12-10"] == 95935.65   # Lücken gefüllt
    assert rows["2026-12-04"] == 100000.0          # Startwert bleibt
    assert rows["2026-12-11"] == 94953.67          # kein Verlaufswert: bleibt wie er war
    assert "2026-12-15" not in rows                # nach dem bearbeiteten Tag: noch nicht


def test_daily_run_fills_gaps_without_warning(prices, tmp_project, caplog):
    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10)
    days = prices.close.index[-4:-1]
    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict(),
                             history={d.date(): 90_000.0 + i for i, d in enumerate(days)})
    universe = [s for s in prices.close.columns if s != "SPY"]
    from bot.state import BotState, save_state
    save_state(BotState(start_date=days[0].date().isoformat(), start_equity=100_000.0, start_benchmark=1.0))
    run(broker, make_loader(prices), universe, prices.close.index[-1].date(), settings)
    assert "Depotverlauf" not in caplog.text
    log_days = set(pd.read_csv(tmp_project / "reports" / "equity_log.csv")["date"])
    assert {d.date().isoformat() for d in days[1:]} <= log_days   # erster Tag = Start, bleibt


def test_spy_comparison_uses_one_dividend_adjustment(prices, tmp_project):
    """Nach einer Dividende bekommen alle Tage, auch der Starttag, die neuen angepassten SPY Kurse."""
    from bot.report import update_equity_log
    from bot.state import BotState, save_state

    settings = replace(SETTINGS, top_n=10, keep_rank=20, history_years=10)
    start = prices.close.index[-5]
    old_spy = float(prices.close["SPY"].loc[start]) * 1.003   # Kurs vor der rückwirkenden Anpassung
    save_state(BotState(start_date=start.date().isoformat(), start_equity=100_000.0, start_benchmark=old_spy))
    update_equity_log(start.date().isoformat(), 100_000.0, old_spy)

    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict())
    universe = [s for s in prices.close.columns if s != "SPY"]
    run(broker, make_loader(prices), universe, prices.close.index[-1].date(), settings)

    new_spy = round(float(prices.close["SPY"].loc[start]), 4)
    assert load_state().start_benchmark == float(prices.close["SPY"].loc[start])
    log = pd.read_csv(tmp_project / "reports" / "equity_log.csv")
    assert log.loc[log["date"] == start.date().isoformat(), "benchmark"].iloc[0] == new_spy
