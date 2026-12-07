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


def _fetch_wiki_tables() -> list[pd.DataFrame]:
    response = requests.get(
        WIKI_URL,
        headers={"User-Agent": "Mozilla/5.0 (educational trading bot)"},
        timeout=30,
    )
    response.raise_for_status()
    return pd.read_html(io.StringIO(response.text))


def fetch_sp500_from_wikipedia() -> pd.DataFrame:
    """Lädt die Tabelle von Wikipedia: Tickersymbol und Branche (GICS Sektor)."""
    raw = _fetch_wiki_tables()[0]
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


# Historische Zusammensetzung (gegen Survivorship Bias im Backtest)

def _changes_file():
    return config.DATA_DIR / "sp500_changes.csv"


def _clean_ticker(value) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip().upper()
    return text if text and text != "NAN" else None


def parse_changes_table(raw: pd.DataFrame) -> pd.DataFrame:
    """
    Wandelt die Wikipedia Tabelle "Selected changes to the list of S&P 500 components"
    in eine einfache Tabelle um: date, added, removed (je Zeile eine Änderung).
    """
    cols = [" ".join(str(x) for x in (c if isinstance(c, tuple) else (c,))) for c in raw.columns]
    flat = raw.copy()
    flat.columns = cols

    def find(*options):
        for words in options:
            for c in cols:
                if all(w in c.lower() for w in words):
                    return c
        raise KeyError(f"Spalte mit {options} nicht gefunden: {cols}")

    date_col = find(("date",))
    added_col = find(("added", "ticker"), ("added", "symbol"), ("addition", "ticker"), ("addition", "symbol"))
    removed_col = find(("removed", "ticker"), ("removed", "symbol"), ("deletion", "ticker"), ("deletion", "symbol"))
    out = pd.DataFrame({
        "date": pd.to_datetime(flat[date_col], errors="coerce", format="mixed"),
        "added": flat[added_col].map(_clean_ticker),
        "removed": flat[removed_col].map(_clean_ticker),
    })
    return out.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)


def find_changes_table(tables: list[pd.DataFrame]) -> pd.DataFrame:
    """Sucht unter allen Tabellen der Seite die mit den Indexänderungen (an den Spalten erkannt)."""
    best = None
    for raw in tables:
        try:
            parsed = parse_changes_table(raw)
        except KeyError:
            continue
        if best is None or len(parsed) > len(best):
            best = parsed
    if best is None:
        found = "; ".join(f"Tabelle {i}: {[str(c) for c in t.columns][:8]}" for i, t in enumerate(tables))
        raise ValueError(f"Keine Tabelle mit Indexänderungen auf der Wikipedia Seite gefunden. {found}")
    return best


def load_sp500_changes(refresh: bool = False) -> pd.DataFrame:
    """Alle Indexänderungen (aus dem Zwischenspeicher oder frisch von Wikipedia)."""
    f = _changes_file()
    if f.exists() and not refresh and (time.time() - f.stat().st_mtime) / 86400 < MAX_CACHE_AGE_DAYS:
        return pd.read_csv(f, parse_dates=["date"])
    try:
        changes = find_changes_table(_fetch_wiki_tables())
        if len(changes) < 100:
            raise ValueError(f"Nur {len(changes)} Indexänderungen gefunden.")
        config.DATA_DIR.mkdir(parents=True, exist_ok=True)
        changes.to_csv(f, index=False)
        log.info("Indexänderungen geladen: %d (ab %s)", len(changes), changes["date"].min().date())
        return changes
    except Exception as exc:  # noqa: BLE001
        if f.exists():
            log.warning("Indexänderungen nicht aktualisierbar (%s), nutze Zwischenspeicher.", exc)
            return pd.read_csv(f, parse_dates=["date"])
        raise


def historical_symbols(current: list[str], changes: pd.DataFrame, since: pd.Timestamp) -> list[str]:
    """Alle Aktien, die seit `since` irgendwann im Index waren."""
    recent = changes[changes["date"] >= since]
    return sorted(set(current) | set(recent["added"].dropna()) | set(recent["removed"].dropna()))


def membership_mask(dates: pd.DatetimeIndex, current: list[str], changes: pd.DataFrame) -> pd.DataFrame:
    """
    Tabelle (Tage x Aktien) mit True, wenn die Aktie an diesem Tag im S&P 500 war.

    Vorgehen: Wir starten bei der heutigen Zusammensetzung und spulen die
    Änderungen rückwärts zurück. Eine Aufnahme am Tag d gilt ab Tag d.
    """
    symbols = sorted(set(current) | set(changes["added"].dropna()) | set(changes["removed"].dropna()))
    mask = pd.DataFrame(False, index=dates, columns=symbols)
    members = set(current)
    upper = dates.max() + pd.Timedelta(days=1)
    for day, group in changes.sort_values("date", ascending=False).groupby("date", sort=False):
        segment = (dates >= day) & (dates < upper)
        mask.loc[segment, sorted(members)] = True
        members -= set(group["added"].dropna())
        members |= set(group["removed"].dropna())
        upper = day
    mask.loc[dates < upper, sorted(members)] = True
    return mask
