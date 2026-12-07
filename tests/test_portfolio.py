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


def test_sector_cap_limits_concentration():
    scores = pd.Series({f"S{i}": 100 - i for i in range(30)})
    # Die 10 besten Aktien sind alle aus derselben Branche
    sectors = {f"S{i}": "Tech" if i < 10 else f"Branche{i % 4}" for i in range(30)}
    chosen = select_portfolio(scores, [], top_n=10, keep_rank=20, sectors=sectors, max_per_sector=4)
    assert len(chosen) == 10
    assert sum(sectors[s] == "Tech" for s in chosen) == 4
    assert chosen[:4] == ["S0", "S1", "S2", "S3"]  # die besten Tech Aktien bleiben


def test_sector_cap_applies_to_holdings_and_ignores_unknown():
    scores = pd.Series({f"S{i}": 100 - i for i in range(30)})
    sectors = {f"S{i}": "Tech" for i in range(6)}  # S6 bis S29 ohne bekannte Branche
    chosen = select_portfolio(scores, current=["S5", "S4", "S3"], top_n=6, keep_rank=20,
                              sectors=sectors, max_per_sector=2)
    assert chosen[:2] == ["S3", "S4"]   # gehaltene Tech Aktien, aber nur 2 erlaubt
    assert "S5" not in chosen
    assert chosen[2:] == ["S6", "S7", "S8", "S9"]


def test_no_cap_when_disabled():
    scores = pd.Series({f"S{i}": 100 - i for i in range(10)})
    sectors = {f"S{i}": "Tech" for i in range(10)}
    assert len(select_portfolio(scores, [], 5, 10, sectors=sectors, max_per_sector=None)) == 5


def test_filter_candidates_excludes_most_volatile_and_cheap():
    from bot.portfolio import filter_candidates
    X = pd.DataFrame({"vol_63": [0.1, 0.5, 0.79, 0.81, 1.0, 0.2]}, index=list("ABCDEF"))
    close = pd.Series({"A": 50, "B": 50, "C": 50, "D": 50, "E": 50, "F": 3})
    kept = filter_candidates(X, close, min_price=5, vol_exclude_top=0.2)
    assert list(kept.index) == ["A", "B", "C"]   # D, E zu volatil, F zu billig
    assert list(filter_candidates(X, close, 5, None).index) == list("ABCDE")


def test_inverse_vol_weights_respect_cap_and_budget():
    import pandas as pd
    from bot.portfolio import target_weights
    symbols = [f"S{i}" for i in range(20)]
    vol = pd.Series([0.005] + [0.02] * 18 + [0.06], index=symbols)
    w = target_weights(symbols, max_weight=0.08, cash_buffer=0.02, method="inverse_vol", vol=vol)
    assert abs(sum(w.values()) - 0.98) < 1e-9
    assert w["S0"] == 0.08                      # sehr ruhig, aber gedeckelt
    assert w["S19"] < w["S1"] < w["S0"]         # wilder = weniger
    equal = target_weights(symbols, 0.08, 0.02)
    assert len(set(equal.values())) == 1
