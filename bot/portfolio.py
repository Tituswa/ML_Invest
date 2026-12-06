"""
Vom Modell zur Kauf und Verkaufsliste.

1. select_portfolio: Welche Aktien wollen wir halten?
2. target_weights:   Wie viel Prozent des Depots bekommt jede Aktie?
3. plan_orders:      Was muss gekauft oder verkauft werden, um vom
                     aktuellen Depot zum Zieldepot zu kommen?
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import pandas as pd


@dataclass
class PlannedOrder:
    symbol: str
    side: str            # "buy" oder "sell"
    notional: float      # Betrag in US Dollar
    close_all: bool = False  # True = komplette Position verkaufen

    def __str__(self) -> str:
        if self.close_all:
            return f"VERKAUFE alles  {self.symbol:<6} (ca. {self.notional:,.2f} $)"
        verb = "KAUFE   " if self.side == "buy" else "VERKAUFE"
        return f"{verb}        {self.symbol:<6} für {self.notional:,.2f} $"


def select_portfolio(scores: pd.Series, current: Iterable[str], top_n: int, keep_rank: int) -> list[str]:
    """
    Wählt die Aktien für das Zieldepot.

    Regel mit "Puffer":
      * Aktien, die wir schon halten, bleiben, solange sie unter den besten
        `keep_rank` sind. Das vermeidet ständiges Kaufen und Verkaufen wegen
        kleiner Änderungen in der Rangliste.
      * Die freien Plätze werden mit den bestbewerteten neuen Aktien gefüllt.
    """
    ranked = scores.sort_values(ascending=False).index.tolist()
    position = {symbol: i for i, symbol in enumerate(ranked)}

    keep = sorted(
        (s for s in set(current) if s in position and position[s] < keep_rank),
        key=lambda s: position[s],
    )[:top_n]
    fill = [s for s in ranked if s not in keep][: top_n - len(keep)]
    return keep + fill


def target_weights(symbols: list[str], max_weight: float, cash_buffer: float) -> dict[str, float]:
    """Gleichgewichtung: jede Aktie bekommt den gleichen Anteil (höchstens max_weight)."""
    if not symbols:
        return {}
    weight = min((1 - cash_buffer) / len(symbols), max_weight)
    return {s: weight for s in symbols}


def plan_orders(
    weights: dict[str, float],
    positions: dict[str, float],
    equity: float,
    min_trade_usd: float,
) -> list[PlannedOrder]:
    """
    Vergleicht Ziel und Ist.

    weights:   Zielgewichte, z.B. {"AAPL": 0.049, ...}
    positions: aktueller Marktwert je Aktie in $, z.B. {"AAPL": 812.50, ...}
    equity:    Gesamtwert des Depots (Aktien + Bargeld)

    Verkäufe kommen zuerst in die Liste, damit danach Geld für Käufe da ist.
    """
    sells: list[PlannedOrder] = []
    buys: list[PlannedOrder] = []

    for symbol, value in positions.items():
        if symbol not in weights and value > 0:
            sells.append(PlannedOrder(symbol, "sell", round(value, 2), close_all=True))

    for symbol, weight in weights.items():
        target_value = weight * equity
        diff = target_value - positions.get(symbol, 0.0)
        if abs(diff) < min_trade_usd:
            continue  # Kleinkram ignorieren
        side = "buy" if diff > 0 else "sell"
        (buys if side == "buy" else sells).append(PlannedOrder(symbol, side, round(abs(diff), 2)))

    return sells + sorted(buys, key=lambda o: -o.notional)
