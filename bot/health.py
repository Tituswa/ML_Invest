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


def find_problems(day: date | None, state: BotState) -> list[str]:
    """
    day: der letzte Börsentag, für den der Bot fertig sein muss. Das ist der Tag vor dem
    zuletzt eröffneten Börsentag: Bis zur nächsten Eröffnung darf ein verspäteter Lauf
    den Tag noch nachholen, dafür gibt es also noch keinen Alarm.
    """
    if day is None:
        return []
    problems = []
    if state.last_run is None or state.last_run < day.isoformat():
        problems.append(
            f"Am {day.isoformat()} war ein Börsentag, aber es gibt keinen erfolgreichen Lauf des Bots. "
            f"Letzter erfolgreicher Lauf: {state.last_run or 'unbekannt'}. "
            "Mögliche Ursachen: GitHub hat bis zur nächsten Eröffnung keinen Lauf gestartet, oder die Läufe "
            "sind mit einem Fehler abgebrochen (dann gibt es dazu ein eigenes Issue)."
        )
    if state.last_rebalance and BotState.days_since(state.last_rebalance, day) > 21:
        problems.append(
            f"Die letzte Umschichtung war am {state.last_rebalance}, also vor mehr als 3 Wochen "
            "(geplant: alle 2 Wochen)."
        )
    return problems


def main() -> None:
    from .broker import AlpacaPaperBroker

    logging.basicConfig(level=logging.WARNING)
    day = AlpacaPaperBroker().trading_day_to_check()
    for problem in find_problems(day, load_state()):
        print(problem)


if __name__ == "__main__":
    main()
