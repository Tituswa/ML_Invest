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

    def was_trading_day(self, day) -> bool:
        """War `day` ein Börsentag (kein Wochenende, kein Feiertag)?"""
        from alpaca.trading.requests import GetCalendarRequest
        days = self.client.get_calendar(GetCalendarRequest(start=day, end=day))
        return any(str(d.date)[:10] == str(day) for d in days)

    def _sessions(self, now):
        """Börsentage rund um `now` als Liste (Datum, Eröffnung, Schluss), Zeiten in New York."""
        from datetime import timedelta

        import pandas as pd
        from alpaca.trading.requests import GetCalendarRequest

        days = self.client.get_calendar(GetCalendarRequest(start=(now - timedelta(days=10)).date(),
                                                           end=(now + timedelta(days=10)).date()))

        def at(day, t, default):
            hour, minute = (t.hour, t.minute) if hasattr(t, "hour") else default
            return pd.Timestamp(day).replace(hour=hour, minute=minute).tz_localize("America/New_York")

        sessions = []
        for d in days:
            day = pd.Timestamp(str(d.date)[:10]).date()
            sessions.append((day, at(day, getattr(d, "open", None), (9, 30)), at(day, d.close, (16, 0))))
        return sorted(sessions)

    def last_closed_trading_day(self):
        """Der letzte Börsentag, dessen Handel schon beendet ist (Datum in New York)."""
        import pandas as pd

        now = pd.Timestamp.now(tz="America/New_York")
        closed = [day for day, _, close in self._sessions(now) if close <= now]
        return max(closed) if closed else None

    def trading_day_to_check(self):
        """
        Für den Gesundheitscheck: der letzte Börsentag, für den der Bot sicher fertig sein
        muss. Das ist der Fall, sobald der nächste Börsentag eröffnet hat, denn bis dahin
        darf ein verspäteter Lauf den Tag noch nachholen.
        """
        import pandas as pd

        now = pd.Timestamp.now(tz="America/New_York")
        sessions = self._sessions(now)
        done = [day for (day, _, _), (_, next_open, _) in zip(sessions, sessions[1:]) if next_open <= now]
        return max(done) if done else None

    def equity_history(self, days: int = 30) -> dict:
        """
        Depotwert zum Börsenschluss der letzten Tage aus dem Verlauf bei Alpaca: {Datum: Wert}.
        Alpaca gibt je Tag einen Zeitstempel um Mitternacht New Yorker Zeit zurück.
        """
        import pandas as pd
        from alpaca.trading.requests import GetPortfolioHistoryRequest

        hist = self.client.get_portfolio_history(GetPortfolioHistoryRequest(period=f"{days}D", timeframe="1D"))
        out = {}
        for ts, value in zip(hist.timestamp or [], hist.equity or []):
            if value is None or float(value) <= 0:
                continue  # Tage vor der ersten Einzahlung
            day = pd.Timestamp(ts, unit="s", tz="UTC").tz_convert("America/New_York").date()
            out[day] = float(value)
        return out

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
        deadline = time.time() + timeout_s
        pending = set(order_ids)
        while pending and time.time() < deadline:
            for oid in list(pending):
                status = str(self.client.get_order_by_id(oid).status.value)
                if status in FINAL_ORDER_STATUS:
                    pending.discard(oid)
            if pending:
                time.sleep(3)
        if pending:
            log.warning("%d Orders nach %ds noch offen.", len(pending), timeout_s)

    def _wait_and_update(self, tracked: list[tuple[str, dict]], what: str) -> None:
        """
        Wartet auf die Orders und trägt danach den endgültigen Status ins Ergebnis ein.
        Fehler beim Warten brechen den Lauf NICHT ab, die Orders sind ja schon unterwegs.
        """
        if not tracked:
            return
        try:
            self._wait_for_orders([oid for oid, _ in tracked])
        except Exception as exc:  # noqa: BLE001
            log.warning("Warten auf %s fehlgeschlagen: %s", what, exc)
        for oid, result in tracked:
            try:
                result["status"] = str(self.client.get_order_by_id(oid).status.value)
            except Exception as exc:  # noqa: BLE001
                log.warning("Status der Order für %s nicht abrufbar: %s", result["symbol"], exc)

    def execute(self, orders: list[PlannedOrder], queued: bool = False) -> list[dict]:
        """
        queued=True: Die Börse ist geschlossen. Alpaca reiht die Orders ein und führt sie
        zur Eröffnung des nächsten Börsentags aus. Dann wird nicht auf die Ausführung
        gewartet, und das Geld aus den Verkäufen ist für die Käufe schon eingeplant.
        """
        from alpaca.trading.enums import OrderSide, TimeInForce
        from alpaca.trading.requests import MarketOrderRequest

        results: list[dict] = []
        held = self.positions() if queued else {}
        # Alte, noch offene Orders stornieren, damit nichts doppelt läuft
        self.client.cancel_orders()

        def record(order: PlannedOrder, status: str, detail: str = "") -> dict:
            row = {"symbol": order.symbol, "side": order.side, "notional": order.notional,
                   "close_all": order.close_all, "status": status, "detail": detail}
            results.append(row)
            return row

        # 1. Verkäufe
        sells: list[tuple[str, dict]] = []   # (Order ID, Ergebniszeile); IDs werden nicht gespeichert
        for order in (o for o in orders if o.side == "sell"):
            try:
                if order.close_all:
                    resp = self.client.close_position(order.symbol)
                else:
                    resp = self.client.submit_order(MarketOrderRequest(
                        symbol=order.symbol, notional=order.notional,
                        side=OrderSide.SELL, time_in_force=TimeInForce.DAY))
                sells.append((str(resp.id), record(order, "submitted")))
            except Exception as exc:  # noqa: BLE001
                log.error("Verkauf %s fehlgeschlagen: %s", order.symbol, exc)
                record(order, "error", str(exc))
        if queued:
            # Verkäufe laufen erst zur Eröffnung: ihr Erlös (zum letzten Kurs geschätzt) zählt schon mit
            proceeds = sum(held.get(r["symbol"], 0.0) if r["close_all"] else r["notional"]
                           for _, r in sells)
            cash = (self.account().cash + proceeds) * 0.995
        else:
            self._wait_and_update(sells, "Verkäufe")
            cash = self.account().cash * 0.995

        # 2. Käufe, notfalls verkleinert, damit nie mehr als das Bargeld ausgegeben wird
        buys = [o for o in orders if o.side == "buy"]
        total = sum(o.notional for o in buys)
        scale = min(1.0, cash / total) if total > 0 else 1.0
        if scale < 1.0:
            log.warning("Nicht genug Bargeld: Käufe werden auf %.0f %% verkleinert.", scale * 100)
        bought: list[tuple[str, dict]] = []
        for order in buys:
            amount = round(order.notional * scale, 2)
            if amount < 1:
                continue  # Alpaca Minimum ist 1 $
            try:
                resp = self.client.submit_order(MarketOrderRequest(
                    symbol=order.symbol, notional=amount,
                    side=OrderSide.BUY, time_in_force=TimeInForce.DAY))
                order.notional = amount
                bought.append((str(resp.id), record(order, "submitted")))
            except Exception as exc:  # noqa: BLE001
                log.error("Kauf %s fehlgeschlagen: %s", order.symbol, exc)
                record(order, "error", str(exc))
        # 3. Auf die Käufe warten, damit Bericht und Protokoll das echte Depot zeigen
        if queued:
            for _, row in sells + bought:
                row["status"] = "eingereiht"
                row["detail"] = "wird zur nächsten Eröffnung ausgeführt"
        else:
            self._wait_and_update(bought, "Käufe")
        return results

    # Nur lesen: Momentaufnahme des Depots

    def snapshot(self, order_limit: int = 50) -> dict:
        """
        Liest Konto, Positionen und die letzten Orders. Gibt KEINE Orders auf.
        Kontonummer und Order IDs werden bewusst nicht übernommen.
        """
        from alpaca.trading.enums import QueryOrderStatus
        from alpaca.trading.requests import GetOrdersRequest

        acc = self.client.get_account()
        positions = [{
            "symbol": p.symbol,
            "qty": _num(p.qty),
            "avg_entry_price": _num(p.avg_entry_price),
            "current_price": _num(p.current_price),
            "market_value": _num(p.market_value),
            "unrealized_pl": _num(p.unrealized_pl),
            "unrealized_plpc": _num(p.unrealized_plpc),
        } for p in self.client.get_all_positions()]
        orders = [{
            "symbol": o.symbol,
            "side": _enum(o.side),
            "notional": _num(o.notional),
            "qty": _num(o.qty),
            "filled_qty": _num(o.filled_qty),
            "filled_avg_price": _num(o.filled_avg_price),
            "status": _enum(o.status),
            "submitted_at": o.submitted_at.isoformat() if o.submitted_at else None,
            "filled_at": o.filled_at.isoformat() if o.filled_at else None,
        } for o in self.client.get_orders(GetOrdersRequest(status=QueryOrderStatus.ALL, limit=order_limit))]
        return {
            "account": {
                "equity": _num(acc.equity),
                "cash": _num(acc.cash),
                "last_equity": _num(acc.last_equity),
            },
            "positions": positions,
            "orders": orders,
        }


