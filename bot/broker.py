"""
Verbindung zum Depot.

AlpacaPaperBroker  spricht mit dem Alpaca PAPIERDEPOT (Spielgeld).
                   Die Adresse für echtes Geld ist absichtlich NICHT eingebaut.
SimulatedBroker    ein Depot nur im Arbeitsspeicher, für Tests und Probeläufe.

Beide haben die gleichen Methoden, deshalb kann der restliche Code mit
beiden arbeiten, ohne zu wissen, welches gerade benutzt wird.
"""

from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field

from .portfolio import PlannedOrder

log = logging.getLogger(__name__)


@dataclass
class AccountInfo:
    equity: float   # Gesamtwert (Aktien + Bargeld)
    cash: float     # Bargeld
    last_equity: float  # Gesamtwert zum letzten Börsenschluss


class AlpacaPaperBroker:
    def __init__(self) -> None:
        from alpaca.trading.client import TradingClient

        key = os.getenv("ALPACA_API_KEY")
        secret = os.getenv("ALPACA_SECRET_KEY")
        if not key or not secret:
            raise RuntimeError("ALPACA_API_KEY und ALPACA_SECRET_KEY müssen gesetzt sein.")
        # paper=True ist fest eingestellt: dieser Bot handelt nur mit Spielgeld.
        self.client = TradingClient(key, secret, paper=True)

    # Informationen abfragen

    def market_is_open(self) -> bool:
        return bool(self.client.get_clock().is_open)

    def account(self) -> AccountInfo:
        acc = self.client.get_account()
        if acc.trading_blocked:
            raise RuntimeError("Das Alpaca Konto ist für den Handel gesperrt.")
        return AccountInfo(equity=float(acc.equity), cash=float(acc.cash), last_equity=float(acc.last_equity))

    def positions(self) -> dict[str, float]:
        """Aktueller Marktwert je Aktie in $."""
        return {p.symbol: float(p.market_value) for p in self.client.get_all_positions()}

    def tradable_symbols(self) -> set[str]:
        """Alle US Aktien, die bei Alpaca handelbar sind und Bruchstücke erlauben."""
        from alpaca.trading.enums import AssetClass, AssetStatus
        from alpaca.trading.requests import GetAssetsRequest

        assets = self.client.get_all_assets(
            GetAssetsRequest(status=AssetStatus.ACTIVE, asset_class=AssetClass.US_EQUITY)
        )
        return {a.symbol for a in assets if a.tradable and a.fractionable}

    # Handeln

    def _wait_for_orders(self, order_ids: list[str], timeout_s: int = 120) -> None:
        """Wartet, bis die Orders ausgeführt (oder endgültig abgelehnt) sind."""
        final = {"filled", "canceled", "expired", "rejected", "done_for_day"}
        deadline = time.time() + timeout_s
        pending = set(order_ids)
        while pending and time.time() < deadline:
            for oid in list(pending):
                status = str(self.client.get_order_by_id(oid).status.value)
                if status in final:
                    pending.discard(oid)
            if pending:
                time.sleep(3)
        if pending:
            log.warning("%d Orders nach %ds noch offen.", len(pending), timeout_s)

    def execute(self, orders: list[PlannedOrder]) -> list[dict]:
        from alpaca.trading.enums import OrderSide, TimeInForce
        from alpaca.trading.requests import MarketOrderRequest

        results: list[dict] = []
        # Alte, noch offene Orders stornieren, damit nichts doppelt läuft
        self.client.cancel_orders()

        def record(order: PlannedOrder, status: str, detail: str = "") -> None:
            results.append({"symbol": order.symbol, "side": order.side, "notional": order.notional,
                            "close_all": order.close_all, "status": status, "detail": detail})

        # 1. Verkäufe
        sell_ids = []
        for order in (o for o in orders if o.side == "sell"):
            try:
                if order.close_all:
                    resp = self.client.close_position(order.symbol)
                else:
                    resp = self.client.submit_order(MarketOrderRequest(
                        symbol=order.symbol, notional=order.notional,
                        side=OrderSide.SELL, time_in_force=TimeInForce.DAY))
                sell_ids.append(str(resp.id))
                record(order, "submitted")
            except Exception as exc:  # noqa: BLE001
                log.error("Verkauf %s fehlgeschlagen: %s", order.symbol, exc)
                record(order, "error", str(exc))
        if sell_ids:
            self._wait_for_orders(sell_ids)

        # 2. Käufe, notfalls verkleinert, damit nie mehr als das Bargeld ausgegeben wird
        buys = [o for o in orders if o.side == "buy"]
        cash = self.account().cash * 0.995
        total = sum(o.notional for o in buys)
        scale = min(1.0, cash / total) if total > 0 else 1.0
        if scale < 1.0:
            log.warning("Nicht genug Bargeld: Käufe werden auf %.0f %% verkleinert.", scale * 100)
        for order in buys:
            amount = round(order.notional * scale, 2)
            if amount < 1:
                continue  # Alpaca Minimum ist 1 $
            try:
                self.client.submit_order(MarketOrderRequest(
                    symbol=order.symbol, notional=amount,
                    side=OrderSide.BUY, time_in_force=TimeInForce.DAY))
                order.notional = amount
                record(order, "submitted")
            except Exception as exc:  # noqa: BLE001
                log.error("Kauf %s fehlgeschlagen: %s", order.symbol, exc)
                record(order, "error", str(exc))
        return results


@dataclass
class SimulatedBroker:
    """Ein einfaches Depot im Arbeitsspeicher. Führt Orders sofort zu `prices` aus."""

    cash: float = 100_000.0
    prices: dict[str, float] = field(default_factory=dict)
    shares: dict[str, float] = field(default_factory=dict)
    is_open: bool = True

    def market_is_open(self) -> bool:
        return self.is_open

    def positions(self) -> dict[str, float]:
        return {s: q * self.prices[s] for s, q in self.shares.items() if q > 1e-9}

    def account(self) -> AccountInfo:
        equity = self.cash + sum(self.positions().values())
        return AccountInfo(equity=equity, cash=self.cash, last_equity=equity)

    def tradable_symbols(self) -> set[str]:
        return set(self.prices)

    def execute(self, orders: list[PlannedOrder]) -> list[dict]:
        results = []
        for order in sorted(orders, key=lambda o: o.side != "sell"):  # erst verkaufen
            price = self.prices[order.symbol]
            if order.side == "sell":
                qty = self.shares.get(order.symbol, 0.0) if order.close_all else min(
                    order.notional / price, self.shares.get(order.symbol, 0.0))
                self.shares[order.symbol] = self.shares.get(order.symbol, 0.0) - qty
                self.cash += qty * price
            else:
                amount = min(order.notional, self.cash)
                self.shares[order.symbol] = self.shares.get(order.symbol, 0.0) + amount / price
                self.cash -= amount
            results.append({"symbol": order.symbol, "side": order.side, "notional": order.notional,
                            "close_all": order.close_all, "status": "filled", "detail": "simuliert"})
        return results
