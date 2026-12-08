"""
Fundamentaldaten aus den Pflichtveröffentlichungen bei der US Börsenaufsicht SEC.

Jede börsennotierte US Firma meldet ihre Zahlen (Gewinn, Umsatz, Bilanz) im
maschinenlesbaren Format XBRL an die SEC. Die SEC stellt sie kostenlos bereit:

    https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json

Wichtig für einen ehrlichen Backtest: Zu jedem Wert steht dabei, an welchem Tag
er veröffentlicht wurde ("filed"). Wir nutzen einen Wert erst ab dem Handelstag
NACH der Veröffentlichung. So weiß das Modell an jedem Tag nur, was damals
wirklich bekannt war ("point in time").

Die SEC verlangt eine Kennung mit Kontaktadresse (User Agent). Sie kommt aus der
Umgebungsvariable SEC_USER_AGENT (GitHub Secret), steht also nicht im Code.
Erlaubt sind höchstens 10 Abfragen pro Sekunde, wir bleiben darunter.

Merkmale (je Tag als Rang zwischen allen Aktien, wie die Kursmerkmale):
    fund_earnings_yield   Gewinn der letzten 12 Monate / Börsenwert (hoch = günstig)
    fund_book_to_market   Eigenkapital / Börsenwert (hoch = günstig)
    fund_roe              Gewinn / Eigenkapital (Rentabilität)
    fund_gross_margin     Bruttogewinn / Umsatz (Preissetzungsmacht)
    fund_asset_growth     Wachstum der Bilanzsumme in einem Jahr
    fund_leverage         Schulden / Bilanzsumme

Einschränkung: Die SEC ordnet Tickersymbole nur für heute existierende Firmen
einer Firmennummer (CIK) zu. Für Firmen, die es nicht mehr gibt, fehlen die
Daten meist. Siehe backtest.py: Der Vergleich mit und ohne Fundamentaldaten
läuft deshalb auf denselben Aktien (nur solche mit Fundamentaldaten).
"""

from __future__ import annotations

import gzip
import io
import logging
import os
import time

import numpy as np
import pandas as pd
import requests

from . import cache, config

log = logging.getLogger(__name__)

TICKER_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
MAX_CACHE_AGE_DAYS = 7
REQUEST_PAUSE = 0.15          # Sekunden zwischen zwei Abfragen (unter 10 pro Sekunde)
STALE_AFTER_DAYS = 500        # ältere Zahlen gelten als veraltet (Firma meldet nicht mehr)

# Kennzahl -> mögliche XBRL Namen (in dieser Reihenfolge bevorzugt)
FLOW_TAGS = {
    "net_income": ["NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic", "ProfitLoss"],
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                "RevenueFromContractWithCustomerIncludingAssessedTax"],
    "gross_profit": ["GrossProfit"],
}
INSTANT_TAGS = {
    "assets": ["Assets"],
    "liabilities": ["Liabilities"],
    "equity": ["StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"],
    # Aktienanzahl: Deckblatt, Bilanz, und als Ersatz die durchschnittliche (verwässerte) Anzahl
    # aus der Gewinn je Aktie Rechnung. Die letzte melden auch Firmen mit mehreren Aktiengattungen
    # (z.B. META, V, BRK.B), deren Deckblattangabe je Gattung in den Daten der SEC fehlt.
    "shares": ["dei:EntityCommonStockSharesOutstanding", "CommonStockSharesOutstanding",
               "WeightedAverageNumberOfDilutedSharesOutstanding"],
}

from .features import FUNDAMENTAL_FEATURE_COLUMNS  # noqa: E402,F401  (eine gemeinsame Liste)


def _cache_file():
    return config.DATA_DIR / "fundamentals.csv.gz"


def _user_agent() -> str:
    agent = os.getenv("SEC_USER_AGENT", "").strip()
    if "@" not in agent:
        raise RuntimeError(
            "SEC_USER_AGENT fehlt. Lege in GitHub ein Secret SEC_USER_AGENT an, "
            "z.B. 'ML Invest Lernprojekt deine@adresse.de'."
        )
    return agent


def _sec_symbol(symbol: str) -> str:
    """Wir schreiben "BRK.B", die SEC "BRK-B"."""
    return symbol.upper().replace(".", "-")


def parse_ticker_map(raw: dict) -> dict[str, int]:
    """company_tickers.json -> {"AAPL": 320193, ...}"""
    out = {}
    for entry in raw.values():
        out.setdefault(str(entry["ticker"]).upper(), int(entry["cik_str"]))
    return out


