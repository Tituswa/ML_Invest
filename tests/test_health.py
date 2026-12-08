from datetime import date

from bot.health import find_problems
from bot.state import BotState


def test_no_problem_when_bot_ran_that_day():
    s = BotState(last_run="2026-12-07", last_rebalance="2026-12-07")
    assert find_problems(date(2026, 12, 7), s) == []


def test_late_check_next_morning_is_fine():
    """GitHub startet den Abendcheck erst am nächsten Morgen: geprüft wird der letzte fertige Börsentag."""
    s = BotState(last_run="2026-12-07", last_rebalance="2026-12-07")
    assert find_problems(date(2026, 12, 7), s) == []   # der 08.12. ist noch nicht vorbei


def test_missing_run_on_trading_day_is_reported():
    s = BotState(last_run="2026-12-04", last_rebalance="2026-11-01")
    problems = find_problems(date(2026, 12, 7), s)
    assert len(problems) == 2 and "keinen erfolgreichen Lauf" in problems[0]


def test_no_closed_day_known():
    assert find_problems(None, BotState()) == []


def test_last_closed_trading_day_with_fake_calendar(monkeypatch):
    from datetime import datetime
    from types import SimpleNamespace

    import pandas as pd
    from bot.broker import AlpacaPaperBroker

    cal = [SimpleNamespace(date=date(2026, 12, d), close=datetime(2026, 12, d, 16, 0)) for d in (4, 7, 8)]
    broker = AlpacaPaperBroker.__new__(AlpacaPaperBroker)
    broker.client = SimpleNamespace(get_calendar=lambda req: cal)
    morning = pd.Timestamp("2026-12-08 02:15", tz="America/New_York")
    monkeypatch.setattr(pd.Timestamp, "now", classmethod(lambda cls, tz=None: morning))
    assert broker.last_closed_trading_day() == date(2026, 12, 7)
