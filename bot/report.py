"""
Berichte schreiben, damit du auf GitHub sehen kannst, was der Bot tut.

reports/README.md      aktueller Stand: Depotwert, Positionen, letzte Orders
reports/equity_log.csv Depotwert und SPY Kurs je Handelstag
reports/trade_log.csv  alle Orders
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import pandas as pd

from . import config
from .state import BotState


def markdown_table(df: pd.DataFrame, index: bool = True) -> str:
    """Wandelt eine Tabelle in Markdown um (ohne Zusatzpakete)."""
    frame = df.reset_index() if index else df
    header = "| " + " | ".join(str(c) for c in frame.columns) + " |"
    sep = "|" + "|".join(" --- " for _ in frame.columns) + "|"
    rows = ["| " + " | ".join(str(v) for v in row) + " |" for row in frame.itertuples(index=False)]
    return "\n".join([header, sep, *rows])


def update_equity_log(day: str, equity: float, benchmark_price: float | None) -> pd.DataFrame:
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    if config.EQUITY_LOG_FILE.exists():
        log = pd.read_csv(config.EQUITY_LOG_FILE, dtype={"date": str})
    else:
        log = pd.DataFrame(columns=["date", "equity", "benchmark"])
    log = log[log["date"] != day]  # gleicher Tag -> überschreiben
    new_row = pd.DataFrame([{"date": day, "equity": round(equity, 2), "benchmark": benchmark_price}])
    log = pd.concat([log, new_row], ignore_index=True) if len(log) else new_row
    log = log.sort_values("date")
    log.to_csv(config.EQUITY_LOG_FILE, index=False)
    return log


def refresh_benchmark(bench: pd.Series) -> pd.DataFrame | None:
    """
    Schreibt die SPY Kurse im Protokoll neu, mit den aktuell angepassten Kursen.
    Nach einer Dividende werden alle älteren SPY Kurse rückwirkend angepasst. Damit der
    Vergleich fair bleibt (dein Depot bekommt die Dividenden ja auch), müssen alle Tage
    im Protokoll dieselbe Anpassung haben.
    """
    if not config.EQUITY_LOG_FILE.exists():
        return None
    log = pd.read_csv(config.EQUITY_LOG_FILE, dtype={"date": str})
    by_day = {ts.date().isoformat(): round(float(v), 4) for ts, v in bench.dropna().items()}
    log["benchmark"] = [by_day.get(d, b) for d, b in zip(log["date"], log["benchmark"])]
    log.to_csv(config.EQUITY_LOG_FILE, index=False)
    return log


def append_trades(day: str, results: list[dict]) -> None:
    if not results:
        return
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(results)
    df.insert(0, "date", day)
    df.to_csv(config.TRADE_LOG_FILE, mode="a", header=not config.TRADE_LOG_FILE.exists(), index=False)


def write_status_report(
    state: BotState,
    equity: float,
    cash: float,
    positions: dict[str, float],
    benchmark_price: float | None,
    orders: list[dict],
    notes: list[str],
    top_scores: pd.Series | None = None,
    sectors: dict[str, str] | None = None,
) -> None:
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    perf = ""
    if state.start_equity:
        bot_ret = equity / state.start_equity - 1
        perf = f"* Rendite seit Start ({state.start_date}): **{bot_ret:+.2%}**\n"
        if benchmark_price and state.start_benchmark:
            spy_ret = benchmark_price / state.start_benchmark - 1
            perf += f"* SPY im gleichen Zeitraum: **{spy_ret:+.2%}**\n"

    chart = ""
    if (config.REPORT_DIR / "performance.svg").exists():
        chart = "\n![Depotwert gegen SPY, beide starten bei 100](performance.svg)\n"

    if positions:
        pos = pd.DataFrame({"Wert ($)": pd.Series(positions)})
        pos["Anteil"] = (pos["Wert ($)"] / equity).map(lambda v: f"{v:.1%}")
        if sectors:
            pos["Branche"] = [sectors.get(s, "Unbekannt") for s in pos.index]
        pos = pos.sort_values("Wert ($)", ascending=False)
        pos["Wert ($)"] = pos["Wert ($)"].map(lambda v: f"{v:,.2f}")
        pos.index.name = "Aktie"
        pos_text = markdown_table(pos)
    else:
        pos_text = "_Keine Positionen._"

    if orders:
        od = pd.DataFrame(orders)[["symbol", "side", "notional", "close_all", "status"]].copy()
        od["side"] = od["side"].map({"buy": "Kauf", "sell": "Verkauf"})
        od["close_all"] = od["close_all"].map({True: "ja", False: ""})
        od["notional"] = od["notional"].map(lambda v: f"{v:,.2f}")
        od.columns = ["Aktie", "Richtung", "Betrag ($)", "Komplett", "Status"]
        orders_text = markdown_table(od, index=False)
    else:
        orders_text = "_Heute keine Orders._"

    model_text = "_Noch kein Modell trainiert._"
    if config.MODEL_INFO_FILE.exists():
        info = json.loads(config.MODEL_INFO_FILE.read_text())
        imp = pd.Series(info.get("feature_importance", {})).head(5)
        imp_text = ", ".join(f"{k} ({v:.0%})" for k, v in imp.items())
        model_text = (f"* Trainiert am: {info.get('trained_at')}\n"
                      f"* Lernziel: {info.get('target', 'return')}\n"
                      f"* Trainingszeilen: {info.get('rows', 'k.A.'):,}\n"
                      f"* Wichtigste Merkmale: {imp_text}")

    scores_text = ""
    if top_scores is not None and len(top_scores):
        sc = top_scores.head(10).round(4).to_frame("Punktzahl")
        sc.index.name = "Aktie"
        scores_text = "## Top 10 laut Modell (letzte Umschichtung)\n\n" + markdown_table(sc) + "\n"

    notes_text = "\n".join(f"* {n}" for n in notes) if notes else "* Keine Besonderheiten."

    text = f"""# Status des ML Trading Bots

_Letzter Lauf: {now}_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **{equity:,.2f} $**
* Davon Bargeld: {cash:,.2f} $
{perf}{chart}
## Hinweise zu diesem Lauf

{notes_text}

## Aktuelle Positionen

{pos_text}

## Orders dieses Laufs

{orders_text}

{scores_text}
## Modell

{model_text}

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
"""
    config.REPORT_FILE.write_text(text, encoding="utf-8")
