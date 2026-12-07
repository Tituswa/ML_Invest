import numpy as np
import pandas as pd

from bot import live_ic


def test_live_ic_waits_for_horizon_and_measures(prices, tmp_project):
    close = prices.close.drop(columns=["SPY"])
    day_pos = len(close) - 30
    day = close.index[day_pos]
    start = close.iloc[day_pos - 1]
    perfect = close.iloc[day_pos - 1 + 20] / start - 1      # Rangliste = spätere Rendite
    live_ic.record_scores(str(day.date()), perfect)
    live_ic.record_scores(str(close.index[-5].date()), perfect)   # Horizont noch nicht vorbei

    done = live_ic.update_live_ic(close, horizon=20)
    assert len(done) == 1 and abs(done["ic"].iloc[0] - 1.0) < 1e-9
    assert done["ret_top20"].iloc[0] > done["ret_all"].iloc[0]
    # Ein zweiter Aufruf rechnet nichts doppelt
    assert len(live_ic.update_live_ic(close, horizon=20)) == 1
    assert "Live IC: Ø +1.000 aus 1 Messungen" in live_ic.summary_text(done)


def test_live_ic_in_daily_run(prices, tmp_project):
    from dataclasses import replace
    from bot.broker import SimulatedBroker
    from bot.config import SETTINGS
    from bot.run_daily import run
    from tests.test_run_daily import make_loader

    broker = SimulatedBroker(cash=100_000, prices=prices.close.iloc[-1].to_dict())
    universe = [s for s in prices.close.columns if s != "SPY"]
    run(broker, make_loader(prices), universe, prices.close.index[-1].date(),
        replace(SETTINGS, top_n=10, keep_rank=20, history_years=10))
    log = pd.read_csv(tmp_project / "reports" / "scores_log.csv")
    assert len(log) == len(universe)
    assert "Live IC: noch keine Messung" in (tmp_project / "reports" / "README.md").read_text()
