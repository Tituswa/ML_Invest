"""
Welche Aktien kommen überhaupt in Frage? -> Das "Universum".

Wir nehmen die aktuellen Mitglieder des S&P 500. Die Liste wird von Wikipedia
geladen und in data/sp500_tickers.csv zwischengespeichert, damit wir sie
nicht bei jedem Lauf neu holen müssen. Zu jeder Aktie speichern wir auch die
Branche (GICS Sektor), damit das Depot nicht zu einseitig wird.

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
UNKNOWN_SECTOR = "Unbekannt"


def _cache_file():
    return config.DATA_DIR / "sp500_tickers.csv"


def _cache_age_days() -> float:
    return (time.time() - _cache_file().stat().st_mtime) / 86400


def _read_cache() -> pd.DataFrame | None:
    """Zwischenspeicher lesen. Alten Dateien ohne Branchenspalte wird "Unbekannt" ergänzt."""
    if not _cache_file().exists():
        return None
    table = pd.read_csv(_cache_file())
    if "sector" not in table.columns:
        table["sector"] = UNKNOWN_SECTOR
    return table


def fetch_sp500_from_wikipedia() -> pd.DataFrame:
    """Lädt die Tabelle von Wikipedia: Tickersymbol und Branche (GICS Sektor)."""
    response = requests.get(
        WIKI_URL,
        headers={"User-Agent": "Mozilla/5.0 (educational trading bot)"},
        timeout=30,
    )
    response.raise_for_status()
    raw = pd.read_html(io.StringIO(response.text))[0]
    table = pd.DataFrame({
        # Wikipedia schreibt z.B. "BRK.B", genau so erwartet es auch Alpaca.
        "symbol": raw["Symbol"].astype(str).str.strip().str.upper(),
        "sector": raw["GICS Sector"].astype(str).str.strip() if "GICS Sector" in raw else UNKNOWN_SECTOR,
    })
    if "GICS Sector" not in raw:
        log.warning("Wikipedia Tabelle ohne Spalte 'GICS Sector': Branchengrenze ist wirkungslos.")
    return table.drop_duplicates("symbol").sort_values("symbol").reset_index(drop=True)


def load_sp500_table(refresh: bool = False) -> pd.DataFrame:
    """Tabelle mit den Spalten symbol und sector (aus dem Zwischenspeicher oder frisch)."""
    cached = _read_cache()
    cache_ok = (cached is not None and not refresh and _cache_age_days() < MAX_CACHE_AGE_DAYS
                and (cached["sector"] != UNKNOWN_SECTOR).any())
    if cache_ok:
        return cached

    try:
        table = fetch_sp500_from_wikipedia()
        if len(table) < 400:  # Plausibilitätsprüfung
            raise ValueError(f"Nur {len(table)} Ticker gefunden, das ist verdächtig wenig.")
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        table.to_csv(_cache_file(), index=False)
        log.info("S&P 500 Liste aktualisiert: %d Ticker in %d Branchen", len(table), table["sector"].nunique())
        return table
    except Exception as exc:  # noqa: BLE001
        if cached is not None:
            log.warning("Konnte Liste nicht aktualisieren (%s), nutze Zwischenspeicher.", exc)
            return cached
        raise RuntimeError(f"S&P 500 Liste nicht verfügbar: {exc}") from exc


def load_sp500_tickers(refresh: bool = False) -> list[str]:
    """Liste der S&P 500 Tickersymbole."""
    return load_sp500_table(refresh)["symbol"].tolist()


def load_sp500_sectors(refresh: bool = False) -> dict[str, str]:
    """Zuordnung Tickersymbol -> Branche, z.B. {"AAPL": "Information Technology", ...}"""
    table = load_sp500_table(refresh)
    return dict(zip(table["symbol"], table["sector"]))
