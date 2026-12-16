"""
Tests der Alpaca Anbindung mit einem NACHGEBAUTEN Alpaca Konto.
Die echte Verbindung zu Alpaca wird hier nicht getestet.
"""

import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from alpaca.trading.enums import OrderSide, OrderStatus

from bot import broker as broker_mod
from bot.broker import AlpacaPaperBroker
from bot.portfolio import PlannedOrder
from bot.snapshot import write_snapshot


class FakeClient:
    """Verhält sich wie Alpaca: Orders sind erst 'new' und nach zwei Abfragen 'filled'."""

    def __init__(self, reject: set[str] = frozenset()):
        self.polls: dict[str, int] = {}
        self.symbols: dict[str, str] = {}
        self.reject = reject
        self.submitted: list = []

    def _new(self, symbol):
        oid = f"id{len(self.symbols)}"
        self.symbols[oid] = symbol
        self.polls[oid] = 0
        return SimpleNamespace(id=oid)

    def cancel_orders(self):
        return []

    def close_position(self, symbol):
        return self._new(symbol)

    def submit_order(self, request):
        self.submitted.append(request)
        return self._new(request.symbol)

    def get_order_by_id(self, oid):
        self.polls[oid] += 1
        if self.symbols[oid] in self.reject:
            status = OrderStatus.REJECTED
        else:
            status = OrderStatus.FILLED if self.polls[oid] >= 2 else OrderStatus.NEW
        return SimpleNamespace(status=status)

    def get_account(self):
        return SimpleNamespace(trading_blocked=False, equity="10500.50", cash="2000", last_equity="10000")

    def get_all_positions(self):
        return [SimpleNamespace(symbol="AAPL", qty="10.5", avg_entry_price="190", current_price="200",
                                market_value="2100", unrealized_pl="105", unrealized_plpc="0.0526")]

    def get_orders(self, request):
        return [SimpleNamespace(symbol="AAPL", side=OrderSide.BUY, notional="2000", qty=None,
                                filled_qty="10.5", filled_avg_price="190", status=OrderStatus.FILLED,
                                submitted_at=datetime(2026, 12, 7, 18, 15, tzinfo=timezone.utc),
                                filled_at=datetime(2026, 12, 7, 18, 15, 2, tzinfo=timezone.utc))]


@pytest.fixture
def fake_broker(monkeypatch):
    monkeypatch.setattr(broker_mod.time, "sleep", lambda s: None)  # Tests nicht warten lassen
    b = AlpacaPaperBroker.__new__(AlpacaPaperBroker)  # ohne echte Schlüssel
    b.client = FakeClient()
    return b


def test_execute_waits_for_buys_and_records_final_status(fake_broker):
    orders = [PlannedOrder("OLD", "sell", 500, close_all=True),
              PlannedOrder("AAPL", "buy", 1000), PlannedOrder("MSFT", "buy", 900)]
    results = fake_broker.execute(orders)
    assert [r["symbol"] for r in results] == ["OLD", "AAPL", "MSFT"]
    assert all(r["status"] == "filled" for r in results)
    assert all(fake_broker.client.polls[oid] >= 2 for oid in fake_broker.client.polls)
    assert not any("id" in r for r in results)  # keine Order IDs im Ergebnis


def test_rejected_buy_is_reported(fake_broker):
    fake_broker.client.reject = {"MSFT"}
    results = fake_broker.execute([PlannedOrder("AAPL", "buy", 1000), PlannedOrder("MSFT", "buy", 900)])
    assert {r["symbol"]: r["status"] for r in results} == {"AAPL": "filled", "MSFT": "rejected"}


def test_wait_errors_do_not_abort(fake_broker):
    def broken(oid):
        raise ConnectionError("Netzwerk weg")
    fake_broker.client.get_order_by_id = broken
    results = fake_broker.execute([PlannedOrder("AAPL", "buy", 1000)])
    assert results[0]["status"] == "submitted"  # Order ist raus, Lauf geht weiter


def test_snapshot_and_report(fake_broker, tmp_project):
    snap = fake_broker.snapshot()
    assert snap["account"] == {"equity": 10500.5, "cash": 2000.0, "last_equity": 10000.0}
    assert snap["positions"][0]["qty"] == 10.5
    assert snap["orders"][0]["side"] == "buy" and snap["orders"][0]["status"] == "filled"

    write_snapshot(snap, {"AAPL": "Information Technology"})
    data = json.loads((tmp_project / "reports" / "depot.json").read_text())
    assert data["positions"][0]["sector"] == "Information Technology"
    md = (tmp_project / "reports" / "depot.md").read_text()
    assert "| AAPL | Information Technology |" in md
    assert "ausgeführt" in md and "+5.26%" in md and "+5.00%" in md


def test_queued_orders_when_market_closed(fake_broker):
    # Börse zu: AAPL (2100 $) wird verkauft, der Erlös zählt für den Kauf schon mit (Bargeld 2000 $)
    orders = [PlannedOrder("AAPL", "sell", 2100, close_all=True), PlannedOrder("MSFT", "buy", 4000)]
    results = fake_broker.execute(orders, queued=True)
    assert fake_broker.client.polls == {"id0": 0, "id1": 0}  # kein Warten auf die Ausführung
    assert all(r["status"] == "eingereiht" for r in results)
    assert fake_broker.client.submitted[-1].notional == 4000  # nicht verkleinert


def test_equity_history_uses_new_york_dates(fake_broker):
    # Alpaca: Zeitstempel je Tag um Mitternacht New York (05:00 UTC im Winter)
    stamps = [int(datetime(2026, 12, d, 5, 0, tzinfo=timezone.utc).timestamp()) for d in (3, 4, 7)]
    fake_broker.client.get_portfolio_history = lambda req: SimpleNamespace(
        timestamp=stamps, equity=[0.0, 100000.0, 99747.81])
    from datetime import date
    assert fake_broker.equity_history() == {date(2026, 12, 4): 100000.0, date(2026, 12, 7): 99747.81}
