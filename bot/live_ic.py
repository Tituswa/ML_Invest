"""
Live Vorhersagequalität (IC) messen.

Im Backtest messen wir, wie gut die Rangliste des Modells zur späteren Rendite
passt. Dasselbe machen wir hier mit den echten Live Entscheidungen:

1. Bei jeder Umschichtung wird die komplette Rangliste gespeichert
   (reports/scores_log.csv).
2. Sobald seit einer gespeicherten Rangliste genug Handelstage vergangen
   sind (Horizont, 20 Tage), wird verglichen: Passt die Reihenfolge zur
   tatsächlichen Rendite? Das Ergebnis landet in reports/live_ic.csv.

So siehst du nach einigen Monaten, ob das Modell live ähnlich gut ist wie im
Backtest. Fehler in diesem Modul dürfen den Handel nie stören, deshalb fängt
run_daily sie ab.
"""

from __future__ import annotations

import logging

import pandas as pd

from . import config

log = logging.getLogger(__name__)


def _scores_file():
    return config.REPORT_DIR / "scores_log.csv"


def _ic_file():
    return config.REPORT_DIR / "live_ic.csv"


def record_scores(day: str, scores: pd.Series) -> None:
    """Rangliste eines Tages anhängen (ein zweiter Eintrag am selben Tag ersetzt den ersten)."""
    f = _scores_file()
    new = pd.DataFrame({"date": day, "symbol": scores.index, "score": scores.round(6).to_numpy()})
    if f.exists():
        old = pd.read_csv(f, dtype={"date": str})
        new = pd.concat([old[old["date"] != day], new])
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    new.to_csv(f, index=False)


def update_live_ic(close: pd.DataFrame, horizon: int) -> pd.DataFrame | None:
    """
    Wertet alle gespeicherten Ranglisten aus, deren Horizont inzwischen vorbei ist.

    Start ist der letzte Schlusskurs VOR dem Entscheidungstag (darauf beruhte die
    Rangliste), Ende `horizon` Handelstage später.
    """
    if not _scores_file().exists():
        return None
    scores = pd.read_csv(_scores_file(), dtype={"date": str})
    done = pd.read_csv(_ic_file(), dtype={"date": str}) if _ic_file().exists() else \
        pd.DataFrame(columns=["date", "horizon", "ic", "n", "ret_top20", "ret_all"])
    rows = []
    for day, grp in scores.groupby("date"):
        if day in set(done["date"]):
            continue
        before = close.index[close.index < pd.Timestamp(day)]
        if len(before) == 0:
            continue
        start_pos = close.index.get_loc(before[-1])
        end_pos = start_pos + horizon
        if end_pos >= len(close.index):
            continue  # Horizont noch nicht vorbei
        ret = close.iloc[end_pos] / close.iloc[start_pos] - 1
        s = grp.set_index("symbol")["score"]
        both = pd.concat([s, ret.reindex(s.index)], axis=1, keys=["score", "ret"]).dropna()
        if len(both) < 30:
            continue
        top = both.nlargest(20, "score")
        rows.append({"date": day, "horizon": horizon,
                     "ic": round(float(both["score"].rank().corr(both["ret"].rank())), 4),
                     "n": len(both), "ret_top20": round(float(top["ret"].mean()), 4),
                     "ret_all": round(float(both["ret"].mean()), 4)})
    if rows:
        done = pd.concat([done, pd.DataFrame(rows)]).sort_values("date")
        done.to_csv(_ic_file(), index=False)
    return done


def summary_text(done: pd.DataFrame | None) -> str:
    if done is None or done.empty:
        return "Live IC: noch keine Messung (die erste ist ca. 20 Handelstage nach der ersten Rangliste möglich)."
    ic = done["ic"].astype(float)
    return (f"Live IC: Ø {ic.mean():+.3f} aus {len(ic)} Messungen, positiv in {(ic > 0).mean():.0%}. "
            f"Top 20 Ø {done['ret_top20'].astype(float).mean():+.2%} gegenüber allen Ø "
            f"{done['ret_all'].astype(float).mean():+.2%} je {int(done['horizon'].iloc[-1])} Handelstage.")
