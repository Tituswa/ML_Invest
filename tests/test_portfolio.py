import pandas as pd
import pytest

from bot.portfolio import plan_orders, select_portfolio, target_weights


def test_select_keeps_holdings_within_buffer():
    scores = pd.Series({f"S{i}": 100 - i for i in range(50)})  # S0 ist am besten
    chosen = select_portfolio(scores, current=["S30", "S45"], top_n=5, keep_rank=40)
    assert "S30" in chosen          # Rang 30 < 40 -> bleibt
    assert "S45" not in chosen      # Rang 45 >= 40 -> fliegt raus
    assert chosen == ["S30", "S0", "S1", "S2", "S3"]


def test_target_weights_respects_cap():
    w = target_weights(["A", "B"], max_weight=0.08, cash_buffer=0.02)
    assert w == {"A": 0.08, "B": 0.08}
    w = target_weights([f"S{i}" for i in range(20)], max_weight=0.08, cash_buffer=0.02)
    assert sum(w.values()) == pytest.approx(0.98)


def test_plan_orders_sells_first_and_ignores_small():
    weights = {"A": 0.5, "B": 0.48}
    positions = {"A": 500.0, "C": 300.0, "B": 300.0}
    orders = plan_orders(weights, positions, equity=1000.0, min_trade_usd=25)
    assert orders[0].symbol == "C" and orders[0].close_all
    assert [o.symbol for o in orders] == ["C", "B"]  # A ist schon richtig gewichtet
    assert orders[1].side == "buy" and orders[1].notional == pytest.approx(180.0)
