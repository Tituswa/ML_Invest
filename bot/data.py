"""
Kursdaten laden.

Ergebnis ist immer ein Paar aus zwei Tabellen ("wide format"):

    close:  Zeilen = Handelstage, Spalten = Aktien, Werte = Schlusskurs
    volume: gleiche Form, Werte = Handelsvolumen

Die Kurse sind um Splits und Dividenden bereinigt. Nur so sind Renditen
über lange Zeiträume vergleichbar.

Quellen:
  * "alpaca"   (Standard, braucht ALPACA_API_KEY und ALPACA_SECRET_KEY)
  * "yfinance" (Yahoo Finance, ohne Schlüssel, praktisch zum lokalen Ausprobieren)
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import datetime

import pandas as pd

from .config import SETTINGS

log = logging.getLogger(__name__)

NY = "America/New_York"


@dataclass
class PriceData:
    close: pd.DataFrame
    volume: pd.DataFrame

    def subset(self, symbols: list[str]) -> "PriceData":
        cols = [s for s in symbols if s in self.close.columns]
        return PriceData(self.close[cols], self.volume[cols])


def today_ny() -> pd.Timestamp:
    """Heutiges Datum in New York (dort ist die Börse)."""
    return pd.Timestamp.now(tz=NY).normalize()


def _chunks(items: list[str], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def _alpaca_keys() -> tuple[str, str]:
    key = os.getenv("ALPACA_API_KEY")
    secret = os.getenv("ALPACA_SECRET_KEY")
    if not key or not secret:
        raise RuntimeError(
            "ALPACA_API_KEY und ALPACA_SECRET_KEY fehlen. "
            "Lokal kannst du stattdessen --provider yfinance nutzen."
        )
    return key, secret


def _load_alpaca(symbols: list[str], start: datetime, end: datetime, adjustment: str = "all") -> PriceData:
    from alpaca.common.exceptions import APIError
    from alpaca.data.enums import Adjustment, DataFeed
    from alpaca.data.historical import StockHistoricalDataClient
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame

    key, secret = _alpaca_keys()
    client = StockHistoricalDataClient(key, secret)

    def request(chunk: list[str], feed: str) -> pd.DataFrame:
        return client.get_stock_bars(StockBarsRequest(
            symbol_or_symbols=chunk,
            timeframe=TimeFrame.Day,
            start=start,
            end=end,
            adjustment=Adjustment(adjustment),
            feed=DataFeed(feed),
        )).df

    def fetch(feed: str) -> pd.DataFrame:
        frames, skipped = [], []
        for chunk in _chunks(symbols, 100):  # in Paketen à 100 Aktien abfragen
            try:
                df = request(chunk, feed)
            except APIError:
                if len(chunk) == 1:
                    raise
                # Ein ungültiges Symbol (z.B. eine längst aufgelöste Firma) kann das
                # ganze Paket scheitern lassen -> einzeln versuchen, Fehler überspringen
                df_parts, failed = [], []
                for symbol in chunk:
                    try:
                        df_parts.append(request([symbol], feed))
                    except APIError:
                        failed.append(symbol)
                if not df_parts:
                    raise  # alle gescheitert: Problem betrifft alles (z.B. Datenabo)
                skipped.extend(failed)
                df = pd.concat(df_parts)
            if not df.empty:
                frames.append(df)
        if skipped:
            log.warning("Keine Kurse für %d Symbole: %s", len(skipped), ", ".join(skipped[:20]))
        if not frames:
            raise RuntimeError("Alpaca hat keine Kursdaten geliefert.")
        return pd.concat(frames)

    try:
        bars = fetch(SETTINGS.data_feed)
    except APIError as exc:
        if SETTINGS.data_feed == "iex":
            raise
        # Je nach Alpaca Abo ist der "sip" Datenstrom nicht erlaubt -> auf "iex" ausweichen.
        log.warning("Datenstrom '%s' nicht verfügbar (%s), nutze 'iex'.", SETTINGS.data_feed, exc)
        bars = fetch("iex")

    bars = bars.reset_index()
    bars["date"] = pd.to_datetime(bars["timestamp"], utc=True).dt.tz_convert(NY).dt.normalize().dt.tz_localize(None)
    close = bars.pivot_table(index="date", columns="symbol", values="close").sort_index()
    volume = bars.pivot_table(index="date", columns="symbol", values="volume").sort_index()
    return PriceData(close, volume.reindex_like(close))


def _load_yfinance(symbols: list[str], start: datetime, end: datetime) -> PriceData:
    import yfinance as yf

    # Yahoo schreibt "BRK-B" statt "BRK.B"
    yahoo = {s: s.replace(".", "-") for s in symbols}
    raw = yf.download(
        list(yahoo.values()),
        start=pd.Timestamp(start).tz_localize(None),
        end=pd.Timestamp(end).tz_localize(None),
        auto_adjust=True,
        progress=False,
        threads=True,
    )
    back = {v: k for k, v in yahoo.items()}
    close = raw["Close"].rename(columns=back).sort_index()
    volume = raw["Volume"].rename(columns=back).reindex_like(close)
    close.index = pd.to_datetime(close.index).tz_localize(None)
    volume.index = close.index
    return PriceData(close, volume)


def load_prices(
    symbols: list[str],
    start: datetime | pd.Timestamp,
    end: datetime | pd.Timestamp | None = None,
    provider: str = "alpaca",
    adjustment: str = "all",
) -> PriceData:
    """
    Lädt Tageskurse von `start` bis (ausschließlich) `end`.

    Standardmäßig endet der Zeitraum mit dem gestrigen Handelstag. Der heutige
    Tag ist noch nicht abgeschlossen und hätte nur einen unfertigen Kurs.
    """
    start = pd.Timestamp(start)
    if start.tzinfo is None:
        start = start.tz_localize(NY)
    end = pd.Timestamp(end) if end is not None else today_ny()
    if end.tzinfo is None:
        end = end.tz_localize(NY)

    symbols = sorted(set(symbols))
    log.info("Lade Kurse für %d Symbole von %s bis %s (%s)", len(symbols), start.date(), end.date(), provider)

    if provider == "alpaca":
        data = _load_alpaca(symbols, start.to_pydatetime(), end.to_pydatetime(), adjustment)
    elif provider == "yfinance":
        data = _load_yfinance(symbols, start.to_pydatetime(), end.to_pydatetime())
    else:
        raise ValueError(f"Unbekannte Datenquelle: {provider}")

    # Tage ohne einen einzigen Kurs entfernen, Ergebnis nach Datum sortieren
    data.close = data.close.dropna(how="all")
    data.volume = data.volume.reindex(data.close.index)
    data.close = data.close[data.close.index < end.tz_localize(None)]
    data.volume = data.volume.loc[data.close.index]
    log.info("Geladen: %d Handelstage, %d Symbole", *data.close.shape)
    return data
