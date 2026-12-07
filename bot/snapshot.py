"""
Depot abfragen: Momentaufnahme von Konto, Positionen und letzten Orders.

Dieses Skript LIEST nur. Es kauft und verkauft nichts.

Ergebnis:
  reports/depot.md    übersichtliche Tabellen zum Lesen auf GitHub
  reports/depot.json  dieselben Daten maschinenlesbar (z.B. für eigene Auswertungen)

Starten:  python -m bot.snapshot
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import pandas as pd

from . import config
from .report import markdown_table

log = logging.getLogger(__name__)

STATUS_DE = {
    "filled": "ausgeführt",
    "partially_filled": "teilweise ausgeführt",
    "new": "offen",
    "accepted": "offen",
    "pending_new": "offen",
    "held": "offen",
    "canceled": "storniert",
    "pending_cancel": "wird storniert",
    "expired": "verfallen",
    "done_for_day": "für heute beendet",
    "rejected": "abgelehnt",
}
SIDE_DE = {"buy": "Kauf", "sell": "Verkauf"}


def _money(v) -> str:
    return "" if v is None or pd.isna(v) else f"{v:,.2f}"


def _pct(v) -> str:
    return "" if v is None or pd.isna(v) else f"{v:+.2%}"


def write_snapshot(snap: dict, sectors: dict[str, str] | None = None) -> None:
    """Schreibt reports/depot.json und reports/depot.md."""
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    sectors = sectors or {}
    now = datetime.now(timezone.utc)

    for pos in snap["positions"]:
        pos["sector"] = sectors.get(pos["symbol"], "Unbekannt")
    data = {"created_at": now.isoformat(timespec="seconds"), **snap}
    (config.REPORT_DIR / "depot.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    acc = snap["account"]
    equity = acc.get("equity") or 0.0
    lines = [
        "# Depot (Momentaufnahme)",
        "",
        f"_Stand: {now.strftime('%Y-%m-%d %H:%M UTC')}_ (Alpaca **Papierdepot**, kein echtes Geld)",
        "",
        "## Konto",
        "",
        f"* Depotwert: **{_money(equity)} $**",
        f"* Bargeld: {_money(acc.get('cash'))} $",
    ]
    if acc.get("last_equity"):
        change = equity / acc["last_equity"] - 1
        lines.append(f"* Veränderung seit letztem Börsenschluss: **{change:+.2%}**")

    lines += ["", "## Positionen", ""]
    if snap["positions"]:
        pos = pd.DataFrame(snap["positions"]).sort_values("market_value", ascending=False)
        total_value = pos["market_value"].sum()
        total_pl = pos["unrealized_pl"].sum(min_count=1)
        table = pd.DataFrame({
            "Aktie": pos["symbol"],
            "Branche": pos["sector"],
            "Stück": pos["qty"].map(lambda v: f"{v:,.4f}"),
            "Einstand ($)": pos["avg_entry_price"].map(_money),
            "Kurs ($)": pos["current_price"].map(_money),
            "Wert ($)": pos["market_value"].map(_money),
            "Anteil": (pos["market_value"] / equity).map(lambda v: f"{v:.1%}") if equity else "",
            "G/V ($)": pos["unrealized_pl"].map(_money),
            "G/V (%)": pos["unrealized_plpc"].map(_pct),
        })
        lines.append(markdown_table(table, index=False))
        lines += ["", f"Summe Positionen: **{_money(total_value)} $**"
                      + (f", Gewinn/Verlust gesamt: **{_money(total_pl)} $**" if pd.notna(total_pl) else "")]
    else:
        lines.append("_Keine Positionen._")

    lines += ["", f"## Letzte Orders ({len(snap['orders'])})", ""]
    if snap["orders"]:
        od = pd.DataFrame(snap["orders"])
        table = pd.DataFrame({
            "Zeit (UTC)": od["submitted_at"].map(lambda v: v[:16].replace("T", " ") if v else ""),
            "Aktie": od["symbol"],
            "Richtung": od["side"].map(lambda v: SIDE_DE.get(v, v)),
            "Betrag ($)": od["notional"].map(_money),
            "Stück ausgeführt": od["filled_qty"].map(lambda v: "" if v is None or pd.isna(v) else f"{v:,.4f}"),
            "Ausführungskurs ($)": od["filled_avg_price"].map(_money),
            "Status": od["status"].map(lambda v: STATUS_DE.get(v, v)),
        })
        lines.append(markdown_table(table, index=False))
    else:
        lines.append("_Keine Orders._")

    lines += ["", "Maschinenlesbar: [depot.json](depot.json) · Bot Status: [README.md](README.md)", ""]
    (config.REPORT_DIR / "depot.md").write_text("\n".join(lines), encoding="utf-8")
    log.info("Depot gespeichert: %d Positionen, %d Orders", len(snap["positions"]), len(snap["orders"]))


def save_snapshot(broker, sectors: dict[str, str] | None = None) -> bool:
    """Abfrage + Speichern. Fehler werden nur protokolliert, damit ein Lauf daran nicht scheitert."""
    try:
        write_snapshot(broker.snapshot(), sectors)
        return True
    except Exception as exc:  # noqa: BLE001
        log.warning("Depot Abfrage fehlgeschlagen: %s", exc)
        return False


def main() -> None:
    from .broker import AlpacaPaperBroker
    from .universe import load_sp500_sectors

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        sectors = load_sp500_sectors()
    except Exception as exc:  # noqa: BLE001
        log.warning("Branchen nicht verfügbar: %s", exc)
        sectors = {}
    broker = AlpacaPaperBroker()
    write_snapshot(broker.snapshot(), sectors)  # hier bewusst ohne Abfangen: Fehler sollen sichtbar sein


if __name__ == "__main__":
    main()