def extract_facts(facts: dict) -> pd.DataFrame:
    """
    Aus der companyfacts Antwort einer Firma die benötigten Werte ziehen.

    Rückgabe: metric, end, filed, val (je Berichtszeitraum der zuerst veröffentlichte Wert).
    Für Gewinn und Umsatz werden nur Jahreswerte genutzt (Zeitraum ca. 12 Monate).
    """
    rows = []
    groups = facts.get("facts", {})

    def entries(tag: str) -> list[dict]:
        ns, name = tag.split(":") if ":" in tag else ("us-gaap", tag)
        units = groups.get(ns, {}).get(name, {}).get("units", {})
        return units.get("USD") or units.get("shares") or []

    for metric, tags in {**FLOW_TAGS, **INSTANT_TAGS}.items():
        flow = metric in FLOW_TAGS
        for priority, tag in enumerate(tags):
            for e in entries(tag):
                if "end" not in e or "filed" not in e or e.get("val") is None:
                    continue
                if flow:
                    if "start" not in e:
                        continue
                    days = (pd.Timestamp(e["end"]) - pd.Timestamp(e["start"])).days
                    if not 330 <= days <= 400:
                        continue
                rows.append((metric, priority, e["end"], e["filed"], float(e["val"])))
    if not rows:
        return pd.DataFrame(columns=["metric", "end", "filed", "val"])
    df = pd.DataFrame(rows, columns=["metric", "priority", "end", "filed", "val"])
    df["end"] = pd.to_datetime(df["end"])
    df["filed"] = pd.to_datetime(df["filed"])
    # je Kennzahl und Zeitraum: bevorzugter Name, davon die erste Veröffentlichung
    df = df.sort_values(["metric", "end", "priority", "filed"]).drop_duplicates(["metric", "end"], keep="first")
    return df[["metric", "end", "filed", "val"]].reset_index(drop=True)


def download_fundamentals(symbols: list[str]) -> pd.DataFrame:
    """Lädt die Werte aller Symbole, die die SEC kennt. Rückgabe mit Spalte symbol."""
    session = requests.Session()
    session.headers.update({"User-Agent": _user_agent(), "Accept-Encoding": "gzip, deflate"})
    response = session.get(TICKER_URL, timeout=30)
    response.raise_for_status()
    ciks = parse_ticker_map(response.json())

    frames, unknown, failed = [], [], []
    for n, symbol in enumerate(symbols, start=1):
        cik = ciks.get(_sec_symbol(symbol))
        if cik is None:
            unknown.append(symbol)
            continue
        time.sleep(REQUEST_PAUSE)
        try:
            r = session.get(FACTS_URL.format(cik=cik), timeout=60)
            if r.status_code == 404:
                failed.append(symbol)
                continue
            r.raise_for_status()
            df = extract_facts(r.json())
        except (requests.RequestException, ValueError) as exc:
            log.warning("Fundamentaldaten für %s nicht ladbar: %s", symbol, exc)
            failed.append(symbol)
            continue
        if len(df):
            df.insert(0, "symbol", symbol)
            frames.append(df)
        if n % 100 == 0:
            log.info("Fundamentaldaten: %d von %d Symbolen", n, len(symbols))
    log.info("Fundamentaldaten: %d Firmen geladen, %d der SEC unbekannt, %d fehlgeschlagen",
             len(frames), len(unknown), len(failed))
    if not frames:
        raise RuntimeError("Keine Fundamentaldaten geladen.")
    return pd.concat(frames, ignore_index=True)


def load_fundamentals(symbols: list[str], refresh: bool = False) -> pd.DataFrame:
    """Aus dem Zwischenspeicher (data/fundamentals.csv.gz, höchstens 7 Tage alt) oder frisch von der SEC."""
    f = _cache_file()
    asked = config.DATA_DIR / "fundamentals_symbols.txt"   # welche Symbole beim letzten Laden angefragt wurden
    fresh = cache.age_days(f) < MAX_CACHE_AGE_DAYS
    if fresh and not refresh and asked.exists() and set(symbols) <= set(asked.read_text().split()):
        return pd.read_csv(f, parse_dates=["end", "filed"])
    try:
        data = download_fundamentals(symbols)
    except Exception as exc:  # noqa: BLE001
        if f.exists():
            log.warning("Fundamentaldaten nicht aktualisierbar (%s), nutze Zwischenspeicher.", exc)
            return pd.read_csv(f, parse_dates=["end", "filed"])
        raise
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as gz:
        gz.write(data.to_csv(index=False, float_format="%.6g").encode())
    f.write_bytes(buf.getvalue())
    asked.write_text("\n".join(sorted(set(symbols))))
    cache.mark_fresh(f)
    return data


# Point in time: was war an welchem Tag bekannt?

def _available_from(filed: pd.Series) -> pd.Series:
    """Ein am Tag d veröffentlichter Wert gilt ab dem nächsten Werktag."""
    return filed + pd.offsets.BDay(1)


