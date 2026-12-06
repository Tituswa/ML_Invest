"""
Welche Aktien kommen überhaupt in Frage? -> Das "Universum".

Wir nehmen die aktuellen Mitglieder des S&P 500. Die Liste wird von Wikipedia
geladen und in data/sp500_tickers.csv zwischengespeichert, damit wir sie
nicht bei jedem Lauf neu holen müssen.

Hinweis für den Backtest: Wir nutzen die HEUTIGEN Mitglieder auch für die
Vergangenheit. Firmen, die früher im Index waren und dann rausgeflogen oder
pleite gegangen sind, fehlen dadurch. Das nennt man "Survivorship Bias"
und es lässt Backtests etwas zu gut aussehen.
"""

from __future__ import annotations

import io
import logging
import time

import pandas as pd
import requests

from . import config

log = logging.getLogger(__name__)

WIKI_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
MAX_CACHE_AGE_DAYS = 30


def _cache_file():
    return config.DATA_DIR / "sp500_tickers.csv"


def _cache_age_days() -> float:
    return (time.time() - _cache_file().stat().st_mtime) / 86400


def _read_cache() -> list[str]:
    return pd.read_csv(_cache_file())["symbol"].astype(str).tolist()


def fetch_sp500_from_wikipedia() -> list[str]:
    """Lädt die Tabelle von Wikipedia und gibt die Tickersymbole zurück."""
    response = requests.get(
        WIKI_URL,
        headers={"User-Agent": "Mozilla/5.0 (educational trading bot)"},
        timeout=30,
    )
    response.raise_for_status()
    table = pd.read_html(io.StringIO(response.text))[0]
    symbols = table["Symbol"].astype(str).str.strip().str.upper()
    # Wikipedia schreibt z.B. "BRK.B", genau so erwartet es auch Alpaca.
    return sorted(set(symbols))


def load_sp500_tickers(refresh: bool = False) -> list[str]:
    """Gibt die Liste der S&P 500 Ticker zurück (aus dem Zwischenspeicher oder frisch)."""
    if _cache_file().exists() and not refresh and _cache_age_days() < MAX_CACHE_AGE_DAYS:
        return _read_cache()

    try:
        symbols = fetch_sp500_from_wikipedia()
        if len(symbols) < 400:  # Plausibilitätsprüfung
            raise ValueError(f"Nur {len(symbols)} Ticker gefunden, das ist verdächtig wenig.")
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"symbol": symbols}).to_csv(_cache_file(), index=False)
        log.info("S&P 500 Liste aktualisiert: %d Ticker", len(symbols))
        return symbols
    except Exception as exc:  # noqa: BLE001
        if _cache_file().exists():
            log.warning("Konnte Liste nicht aktualisieren (%s), nutze Zwischenspeicher.", exc)
            return _read_cache()
        raise RuntimeError(f"S&P 500 Liste nicht verfügbar: {exc}") from exc
