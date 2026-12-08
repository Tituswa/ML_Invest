"""
Alter von Zwischenspeichern in data/ zuverlässig bestimmen.

Das Änderungsdatum einer Datei taugt dafür nicht: GitHub Actions checkt das
Repository bei jedem Lauf frisch aus, dann wirkt jede Datei "neu". Deshalb
schreiben wir beim Speichern das Ladedatum in eine kleine Zusatzdatei
(z.B. data/sp500_tickers.csv.stamp), die mit ins Repository kommt.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path


def _stamp(path: Path) -> Path:
    return path.with_name(path.name + ".stamp")


def mark_fresh(path: Path) -> None:
    """Nach dem Speichern aufrufen: merkt sich, wann die Daten geladen wurden."""
    _stamp(path).write_text(datetime.now(timezone.utc).isoformat(timespec="seconds"))


def age_days(path: Path) -> float:
    """Alter in Tagen. Ohne Zusatzdatei unendlich alt (wird dann neu geladen)."""
    stamp = _stamp(path)
    if not path.exists() or not stamp.exists():
        return float("inf")
    try:
        loaded = datetime.fromisoformat(stamp.read_text().strip())
    except ValueError:
        return float("inf")
    return (datetime.now(timezone.utc) - loaded).total_seconds() / 86400