FINAL_ORDER_STATUS = {"filled", "canceled", "expired", "rejected", "done_for_day"}


def _num(value) -> float | None:
    """Alpaca liefert Zahlen oft als Text ("123.45"). Hier wird daraus eine Zahl."""
    return None if value is None or value == "" else float(value)


def _enum(value) -> str | None:
    return None if value is None else str(getattr(value, "value", value))


@dataclass
class SimulatedBroker:
    """Ein einfaches Depot im Arbeitsspeicher. Führt Orders sofort zu `prices` aus."""

    cash: float = 100_000.0
    prices: dict[str, float] = field(default_factory=dict)
    shares: dict[str, float] = field(default_factory=dict)
    is_open: bool = True
    last_closed: object = None  # letzter abgeschlossener Börsentag (date), für geschlossene Börse
    history: dict = field(default_factory=dict)  # Depotwert je Tag, wie der Verlauf bei Alpaca

    def market_is_open(self) -> bool:
        return self.is_open

    def last_closed_trading_day(self):
        return self.last_closed

    def was_trading_day(self, day) -> bool:
        return self.is_open

    def positions(self) -> dict[str, float]:
        return {s: q * self.prices[s] for s, q in self.shares.items() if q > 1e-9}

    def account(self) -> AccountInfo:
        equity = self.cash + sum(self.positions().values())
        return AccountInfo(equity=equity, cash=self.cash, last_equity=equity)

    def tradable_symbols(self) -> set[str]:
        return set(self.prices)

    def equity_history(self, days: int = 30) -> dict:
        return dict(self.history)

    def snapshot(self, order_limit: int = 50) -> dict:
        acc = self.account()
        positions = [{"symbol": s, "qty": q, "avg_entry_price": None, "current_price": self.prices[s],
                      "market_value": q * self.prices[s], "unrealized_pl": None, "unrealized_plpc": None}
                     for s, q in self.shares.items() if q > 1e-9]
        return {"account": {"equity": acc.equity, "cash": acc.cash, "last_equity": acc.last_equity},
                "positions": positions, "orders": []}

    def execute(self, orders: list[PlannedOrder], queued: bool = False) -> list[dict]:
        # Vereinfachung: auch eingereihte Orders werden sofort zum bekannten Kurs ausgeführt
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
