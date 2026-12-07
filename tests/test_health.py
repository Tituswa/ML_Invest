from datetime import date

from bot.health import find_problems
from bot.state import BotState


def test_no_problem_when_bot_ran_today():
    s = BotState(last_run="2026-12-07", last_rebalance="2026-12-07")
    assert find_problems(date(2026, 12, 7), True, s) == []


def test_missing_run_on_trading_day_is_reported():
    s = BotState(last_run="2026-12-04", last_rebalance="2026-11-01")
    problems = find_problems(date(2026, 12, 7), True, s)
    assert len(problems) == 2 and "keinen erfolgreichen Lauf" in problems[0]


def test_holiday_is_fine():
    assert find_problems(date(2026, 12, 25), False, BotState()) == []
