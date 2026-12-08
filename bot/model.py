"""
Das eigentliche Machine Learning Modell.

Wir verwenden LightGBM, ein "Gradient Boosting" Verfahren. Vereinfacht:
Es baut viele kleine Entscheidungsbäume nacheinander. Jeder neue Baum
versucht, die Fehler der bisherigen Bäume auszugleichen.

Ein einzelner Baum könnte z.B. lernen:
    "Wenn Momentum hoch UND Volatilität niedrig -> eher überdurchschnittlich"

Eingabe:  die Merkmale aus features.py (Ränge 0 bis 1)
Ausgabe:  eine Punktzahl je Aktie. Höher = das Modell erwartet eine bessere
          Entwicklung als bei den anderen Aktien.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import lightgbm as lgb
import pandas as pd

from . import config
from .features import build_features, build_target

log = logging.getLogger(__name__)

# Bewusst einfache und eher vorsichtige Einstellungen.
# "min_data_in_leaf" hoch und "learning_rate" klein helfen gegen Overfitting
# (= Auswendiglernen von Zufallsmustern).
MODEL_PARAMS = dict(
    objective="regression",
    learning_rate=0.03,
    num_leaves=15,
    min_data_in_leaf=500,
    bagging_fraction=0.8,   # jeder Baum sieht nur 80 % der Zeilen
    bagging_freq=1,
    feature_fraction=0.8,   # ... und nur 80 % der Merkmale
    lambda_l2=1.0,
    seed=42,
    verbose=-1,
)
NUM_TREES = 300


def make_training_data(
    close: pd.DataFrame, volume: pd.DataFrame, horizon: int, target: str = "return",
    sectors: pd.DataFrame | None = None,
    fundamentals: dict[str, pd.DataFrame] | None = None,
    mask: pd.DataFrame | None = None,
) -> tuple[pd.DataFrame, pd.Series]:
    """Merkmale (X) und Zielgröße (y) zusammenführen. Nur Zeilen, bei denen beides existiert."""
    X = build_features(close, volume, mask=mask, sectors=sectors, fundamentals=fundamentals)
    y = build_target(close, horizon, target, mask=mask)
    data = X.join(y, how="inner").dropna()
    return data[list(X.columns)], data["target"]


def train(X: pd.DataFrame, y: pd.Series) -> lgb.Booster:
    """Trainiert ein neues Modell und gibt es zurück."""
    if len(X) < 1000:
        raise ValueError(f"Zu wenige Trainingsdaten ({len(X)} Zeilen).")
    dataset = lgb.Dataset(X, label=y)  # alle Spalten von X sind Merkmale
    return lgb.train(MODEL_PARAMS, dataset, num_boost_round=NUM_TREES)


def predict(booster: lgb.Booster, X: pd.DataFrame) -> pd.Series:
    """Punktzahl je Zeile von X (höher = besser). Nutzt genau die Merkmale aus dem Training."""
    scores = booster.predict(X[booster.feature_name()])
    return pd.Series(scores, index=X.index, name="score")


def feature_importance(booster: lgb.Booster) -> pd.Series:
    """Wie stark hat das Modell welches Merkmal genutzt? (gut zum Verstehen)"""
    gains = booster.feature_importance(importance_type="gain")
    imp = pd.Series(gains, index=booster.feature_name()).sort_values(ascending=False)
    return (imp / imp.sum()).round(3)


def save(booster: lgb.Booster, info: dict, model_file: Path | None = None, info_file: Path | None = None) -> None:
    model_file = model_file or config.MODEL_FILE
    info_file = info_file or config.MODEL_INFO_FILE
    model_file.parent.mkdir(parents=True, exist_ok=True)
    booster.save_model(str(model_file))
    info = {
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "features": booster.feature_name(),
        "feature_importance": feature_importance(booster).to_dict(),
        **info,
    }
    info_file.write_text(json.dumps(info, indent=2, ensure_ascii=False))
    log.info("Modell gespeichert: %s", model_file)


def model_file_for(horizon: int, main_horizon: int) -> Path:
    """Das Hauptmodell liegt in models/model.txt, weitere Horizonte in models/model_h<Tage>.txt."""
    return config.MODEL_FILE if horizon == main_horizon else config.MODEL_DIR / f"model_h{horizon}.txt"


def saved_horizons() -> list[int] | None:
    """Für welche Horizonte gibt es gespeicherte Modelle? (None = unbekannt, altes Format)"""
    if not config.MODEL_INFO_FILE.exists():
        return None
    return json.loads(config.MODEL_INFO_FILE.read_text()).get("horizons")


def combined_scores(boosters: dict[int, lgb.Booster], features: pd.DataFrame, smoothing_days: int = 1) -> pd.Series:
    """
    Punktzahl je Aktie für den letzten Tag in `features`.

    * Ein Modell, keine Glättung: direkt die Vorhersage (wie bisher).
    * Mehrere Horizonte: Ränge der einzelnen Modelle werden gemittelt.
    * Glättung über n Tage: Ränge der letzten n Tage werden gemittelt. So springt
      eine Aktie nicht wegen eines einzigen Tages in die Liste und wieder heraus.
    """
    dates = features.index.get_level_values("date").unique().sort_values()
    last = features.xs(dates[-1], level="date")
    if len(boosters) == 1 and smoothing_days <= 1:
        return predict(next(iter(boosters.values())), last)
    days = dates[-max(smoothing_days, 1):]
    ranks = []
    for day in days:
        X_day = features.xs(day, level="date")
        per_model = [predict(b, X_day).rank(pct=True) for b in boosters.values()]
        ranks.append(pd.concat(per_model, axis=1).mean(axis=1))
    return pd.concat(ranks, axis=1).reindex(last.index).mean(axis=1).rename("score")


def saved_features() -> list[str] | None:
    """Mit welchen Merkmalen wurde das gespeicherte Modell trainiert?"""
    if not config.MODEL_INFO_FILE.exists():
        return None
    return json.loads(config.MODEL_INFO_FILE.read_text()).get("features")


def saved_target() -> str | None:
    """Mit welcher Zielgröße wurde das gespeicherte Modell trainiert? (None = unbekannt)"""
    if not config.MODEL_INFO_FILE.exists():
        return None
    return json.loads(config.MODEL_INFO_FILE.read_text()).get("target", "return")


def load(model_file: Path | None = None) -> lgb.Booster:
    return lgb.Booster(model_file=str(model_file or config.MODEL_FILE))
