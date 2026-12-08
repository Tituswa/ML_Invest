"""
Zentrale Einstellungen des Bots.

Alle "Stellschrauben" stehen hier an einem Ort. Wenn du etwas ausprobieren
willst (zum Beispiel mehr oder weniger Aktien im Depot), musst du nur diese
Datei ändern.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# Wurzelordner des Projekts (der Ordner, in dem README.md liegt)
ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data"        # zwischengespeicherte Daten (z.B. Liste der S&P 500 Aktien)
MODEL_DIR = ROOT / "models"     # das trainierte Modell
STATE_DIR = ROOT / "state"      # "Gedächtnis" des Bots zwischen zwei Läufen
REPORT_DIR = ROOT / "reports"   # Berichte und Verlauf des Depotwerts

MODEL_FILE = MODEL_DIR / "model.txt"
MODEL_INFO_FILE = MODEL_DIR / "model_info.json"
STATE_FILE = STATE_DIR / "state.json"
EQUITY_LOG_FILE = REPORT_DIR / "equity_log.csv"
TRADE_LOG_FILE = REPORT_DIR / "trade_log.csv"
REPORT_FILE = REPORT_DIR / "README.md"


@dataclass(frozen=True)
class Settings:
    # Portfolio
    top_n: int = 20             # so viele Aktien hält der Bot gleichzeitig
    keep_rank: int = 40         # eine gehaltene Aktie bleibt, solange sie unter den besten 40 ist
                                # (verhindert unnötiges Hin und Her, spart Kosten)
    max_weight: float = 0.08    # höchstens 8 % des Depots in einer einzigen Aktie
    cash_buffer: float = 0.02   # 2 % bleiben immer als Bargeld liegen
    min_trade_usd: float = 25.0 # kleinere Anpassungen als 25 $ werden ignoriert
    min_price: float = 5.0      # Aktien unter 5 $ werden nicht gekauft
    max_per_sector: int | None = 4  # höchstens 4 Aktien aus derselben Branche (gegen Klumpenrisiko)
                                    # None = keine Grenze
    vol_exclude_top: float | None = None  # z.B. 0.20 = die 20 % schwankungsstärksten Aktien (letzte
                                          # 3 Monate) werden nicht gekauft. None = keine Grenze.
                                          # Abgeschaltet nach Backtest vom 06.12.2026 (Variante 4 gewählt).

    # Modell
    horizon_days: int = 20      # das Modell schätzt, welche Aktien in den nächsten
                                # 20 Handelstagen (ca. 1 Monat) besser laufen
    history_years: int = 6      # so viele Jahre Kurse werden zum Training geladen
    target: str = "risk_adjusted"      # was das Modell lernt: "return" (reine Rendite) oder
                                # "risk_adjusted" (Rendite im Verhältnis zur Schwankung).
                                # Der Backtest vergleicht immer beide, egal was hier steht.

    # Zeitplan
    feature_set: str = "fundamental"  # "base" = 12 Kursmerkmale, "sector" = zusätzlich 6 Branchenmerkmale,
                                      # "fundamental" = zusätzlich 6 Merkmale aus SEC Daten.
                                      # Umgestellt am 08.12.2026 nach Backtest Schritt 4 und Prüfzeitraum 2026
                                      # (Sharpe 0,74 statt 0,65 bzw. 0,82 statt 0,74). Zurück: "base"
    ensemble_horizons: tuple[int, ...] = ()  # leer = ein Modell mit horizon_days. Z.B. (5, 20, 60):
                                             # drei Modelle, deren Ranglisten gemittelt werden
    weighting: str = "equal"    # "equal" = gleich gewichtet, "inverse_vol" = ruhige Aktien höher
    score_smoothing_days: int = 1  # >1: Rangliste über so viele Tage mitteln (weniger Umschichten)
    rebalance_every_days: int = 14  # Depot wird alle 2 Wochen umgeschichtet
    retrain_every_days: int = 30    # Modell wird etwa einmal im Monat neu trainiert

    # Backtest (Simulation mit historischen Daten)
    cost_bps: float = 5.0           # angenommene Handelskosten: 5 Basispunkte = 0,05 % pro Umsatz
    backtest_retrain_every: int = 63    # im Backtest alle 63 Handelstage (ca. 3 Monate) neu trainieren
    backtest_rebalance_every: int = 10  # im Backtest alle 2 Wochen (10 Handelstage) umschichten
    backtest_min_train_days: int = 504  # mindestens 2 Jahre Daten, bevor zum ersten Mal trainiert wird
    backtest_vol_exclude_top: float = 0.20  # Vola Grenze für die Vergleichsvarianten im Backtest,
                                            # unabhängig davon, ob sie live genutzt wird
    backtest_years: int = 11            # Alpaca hat Tagesdaten ab 2016
    backtest_holdout_start: str = "2026-01-01"  # Prüfzeitraum: wird im Backtest ausgeblendet, damit
                                                # Entscheidungen nicht auf diesen Daten beruhen

    # Daten
    benchmark: str = "SPY"      # Vergleichsmaßstab: ETF auf den S&P 500
    data_feed: str = os.getenv("ALPACA_DATA_FEED", "sip")  # "sip" (alle Börsen) oder "iex"


SETTINGS = Settings()
