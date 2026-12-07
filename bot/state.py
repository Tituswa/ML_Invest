"""
Das "Gedächtnis" des Bots zwischen zwei Läufen (gespeichert in state/state.json).

GitHub Actions startet jeden Tag einen frischen Computer. Damit der Bot
weiß, wann er zuletzt umgeschichtet oder trainiert hat, schreiben wir das
in eine kleine Datei, die zurück ins Repository gespeichert wird.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date

from . import config


@dataclass
class BotState:
    start_date: str | None = None       # erster Lauf
    start_equity: float | None = None   # Depotwert beim ersten Lauf
    start_benchmark: float | None = None  # SPY Kurs beim ersten Lauf
    last_train: str | None = None       # letztes Training (ISO Datum)
    last_rebalance: str | None = None   # letzte Umschichtung (ISO Datum)
    last_run: str | None = None         # letzter erfolgreicher Lauf an einem Börsentag

    @staticmethod
    def days_since(iso_day: str | None, today: date) -> float:
        if iso_day is None:
            return float("inf")
        return (today - date.fromisoformat(iso_day)).days


def load_state() -> BotState:
    if config.STATE_FILE.exists():
        return BotState(**json.loads(config.STATE_FILE.read_text()))
    return BotState()


def save_state(state: BotState) -> None:
    config.STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    config.STATE_FILE.write_text(json.dumps(asdict(state), indent=2))
