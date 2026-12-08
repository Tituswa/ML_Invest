"""
Welche Aktien kommen überhaupt in Frage? -> Das "Universum".

Wir nehmen die aktuellen Mitglieder des S&P 500. Die Liste wird von Wikipedia
geladen und in data/sp500_tickers.csv zwischengespeichert, damit wir sie
nicht bei jedem Lauf neu holen müssen. Zu jeder Aktie speichern wir auch die
Branche (GICS Sektor), damit das Depot nicht zu einseitig wird.

Für den Backtest gibt es zusätzlich die HISTORISCHE Zusammensetzung (unten).
Würden wir nur die heutigen Mitglieder auch für die Vergangenheit nutzen,
fehlten alle Firmen, die rausgeflogen oder pleite gegangen sind. Das nennt
man "Survivorship Bias", und es lässt Backtests zu gut aussehen.
"""

from __future__ import annotations

import io
import logging

import pandas as pd
import requests

from . import cache, config

log = logging.getLogger(__name__)

WIKI_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
MAX_CACHE_AGE_DAYS = 30
UNKNOWN_SECTOR = "Unbekannt"


def _cache_file():
    return config.DATA_DIR / "sp500_tickers.csv"


def _cache_age_days() -> float:
    return cache.age_days(_cache_file())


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
        cache.mark_fresh(_cache_file())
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


# Historische Zusammensetzung (gegen Survivorship Bias im Backtest)
#
# Quelle: öffentliches Datenset https://github.com/fja05680/sp500
# Die Datei enthält für jeden Tag, an dem sich der Index geändert hat, die
# komplette Liste der Mitglieder (ab 1996). Sie wird von Hand gepflegt und
# kann Lücken haben, ist für einen Lern Backtest aber gut genug.

HISTORY_URL = ("https://raw.githubusercontent.com/fja05680/sp500/master/"
               "S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv")


def _history_file():
    return config.DATA_DIR / "sp500_history.csv"


def parse_history(raw: pd.DataFrame) -> pd.DataFrame:
    """Spalten date, tickers ("AAPL,MSFT,...") -> date, symbols (Liste)."""
    out = pd.DataFrame({
        "date": pd.to_datetime(raw["date"]),
        "symbols": raw["tickers"].astype(str).map(
            lambda t: sorted({x.strip().upper() for x in t.split(",") if x.strip()})),
    })
    return out.sort_values("date").reset_index(drop=True)


def load_sp500_history(refresh: bool = False) -> pd.DataFrame:
    """Zusammensetzung des Index je Änderungstag (Zwischenspeicher oder frisch geladen)."""
    f = _history_file()
    if not refresh and cache.age_days(f) < MAX_CACHE_AGE_DAYS:
        return parse_history(pd.read_csv(f))
    try:
        response = requests.get(HISTORY_URL, timeout=60)
        response.raise_for_status()
        raw = pd.read_csv(io.StringIO(response.text))
        history = parse_history(raw)
        if len(history) < 100 or history["symbols"].map(len).median() < 450:
            raise ValueError("Datei mit der Indexhistorie sieht unvollständig aus.")
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        raw.to_csv(f, index=False)
        cache.mark_fresh(f)
        log.info("Indexhistorie geladen: %d Stände von %s bis %s", len(history),
                 history["date"].min().date(), history["date"].max().date())
        return history
    except Exception as exc:  # noqa: BLE001
        if f.exists():
            log.warning("Indexhistorie nicht aktualisierbar (%s), nutze Zwischenspeicher.", exc)
            return parse_history(pd.read_csv(f))
        raise


def historical_symbols(history: pd.DataFrame, since: pd.Timestamp) -> list[str]:
    """Alle Aktien, die seit `since` irgendwann im Index waren."""
    since = pd.Timestamp(since)
    if since.tzinfo is not None:
        since = since.tz_localize(None)
    relevant = history[history["date"] >= since]
    before = history[history["date"] < since].tail(1)  # Stand zu Beginn des Zeitraums
    return sorted(set().union(*pd.concat([before, relevant])["symbols"]))


def membership_mask(dates: pd.DatetimeIndex, history: pd.DataFrame) -> pd.DataFrame:
    """
    Tabelle (Tage x Aktien) mit True, wenn die Aktie an diesem Tag im S&P 500 war.
    An jedem Tag gilt der letzte bekannte Stand an oder vor diesem Tag.
    """
    symbols = sorted(set().union(*history["symbols"]))
    snap = pd.DataFrame(False, index=pd.DatetimeIndex(history["date"]), columns=symbols)
    for day, members in zip(history["date"], history["symbols"]):
        snap.loc[day, members] = True
    snap = snap[~snap.index.duplicated(keep="last")]
    return snap.reindex(dates, method="ffill").fillna(False).astype(bool)
