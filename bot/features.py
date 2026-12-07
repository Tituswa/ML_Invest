"""
Merkmale ("Features") und Zielgröße ("Target") berechnen.

Ein Machine Learning Modell versteht keine Kurscharts. Es braucht Zahlen.
Für jede Aktie und jeden Tag berechnen wir deshalb einige Kennzahlen, z.B.:

    ret_21       Rendite der letzten 21 Handelstage (ca. 1 Monat)
    mom_12_1     "Momentum": Rendite der letzten 12 Monate ohne den letzten Monat
    vol_63       Schwankungsbreite (Volatilität) der letzten 3 Monate
    dist_sma200  Abstand des Kurses zum 200 Tage Durchschnitt
    rsi_14       Relative Stärke Index (überkauft / überverkauft)
    ...

WICHTIG: Jedes Merkmal am Tag t nutzt nur Kurse bis einschließlich Tag t.
Würden wir versehentlich zukünftige Kurse verwenden ("Look ahead Bias"),
sähe der Backtest fantastisch aus, live würde es aber nicht funktionieren.

Ranking: Wir rechnen jedes Merkmal pro Tag in einen Rang zwischen 0 und 1 um
(0 = niedrigster Wert aller Aktien an diesem Tag, 1 = höchster). Dadurch ist
es egal, ob der Gesamtmarkt gerade ruhig oder hektisch ist. Das Modell lernt
nur, welche Aktie im Vergleich zu den anderen auffällt.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

FEATURE_COLUMNS = [
    "ret_5",
    "ret_21",
    "ret_63",
    "ret_126",
    "mom_12_1",
    "vol_21",
    "vol_63",
    "dist_sma50",
    "dist_sma200",
    "rsi_14",
    "drawdown_252",
    "volume_trend",
]

# So viele Handelstage Vorlauf braucht das längste Merkmal (252 Tage = 1 Jahr)
MIN_HISTORY_DAYS = 253


def _rsi(close: pd.DataFrame, window: int = 14) -> pd.DataFrame:
    delta = close.diff()
    gain = delta.clip(lower=0).rolling(window).mean()
    loss = (-delta.clip(upper=0)).rolling(window).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def _raw_features(close: pd.DataFrame, volume: pd.DataFrame) -> dict[str, pd.DataFrame]:
    daily_ret = close.pct_change(fill_method=None)
    return {
        "ret_5": close / close.shift(5) - 1,
        "ret_21": close / close.shift(21) - 1,
        "ret_63": close / close.shift(63) - 1,
        "ret_126": close / close.shift(126) - 1,
        "mom_12_1": close.shift(21) / close.shift(252) - 1,
        "vol_21": daily_ret.rolling(21).std(),
        "vol_63": daily_ret.rolling(63).std(),
        "dist_sma50": close / close.rolling(50).mean() - 1,
        "dist_sma200": close / close.rolling(200).mean() - 1,
        "rsi_14": _rsi(close),
        "drawdown_252": close / close.rolling(252).max() - 1,
        "volume_trend": volume.rolling(5).mean() / volume.rolling(63).mean(),
    }


def _to_long(wide: pd.DataFrame, name: str) -> pd.Series:
    """Tabelle (Tage x Aktien) -> lange Liste mit Index (date, symbol)."""
    series = wide.stack().dropna()
    series.index.names = ["date", "symbol"]
    series.name = name
    return series


def _apply_mask(wide: pd.DataFrame, mask: pd.DataFrame | None) -> pd.DataFrame:
    """Nur Aktien behalten, die an diesem Tag zum Universum gehörten (sonst NaN)."""
    if mask is None:
        return wide
    m = mask.reindex(index=wide.index, columns=wide.columns).fillna(False).astype(bool)
    return wide.where(m)


def build_features(close: pd.DataFrame, volume: pd.DataFrame, mask: pd.DataFrame | None = None) -> pd.DataFrame:
    """
    Berechnet alle Merkmale als Ränge (0 bis 1) pro Tag.

    mask: optional Tabelle (Tage x Aktien) mit True = Aktie war an diesem Tag im
          Index. Dann werden nur diese Aktien gerankt und zurückgegeben. Die
          Kurse davor werden trotzdem für die Berechnung genutzt (z.B. Momentum).

    Rückgabe: DataFrame mit Index (date, symbol) und den Spalten FEATURE_COLUMNS.
    Zeilen, bei denen ein Merkmal fehlt (z.B. zu kurze Historie), werden entfernt.
    """
    raw = _raw_features(close, volume)
    parts = []
    for name in FEATURE_COLUMNS:
        wide = _apply_mask(raw[name].replace([np.inf, -np.inf], np.nan), mask)
        ranked = wide.rank(axis=1, pct=True)  # Rang innerhalb des Tages
        parts.append(_to_long(ranked, name))
    features = pd.concat(parts, axis=1, join="inner")
    return features[FEATURE_COLUMNS].sort_index()


TARGET_KINDS = {
    "return": "Rendite",
    "risk_adjusted": "Rendite je Risiko",
}


def build_target(close: pd.DataFrame, horizon: int, kind: str = "return",
                 mask: pd.DataFrame | None = None) -> pd.Series:
    """
    Zielgröße: Wie gut lief die Aktie in den NÄCHSTEN `horizon` Handelstagen
    im Vergleich zu allen anderen? (Rang 0 bis 1)

    Das ist genau das, was das Modell vorhersagen soll. Für die letzten
    `horizon` Tage gibt es noch keine Zielgröße, weil die Zukunft fehlt.

    kind="return":         reine Rendite. Problem: Stark schwankende Aktien
                           landen öfter ganz oben (und ganz unten). Das Modell
                           lernt dann vor allem "nimm riskante Aktien".
    kind="risk_adjusted":  Rendite geteilt durch die bisherige Schwankung
                           (letzte 63 Handelstage). Eine Aktie mit +10 % bei
                           ruhigem Verlauf zählt mehr als +10 % bei wildem
                           Auf und Ab. So lohnt sich "einfach riskant kaufen"
                           für das Modell nicht mehr.
    """
    if kind not in TARGET_KINDS:
        raise ValueError(f"Unbekannte Zielgröße: {kind}")
    future_return = close.shift(-horizon) / close - 1
    if kind == "risk_adjusted":
        past_vol = close.pct_change(fill_method=None).rolling(63).std()
        future_return = future_return / past_vol.replace(0, np.nan)
    future_return = _apply_mask(future_return.replace([np.inf, -np.inf], np.nan), mask)
    ranked = future_return.rank(axis=1, pct=True)
    return _to_long(ranked, "target")


def latest_features(features: pd.DataFrame) -> pd.DataFrame:
    """Nur die Merkmale des letzten verfügbaren Tages (für die Live Entscheidung)."""
    last_date = features.index.get_level_values("date").max()
    return features.xs(last_date, level="date")