def _latest_known(rows: pd.DataFrame) -> pd.DataFrame:
    """
    rows: end, filed, val einer Kennzahl einer Firma.
    Rückgabe: je Verfügbarkeitstag der Wert des jüngsten bis dahin bekannten Zeitraums
    (Spalten value, end), indexiert mit dem Tag, ab dem er gilt.
    """
    rows = rows.assign(avail=_available_from(rows["filed"])).sort_values(["avail", "end"])
    out, best_end = {}, None
    for avail, grp in rows.groupby("avail", sort=True):
        top = grp.loc[grp["end"].idxmax()]
        if best_end is None or top["end"] >= best_end:
            best_end = top["end"]
            out[avail] = (top["val"], top["end"])
    return pd.DataFrame.from_dict(out, orient="index", columns=["value", "end"])


def _growth_known(rows: pd.DataFrame) -> pd.Series:
    """Wachstum gegenüber dem Wert ca. 1 Jahr vorher, so wie es am jeweiligen Tag bekannt war."""
    rows = rows.assign(avail=_available_from(rows["filed"])).sort_values("avail")
    out, best_end = {}, None
    for avail, grp in rows.groupby("avail", sort=True):
        top = grp.loc[grp["end"].idxmax()]
        if best_end is not None and top["end"] < best_end:
            continue
        best_end = top["end"]
        known = rows[(rows["avail"] <= avail)]
        prev = known[(known["end"] >= top["end"] - pd.Timedelta(days=400)) &
                     (known["end"] <= top["end"] - pd.Timedelta(days=330))]
        if len(prev) and prev["val"].iloc[-1] > 0:
            out[avail] = top["val"] / prev["val"].iloc[-1] - 1
    return pd.Series(out, dtype=float)


def point_in_time(fund: pd.DataFrame, dates: pd.DatetimeIndex, symbols: list[str]) -> dict[str, pd.DataFrame]:
    """
    Tabellen (Tage x Aktien) je Kennzahl mit dem an diesem Tag bekannten Wert.
    Werte, deren Berichtszeitraum länger als STALE_AFTER_DAYS zurückliegt, gelten als fehlend.
    Zusätzlich "asset_growth".
    """
    metrics = list(FLOW_TAGS) + list(INSTANT_TAGS) + ["asset_growth"]
    tables = {m: pd.DataFrame(np.nan, index=dates, columns=symbols) for m in metrics}
    for (symbol, metric), rows in fund[fund["symbol"].isin(symbols)].groupby(["symbol", "metric"]):
        known = _latest_known(rows)
        if known.empty:
            continue
        on_days = known.reindex(known.index.union(dates)).ffill().reindex(dates)
        age = (dates.to_series() - pd.to_datetime(on_days["end"])).dt.days
        tables[metric][symbol] = on_days["value"].where(age <= STALE_AFTER_DAYS).astype(float)
        if metric == "assets":
            growth = _growth_known(rows)
            if len(growth):
                g = growth.reindex(growth.index.union(dates)).ffill().reindex(dates)
                tables["asset_growth"][symbol] = g.where(age <= STALE_AFTER_DAYS)
    return tables


def fundamental_features(fund: pd.DataFrame, close_raw: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """
    Rohe (noch nicht gerankte) Fundamentalmerkmale, Tabellen Tage x Aktien.

    close_raw: NICHT um Splits bereinigte Schlusskurse. Der Börsenwert ist Kurs mal
    Aktienanzahl, und die Aktienanzahl in den Meldungen ist ebenfalls unbereinigt.
    """
    t = point_in_time(fund, close_raw.index, list(close_raw.columns))
    market_cap = close_raw * t["shares"]
    market_cap = market_cap.where(market_cap > 0)
    liabilities = t["liabilities"].fillna(t["assets"] - t["equity"])
    equity_pos = t["equity"].where(t["equity"] > 0)
    revenue_pos = t["revenue"].where(t["revenue"] > 0)
    assets_pos = t["assets"].where(t["assets"] > 0)
    return {
        "fund_earnings_yield": t["net_income"] / market_cap,
        "fund_book_to_market": t["equity"] / market_cap,
        "fund_roe": t["net_income"] / equity_pos,
        "fund_gross_margin": t["gross_profit"] / revenue_pos,
        "fund_asset_growth": t["asset_growth"],
        "fund_leverage": liabilities / assets_pos,
    }


def coverage_mask(features: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """True, wo die wichtigsten Fundamentaldaten vorhanden sind (Bewertung und Eigenkapital)."""
    ey, bm = features["fund_earnings_yield"], features["fund_book_to_market"]
    return ey.notna() & bm.notna()
