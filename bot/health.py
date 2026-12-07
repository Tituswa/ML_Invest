"""
Gesundheitscheck nach Börsenschluss (läuft im Workflow "Depot abfragen").

Prüft, ob der Bot heute erfolgreich gelaufen ist. Wenn nicht, gibt das Programm
eine Beschreibung des Problems aus, und der Workflow legt daraus ein GitHub
Issue an. Du bekommst dann eine Benachrichtigung von GitHub (je nach deinen
Einstellungen per Mail oder in der App).

Starten:  python -m bot.health   (Ausgabe leer = alles in Ordnung)
"""

from __future__ import annotations

import logging
from datetime import date

from .state import BotState, load_state

log = logging.getLogger(__name__)


def find_problems(today: date, trading_day: bool, state: BotState) -> list[str]:
    if not trading_day:
        return []
    problems = []
    if state.last_run != today.isoformat():
        problems.append(
            f"Heute ({today.isoformat()}) war ein Börsentag, aber es gibt keinen erfolgreichen Lauf des Bots. "
            f"Letzter erfolgreicher Lauf: {state.last_run or 'unbekannt'}. "
            "Mögliche Ursachen: GitHub hat die geplanten Läufe nicht gestartet, oder alle drei Läufe "
            "sind mit einem Fehler abgebrochen (dann gibt es dazu ein eigenes Issue)."
        )
    if state.last_rebalance and BotState.days_since(state.last_rebalance, today) > 21:
        problems.append(
            f"Die letzte Umschichtung war am {state.last_rebalance}, also vor mehr als 3 Wochen "
            "(geplant: alle 2 Wochen)."
        )
    return problems


def main() -> None:
    from .broker import AlpacaPaperBroker
    from .data import today_ny

    logging.basicConfig(level=logging.WARNING)
    today = today_ny().date()
    trading_day = AlpacaPaperBroker().was_trading_day(today)
    for problem in find_problems(today, trading_day, load_state()):
        print(problem)


if __name__ == "__main__":
    main()
