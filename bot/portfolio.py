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


def filter_candidates(
    features_today: pd.DataFrame,
    last_close: pd.Series,
    min_price: float,
    vol_exclude_top: float | None,
) -> pd.DataFrame:
    """
    Entfernt Aktien, die wir grundsätzlich nicht kaufen wollen:
      * Kurs unter `min_price` (sehr billige Aktien sind oft besonders riskant)
      * die schwankungsstärksten Aktien: `vol_exclude_top=0.20` schließt die
        oberen 20 % aus. Das Merkmal "vol_63" ist bereits ein Rang von 0 bis 1
        (1 = höchste Schwankung der letzten 63 Handelstage), deshalb reicht
        ein einfacher Vergleich.
    """
    keep = last_close.reindex(features_today.index) >= min_price
    if vol_exclude_top:
        keep &= features_today["vol_63"] <= 1 - vol_exclude_top
    return features_today[keep]


def select_portfolio(
    scores: pd.Series,
    current: Iterable[str],
    top_n: int,
    keep_rank: int,
    sectors: dict[str, str] | None = None,
    max_per_sector: int | None = None,
) -> list[str]:
    """
    Wählt die Aktien für das Zieldepot.

    Regel mit "Puffer":
      * Aktien, die wir schon halten, bleiben, solange sie unter den besten
        `keep_rank` sind. Das vermeidet ständiges Kaufen und Verkaufen wegen
        kleiner Änderungen in der Rangliste.
      * Die freien Plätze werden mit den bestbewerteten neuen Aktien gefüllt.

    Branchengrenze (gegen Klumpenrisiko):
      * Aus einer Branche kommen höchstens `max_per_sector` Aktien ins Depot.
        Ist eine Branche voll, wird die nächstbeste Aktie aus einer anderen
        Branche genommen, auch wenn ihre Punktzahl etwas niedriger ist.
      * Aktien ohne bekannte Branche zählen nicht gegen die Grenze.
    """
    ranked = scores.sort_values(ascending=False).index.tolist()
    position = {symbol: i for i, symbol in enumerate(ranked)}
    sectors = sectors or {}
    per_sector: dict[str, int] = {}
    chosen: list[str] = []

    def try_add(symbol: str) -> None:
        if len(chosen) >= top_n or symbol in chosen:
            return
        sector = sectors.get(symbol)
        if max_per_sector is not None and sector not in (None, "Unbekannt"):
            if per_sector.get(sector, 0) >= max_per_sector:
                return  # Branche ist schon voll
            per_sector[sector] = per_sector.get(sector, 0) + 1
        chosen.append(symbol)

    # 1. Gehaltene Aktien behalten, solange sie gut genug sind (beste zuerst)
    for symbol in sorted((s for s in set(current) if s in position and position[s] < keep_rank),
                         key=lambda s: position[s]):
        try_add(symbol)
    # 2. Freie Plätze nach Rangliste auffüllen
    for symbol in ranked:
        try_add(symbol)
    return chosen


WEIGHTINGS = {"equal": "gleich gewichtet", "inverse_vol": "nach Risiko gewichtet"}


def target_weights(symbols: list[str], max_weight: float, cash_buffer: float,
                   method: str = "equal", vol: pd.Series | None = None) -> dict[str, float]:
    """
    Zielgewicht je Aktie.

    method="equal":        jede Aktie bekommt den gleichen Anteil (höchstens max_weight).
    method="inverse_vol":  ruhige Aktien bekommen mehr, wilde weniger (Gewicht ~ 1 / Schwankung).
                           So trägt jede Aktie ungefähr gleich viel zum Risiko bei.
                           `vol` = Schwankung je Aktie. Fehlt sie, gilt der Durchschnitt.
                           Was über max_weight hinausgeht, wird auf die anderen verteilt.
    """
    if not symbols:
        return {}
    invested = 1 - cash_buffer
    if method == "equal":
        weight = min(invested / len(symbols), max_weight)
        return {s: weight for s in symbols}
    if method != "inverse_vol":
        raise ValueError(f"Unbekannte Gewichtung: {method}")
    v = (vol if vol is not None else pd.Series(dtype=float)).reindex(symbols)
    v = v.where(v > 0)
    v = v.fillna(v.median() if v.notna().any() else 1.0)
    raw = 1 / v
    weights = pd.Series(0.0, index=symbols)
    free = list(symbols)
    budget = invested
    while free:  # Obergrenze einhalten und den Rest neu verteilen
        share = raw[free] / raw[free].sum() * budget
        over = share[share > max_weight]
        if over.empty:
            weights[free] = share
            break
        weights[over.index] = max_weight
        budget -= max_weight * len(over)
        free = [s for s in free if s not in over.index]
    return {s: float(weights[s]) for s in symbols}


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
