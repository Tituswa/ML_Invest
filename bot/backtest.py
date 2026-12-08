"""
Backtest: Wie hätte die Strategie in der Vergangenheit abgeschnitten?

Ablauf ("Walk Forward"): Wir laufen Tag für Tag durch die Geschichte und
tun so, als wäre das jeweils "heute":

  * Alle 63 Handelstage wird das Modell neu trainiert, aber NUR mit Daten,
    die an diesem Tag schon bekannt waren.
  * Alle 2 Wochen wird das Depot nach der Rangliste des Modells umgeschichtet.
  * Für jeden Umschichtungsumsatz werden Handelskosten abgezogen.

Es werden mehrere Varianten gleichzeitig gerechnet: altes und neues Lernziel,
jeweils mit und ohne Grenzen (siehe default_variants). So siehst du in einem
Lauf, welche Änderung was bewirkt. Außerdem wird die Vorhersagequalität (IC)
des Modells gemessen.

Verglichen wird außerdem mit:
  * SPY (S&P 500 ETF kaufen und liegen lassen)
  * "Alle gleich": alle Aktien des Universums mit gleichem Gewicht.
    Ist das ML Depot nicht besser als das, hat das Modell nichts gelernt.

Starten:  python -m bot.backtest --provider alpaca --years 11

Prüfzeitraum: Alle Kurse ab settings.backtest_holdout_start (2026) werden
standardmäßig gar nicht erst geladen. Entscheidungen über neue Einstellungen
fallen nur auf Basis der Jahre davor. Erst ganz am Ende wird einmal mit
--reveal-holdout nachgeschaut, ob sich das Ergebnis im unberührten Zeitraum hält.

Universum: Standardmäßig gilt an jedem Tag die damalige Zusammensetzung des
S&P 500 (Datenset github.com/fja05680/sp500, siehe universe.py). Ohne diese
Korrektur würden nur die heutigen Mitglieder getestet, also nur Firmen, die
es "geschafft" haben (Survivorship Bias). Mit --universe current lässt sich
der alte Stand zum Vergleich rechnen.

Wichtige Einschränkungen (stehen auch im Bericht):
  * Für Aktien, die nicht mehr existieren, fehlen teils Kurse (Abdeckung im Bericht)
  * Gehandelt wird im Backtest zum Schlusskurs des Signaltages. Live wird
    erst am nächsten Handelstag gekauft. Kleine Abweichungen sind normal.
  * Ein guter Backtest ist KEIN Beweis, dass es in Zukunft funktioniert.
"""

from __future__ import annotations

import argparse
import json
import logging
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from . import model as ml
from . import config
from .config import SETTINGS, Settings
from .data import PriceData, load_prices, today_ny
from .features import (SECTOR_ETFS, TARGET_KINDS, assign_sectors, build_features, build_target,
                       feature_columns)
from .portfolio import WEIGHTINGS, filter_candidates, select_portfolio, target_weights
from .report import markdown_table

log = logging.getLogger(__name__)
TRADING_DAYS = 252


@dataclass
class BacktestResult:
    returns: pd.DataFrame          # tägliche Renditen, eine Spalte je Variante plus "SPY" und "Alle gleich"
    turnover: dict[str, float]     # durchschnittlicher Umsatz (Käufe + Verkäufe) pro Umschichtung je Variante
    n_retrains: int
    variants: dict[str, Settings]  # Einstellungen je Variante
    ic: pd.DataFrame | None = None  # Vorhersagequalität je Messtag und Lernziel
    universe_note: str = "Nur heutige Indexmitglieder (Survivorship Bias)"
    sector_check: str = ""
    holdout_hidden: bool = False

    @property
    def equity(self) -> pd.DataFrame:
        return (1 + self.returns).cumprod()

    def metrics(self) -> pd.DataFrame:
        return pd.DataFrame({c: performance_metrics(self.returns[c]) for c in self.returns.columns}).T


def performance_metrics(daily: pd.Series) -> dict[str, float]:
    daily = daily.dropna()
    curve = (1 + daily).cumprod()
    years = len(daily) / TRADING_DAYS
    total = curve.iloc[-1] - 1
    cagr = curve.iloc[-1] ** (1 / years) - 1 if years > 0 else np.nan
    vol = daily.std() * np.sqrt(TRADING_DAYS)
    sharpe = daily.mean() / daily.std() * np.sqrt(TRADING_DAYS) if daily.std() > 0 else np.nan
    max_dd = (curve / curve.cummax() - 1).min()
    return {
        "Gesamtrendite": total,
        "Rendite p.a.": cagr,
        "Volatilität p.a.": vol,
        "Sharpe Ratio": sharpe,
        "Max. Verlust (Drawdown)": max_dd,
    }


def yearly_sharpe(returns: pd.DataFrame) -> pd.DataFrame:
    """Sharpe Ratio je Kalenderjahr (Zeilen: Strategien, Spalten: Jahre)."""
    def sharpe(x: pd.Series) -> float:
        return x.mean() / x.std() * np.sqrt(TRADING_DAYS) if x.std() > 0 else np.nan
    return returns.groupby(returns.index.year).agg(sharpe).T


def yearly_ic(ic: pd.DataFrame) -> pd.DataFrame:
    """Durchschnittlicher IC je Kalenderjahr und Modell."""
    years = pd.to_datetime(ic["date"]).dt.year
    return ic.groupby(["model", years])["IC"].mean().unstack()


def summary(result: BacktestResult) -> dict:
    """Kennzahlen als einfache Zahlen, um Läufe miteinander zu vergleichen."""
    m = result.metrics()
    out = {
        "start": str(result.returns.index[0].date()),
        "end": str(result.returns.index[-1].date()),
        "metrics": {name: {k: round(float(v), 4) for k, v in row.items()} for name, row in m.iterrows()},
        "turnover_per_rebalance": {k: round(v, 4) for k, v in result.turnover.items()},
        "variants": {name: {"target": v.target, "feature_set": v.feature_set,
                            "horizons": list(_horizons(v)), "weighting": v.weighting,
                            "smoothing": v.score_smoothing_days, "rebalance_every": v.backtest_rebalance_every}
                     for name, v in result.variants.items()},
    }
    if result.ic is not None and len(result.ic):
        out["ic"] = {t: round(float(g["IC"].mean()), 4) for t, g in result.ic.groupby("model")}
        out["ic_positive_share"] = {t: round(float((g["IC"].dropna() > 0).mean()), 4)
                                    for t, g in result.ic.groupby("model")}
    return out


LIVE = "A Live Einstellung"
FEATURE_SET_NAMES = {"base": "Kursmerkmale", "sector": "Kurs + Branchenmerkmale",
                     "fundamental": "Kurs + Fundamentalmerkmale"}


def _horizons(v: Settings) -> tuple[int, ...]:
    return tuple(v.ensemble_horizons) or (v.horizon_days,)


def _score_key(v: Settings) -> tuple:
    """Alles, was die Punktzahl einer Variante bestimmt."""
    return (v.target, v.feature_set, _horizons(v), max(v.score_smoothing_days, 1))


def model_label(target: str, feature_set: str = "base", horizons: tuple[int, ...] = (),
                smoothing: int = 1, default_h: int = 20) -> str:
    """Lesbarer Name eines Modells, z.B. 'Rendite je Risiko, Kurs + Branchenmerkmale'."""
    parts = [TARGET_KINDS[target]]
    if feature_set != "base":
        parts.append(FEATURE_SET_NAMES.get(feature_set, feature_set))
    if horizons and tuple(horizons) != (default_h,):
        parts.append("Horizonte " + "/".join(str(h) for h in horizons))
    if smoothing > 1:
        parts.append(f"geglättet {smoothing} Tage")
    return ", ".join(parts)


def experiment_variants(name: str, settings: Settings = SETTINGS) -> dict[str, Settings]:
    """
    Ein Experiment vergleicht die heutige Live Einstellung (Variante A) mit
    einer oder mehreren Neuerungen. Nur so ist klar, was die Neuerung bringt.
    """
    live = settings
    experiments = {
        "grenzen": lambda: default_variants(settings),
        "branche": lambda: {LIVE: live, "B + Branchenmerkmale": replace(live, feature_set="sector")},
        "horizonte": lambda: {LIVE: live, "B + Horizonte 5/20/60": replace(live, ensemble_horizons=(5, 20, 60))},
        "gewichtung": lambda: {LIVE: live, "B + Gewichtung nach Risiko": replace(live, weighting="inverse_vol")},
        # Alle Neuerungen einzeln gegen die Live Einstellung, in einem Lauf
        "einzeln": lambda: {
            LIVE: live,
            "B + Branchenmerkmale": replace(live, feature_set="sector"),
            "C + Horizonte 5/20/60": replace(live, ensemble_horizons=(5, 20, 60)),
            "D + Gewichtung nach Risiko": replace(live, weighting="inverse_vol"),
            "E + Glättung 5 Tage": replace(live, score_smoothing_days=5),
            "F + Glättung 5 Tage, wöchentlich": replace(live, score_smoothing_days=5, backtest_rebalance_every=5),
        },
        # Schritt 4: beide Varianten laufen nur auf Aktien mit Fundamentaldaten (siehe main).
        # A ist ausdrücklich ohne Fundamentaldaten, weil die Live Einstellung sie seit
        # dem 08.12.2026 selbst nutzt (sonst wären A und B gleich).
        "fundamental": lambda: {"A nur Kursmerkmale": replace(live, feature_set="base"),
                                "B + Fundamentaldaten": replace(live, feature_set="fundamental")},
        "glaettung": lambda: {LIVE: live,
                              "B + Glättung 5 Tage": replace(live, score_smoothing_days=5),
                              "C + Glättung 5 Tage, wöchentlich": replace(live, score_smoothing_days=5,
                                                                          backtest_rebalance_every=5)},
    }
    if name not in experiments:
        raise ValueError(f"Unbekanntes Experiment '{name}'. Möglich: {', '.join(experiments)}")
    return experiments[name]()


def default_variants(settings: Settings = SETTINGS) -> dict[str, Settings]:
    """
    Die Varianten, die der Backtest gleichzeitig vergleicht (alle mit dem
    Rhythmus aus `settings`).

    Variante 1 und 2 nutzen das alte Lernziel (reine Rendite), 3 bis 6 das neue
    (Rendite je Risiko). Die Wirkung einer einzelnen Grenze siehst du im
    Vergleich mit Variante 3, weil sich dort nur die Grenze unterscheidet.
    """
    sector = settings.max_per_sector or 4
    vol = settings.vol_exclude_top or settings.backtest_vol_exclude_top
    no_limits = replace(settings, max_per_sector=None, vol_exclude_top=None)
    all_limits = replace(settings, max_per_sector=sector, vol_exclude_top=vol)
    old, new = "return", "risk_adjusted"
    return {
        "1 Altes Ziel, ohne Grenzen": replace(no_limits, target=old),
        "2 Altes Ziel, alle Grenzen": replace(all_limits, target=old),
        "3 Neues Ziel, ohne Grenzen": replace(no_limits, target=new),
        "4 Neues Ziel + Branchengrenze": replace(no_limits, target=new, max_per_sector=sector),
        "5 Neues Ziel + Vola Grenze": replace(no_limits, target=new, vol_exclude_top=vol),
        "6 Neues Ziel, alle Grenzen": replace(all_limits, target=new),
    }


@dataclass
class _Book:
    """Buchhaltung einer Variante während des Backtests."""
    settings: Settings
    weights: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    returns: list = field(default_factory=list)
    turnovers: list = field(default_factory=list)


def _rank_corr(a: pd.Series, b: pd.Series) -> float:
    """Rangkorrelation (Spearman): 1 = gleiche Reihenfolge, 0 = kein Zusammenhang."""
    both = pd.concat([a, b], axis=1).dropna()
    if len(both) < 30:
        return np.nan
    return float(both.iloc[:, 0].rank().corr(both.iloc[:, 1].rank()))


def run_backtest(
    prices: PriceData,
    settings: Settings = SETTINGS,
    sectors: dict[str, str] | None = None,
    variants: dict[str, Settings] | None = None,
    membership: pd.DataFrame | None = None,
    fundamentals: dict[str, pd.DataFrame] | None = None,
) -> BacktestResult:
    """
    Rechnet eine oder mehrere Varianten gleichzeitig.

    Ohne `variants` wird nur `settings` unter dem Namen "ML Depot" gerechnet.
    Für jedes Lernziel (`target`) wird ein eigenes Modell trainiert, alle
    Varianten mit demselben Lernziel teilen sich dieses Modell. Horizont und
    Trainingsrhythmus kommen immer aus `settings`.

    Zusätzlich wird die Vorhersagequalität (IC) gemessen: Wie gut passt die
    Rangliste des Modells zur tatsächlichen Rendite der folgenden Wochen?

    membership: optional Tabelle (Tage x Aktien), True = Aktie war an diesem Tag
    im Index. Dann wird an jedem Tag nur unter den damaligen Mitgliedern
    trainiert, ausgewählt und verglichen.
    """
    variants = variants or {"ML Depot": settings}
    bench = settings.benchmark
    horizon = settings.horizon_days
    not_stocks = [bench] + list(SECTOR_ETFS)
    close = prices.close.drop(columns=not_stocks, errors="ignore")
    volume = prices.volume.drop(columns=not_stocks, errors="ignore")

    # Branchenzuordnung über die Branchen ETFs, nur wenn eine Variante sie braucht
    sector_table = None
    if any(v.feature_set == "sector" for v in variants.values()):
        etfs = [e for e in SECTOR_ETFS if e in prices.close.columns]
        if not etfs:
            raise ValueError("Für Branchenmerkmale fehlen die Kurse der Branchen ETFs.")
        sector_table = assign_sectors(close, prices.close[etfs])

    if any(v.feature_set == "fundamental" for v in variants.values()) and fundamentals is None:
        raise ValueError("Für den Merkmalssatz 'fundamental' fehlen die Fundamentaldaten.")
    X = build_features(close, volume, mask=membership, sectors=sector_table,
                       fundamentals=fundamentals if any(v.feature_set == "fundamental"
                                                        for v in variants.values()) else None)
    dates = X.index.get_level_values("date").unique().sort_values()
    date_level = X.index.get_level_values("date")

    # Modelle: eines je (Lernziel, Merkmalssatz, Horizont). Varianten teilen sich Modelle.
    # Eine Punktzahl ("score_key") kann aus mehreren Horizonten gemittelt und über
    # mehrere Tage geglättet sein.
    units = sorted({(v.target, v.feature_set, h) for v in variants.values() for h in _horizons(v)})
    y_all = {(t, h): build_target(close, h, t, mask=membership).reindex(X.index)
             for t, h in {(u[0], u[2]) for u in units}}
    score_keys = sorted({_score_key(v) for v in variants.values()})
    daily_ret = close.pct_change(fill_method=None)
    vol_63 = daily_ret.rolling(63).std()            # für die Gewichtung nach Risiko
    future_ret = close.shift(-horizon) / close - 1   # nur für die IC Messung, nie fürs Training

    start = settings.backtest_min_train_days
    max_h = max(u[2] for u in units)
    if len(dates) < start + max_h + 20:
        raise ValueError(
            f"Zu wenig Historie für den Backtest: {len(dates)} Tage mit Merkmalen, "
            f"benötigt mindestens {start + max_h + 20}."
        )

    books = {name: _Book(v) for name, v in variants.items()}
    boosters: dict = {}
    predictions: dict = {}  # (unit, Tag) -> Punktzahlen, gilt bis zum nächsten Training
    n_retrains = 0
    ic_rows = []
    # Vola Grenze für IC Messung und fairen Vergleich: aus den Varianten, sonst Standardwert
    vol_cut = next((v.vol_exclude_top for v in variants.values() if v.vol_exclude_top),
                   settings.backtest_vol_exclude_top)

    def predict(unit, day) -> pd.Series:
        if (unit, day) not in predictions:
            predictions[(unit, day)] = ml.predict(boosters[unit], X.xs(day, level="date"))
        return predictions[(unit, day)]

    def model_score(target, feature_set, hs, day) -> pd.Series:
        parts = [predict((target, feature_set, h), day) for h in hs]
        if len(parts) == 1:
            return parts[0]
        return pd.concat([p.rank(pct=True) for p in parts], axis=1).mean(axis=1)  # Ränge mitteln

    for i in range(start, len(dates) - 1):
        today, tomorrow = dates[i], dates[i + 1]
        step = i - start

        # 1. Modelle (neu) trainieren, nur mit Zielwerten, die heute schon bekannt sind
        if not boosters or step % settings.backtest_retrain_every == 0:
            predictions.clear()
            for unit in units:
                target, feature_set, h = unit
                y = y_all[(target, h)]
                sel = (date_level <= dates[i - h]) & y.notna().to_numpy()
                boosters[unit] = ml.train(X.loc[sel, feature_columns(feature_set)], y[sel])
            n_retrains += 1
            log.info("Backtest: Training %d am %s", n_retrains, today.date())
        else:
            for k in [k for k in predictions if k[1] < dates[max(i - 10, 0)]]:
                del predictions[k]  # alte Tage werden nicht mehr gebraucht

        X_today = X.xs(today, level="date")
        scores: dict = {}

        def today_scores(sk) -> pd.Series:
            if sk not in scores:
                target, feature_set, hs, smooth = sk
                if smooth <= 1:
                    scores[sk] = model_score(target, feature_set, hs, today)
                else:
                    # Glättung: Durchschnitt der Ränge der letzten `smooth` Handelstage
                    days = dates[max(i - smooth + 1, 0): i + 1]
                    ranks = [model_score(target, feature_set, hs, d).rank(pct=True) for d in days]
                    scores[sk] = pd.concat(ranks, axis=1).reindex(X_today.index).mean(axis=1)
            return scores[sk]

        # 2. Vorhersagequalität messen (alle 10 Handelstage, solange die Zukunft bekannt ist)
        if step % 10 == 0 and i + horizon < len(dates):
            for sk in score_keys:
                sc = today_scores(sk)
                fut = future_ret.loc[today].reindex(sc.index)
                row = {"date": today, "target": sk[0], "model": model_label(*sk, default_h=horizon),
                       "IC": _rank_corr(sc, fut)}
                if vol_cut:
                    calm = X_today["vol_63"] <= 1 - vol_cut
                    row["IC ruhigere Aktien"] = _rank_corr(sc[calm], fut[calm])
                ic_rows.append(row)

        r = daily_ret.loc[tomorrow]
        for book in books.values():
            s = book.settings
            # 3. Umschichten, wenn diese Variante an der Reihe ist
            cost = 0.0
            if step % s.backtest_rebalance_every == 0:
                sc = today_scores(_score_key(s))
                candidates = filter_candidates(X_today, close.loc[today], s.min_price, s.vol_exclude_top)
                chosen = select_portfolio(sc.loc[candidates.index], book.weights[book.weights > 0].index,
                                          s.top_n, s.keep_rank, sectors=sectors, max_per_sector=s.max_per_sector)
                new_weights = pd.Series(target_weights(chosen, s.max_weight, s.cash_buffer,
                                                       method=s.weighting, vol=vol_63.loc[today]), dtype=float)
                turnover = new_weights.sub(book.weights, fill_value=0).abs().sum()
                book.turnovers.append(turnover)
                cost = turnover * s.cost_bps / 10_000
                book.weights = new_weights

            # 4. Einen Tag Rendite verbuchen (Bargeld bringt 0 %)
            w = book.weights
            rr = r.reindex(w.index).fillna(0.0)
            book.returns.append((tomorrow, float((w * rr).sum()) - cost))
            grown = w * (1 + rr)
            book.weights = grown / (grown.sum() + (1 - w.sum()))

    result = pd.DataFrame({name: pd.Series(dict(b.returns)) for name, b in books.items()})
    if bench in prices.close.columns:
        result["SPY"] = prices.close[bench].pct_change(fill_method=None).reindex(result.index)
    if membership is not None:
        # Nur Aktien, die am Vortag im Index waren (so wie ein Indexfonds)
        member_yesterday = (membership.reindex(index=daily_ret.index, columns=daily_ret.columns)
                            .fillna(False).astype(bool).shift(1, fill_value=False))
        result["Alle gleich"] = daily_ret.where(member_yesterday).mean(axis=1).reindex(result.index)
    else:
        result["Alle gleich"] = daily_ret.mean(axis=1).reindex(result.index)
    if vol_cut:
        # Fairer Vergleich für Varianten mit Vola Grenze: gleiche Auswahl, aber ohne Modell
        calm = (X["vol_63"].unstack("symbol") <= 1 - vol_cut)
        calm_yesterday = calm.shift(1).reindex(daily_ret.index).fillna(False).astype(bool)
        label = f"Alle gleich, nur ruhigere {1 - vol_cut:.0%}"
        result[label] = daily_ret.where(calm_yesterday).mean(axis=1).reindex(result.index)
    turnover = {name: float(np.mean(b.turnovers)) if b.turnovers else 0.0 for name, b in books.items()}
    ic = pd.DataFrame(ic_rows) if ic_rows else None
    res = BacktestResult(result.fillna(0.0), turnover, n_retrains, variants, ic)
    if sector_table is not None and sectors:
        # Wie oft passt die ETF Zuordnung zur offiziellen Branche (am letzten Tag, nur heutige Mitglieder)?
        last = sector_table.iloc[-1].dropna().map(SECTOR_ETFS)
        known = [s for s in last.index if sectors.get(s) not in (None, "Unbekannt")]
        if known:
            hit = np.mean([last[s] == sectors[s] for s in known])
            res.sector_check = (f"Branchenzuordnung über ETFs stimmt bei {hit:.0%} von {len(known)} "
                                f"heutigen Mitgliedern mit der offiziellen Branche überein.")
    return res


def write_report(result: BacktestResult, settings: Settings = SETTINGS, name: str = "backtest") -> None:
    """Schreibt reports/<name>.md, <name>_equity.csv und <name>_summary.json."""
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    result.equity.to_csv(config.REPORT_DIR / f"{name}_equity.csv", float_format="%.5f")

    m = result.metrics()
    fmt = m.copy().astype(object)
    fmt.index.name = "Strategie"
    for col in m.columns:
        fmt[col] = m[col].map(lambda v: f"{v:.2f}" if col == "Sharpe Ratio" else f"{v:.1%}")
    # Umsatz pro Jahr: Umsatz je Umschichtung x Umschichtungen pro Jahr.
    # result.turnover zählt Käufe UND Verkäufe (für die Kosten richtig). Ein kompletter
    # Tausch des Depots ergäbe dort 200 %. Für die Anzeige halbieren wir, damit
    # 100 % = "Depot einmal komplett ausgetauscht" bedeutet.
    yearly_turnover = {name: result.turnover[name] / 2 * TRADING_DAYS / v.backtest_rebalance_every
                       for name, v in result.variants.items()}
    fmt["Umsatz p.a."] = [f"{yearly_turnover[n]:.0%}" if n in yearly_turnover else "" for n in fmt.index]

    variant_lines = "\n".join(
        f"* **{name}**: {model_label(*_score_key(v), default_h=settings.horizon_days)}, "
        f"{WEIGHTINGS[v.weighting]}, "
        f"Umschichtung alle {v.backtest_rebalance_every} Handelstage, "
        f"Branchengrenze: {v.max_per_sector or 'keine'}, "
        f"Vola Grenze: {f'oberste {v.vol_exclude_top:.0%} ausgeschlossen' if v.vol_exclude_top else 'keine'}"
        for name, v in result.variants.items()
    )

    ic_text = "_Keine Messung._"
    if result.ic is not None and len(result.ic):
        cols = [c for c in ["IC", "IC ruhigere Aktien"] if c in result.ic.columns]
        rows = {}
        for t, grp in result.ic.groupby("model"):
            row = {}
            for c in cols:
                vals = grp[c].dropna()
                row[f"Ø {c}"] = f"{vals.mean():+.3f}"
                row[f"{c} > 0"] = f"{(vals > 0).mean():.0%}"
            row["Messungen"] = len(grp)
            rows[t] = row
        ic_df = pd.DataFrame(rows).T
        ic_df.index.name = "Modell"
        ic_text = markdown_table(ic_df)

    years_sharpe = yearly_sharpe(result.returns)
    years_fmt = years_sharpe.map(lambda v: "" if pd.isna(v) else f"{v:.2f}")
    years_fmt.columns = [str(c) for c in years_fmt.columns]
    years_fmt.index.name = "Strategie"
    if "Alle gleich" in result.returns.columns:
        diff = years_sharpe.loc[list(result.variants)].sub(years_sharpe.loc["Alle gleich"], axis=1)
        beat = (diff > 0).sum(axis=1)
        years_fmt["besser als Alle gleich"] = [f"{beat[n]} von {diff.shape[1]}" if n in beat.index else ""
                                               for n in years_fmt.index]
    year_text = markdown_table(years_fmt)
    if result.ic is not None and len(result.ic):
        yic = yearly_ic(result.ic).map(lambda v: "" if pd.isna(v) else f"{v:+.3f}")
        yic.columns = [str(c) for c in yic.columns]
        yic.index.name = "Modell"
        year_text += "\n\n**IC je Jahr:**\n\n" + markdown_table(yic)

    start, end = result.returns.index[0].date(), result.returns.index[-1].date()
    holdout = (f"\n**Prüfzeitraum ab {settings.backtest_holdout_start} ist ausgeblendet** "
               f"(wird erst ganz am Ende einmal ausgewertet).  " if result.holdout_hidden else "")
    text = f"""# Backtest Ergebnis

Zeitraum: {start} bis {end}  
Aktien im Depot: {settings.top_n}, neues Training alle {settings.backtest_retrain_every} Handelstage
({result.n_retrains} Trainingstermine, je Lernziel ein Modell, das sich alle Varianten mit diesem Ziel teilen)  
Angenommene Kosten: {settings.cost_bps} Basispunkte je Umsatz  {holdout}

{markdown_table(fmt)}

**Varianten:**
{variant_lines}

## Stabilität: Sharpe Ratio je Jahr

Ein gutes Modell sollte nicht nur in einem einzigen Glücksjahr vorne liegen.

{year_text}

## Vorhersagequalität des Modells (IC)

{ic_text}

Der *IC* (Information Coefficient) misst alle 10 Handelstage, wie gut die Rangliste des Modells zur
tatsächlichen Rendite der folgenden {settings.horizon_days} Handelstage passt. Er hängt nicht von den Portfolioregeln ab.
* +1 = perfekte Vorhersage, 0 = reiner Zufall, negativ = eher falsch herum.
* Als grobe Faustregel gilt ein durchschnittlicher IC ab etwa +0,03 bis +0,05 bereits als brauchbar,
  wenn er über viele Messungen stabil positiv ist.
* *IC ruhigere Aktien* misst dasselbe nur unter den Aktien, die nach der Vola Grenze übrig bleiben.
  Hier zeigt sich, ob das Modell auch ohne die riskantesten Aktien etwas erkennt.

**So liest du das:**
* *Alle gleich* ist der wichtigste Vergleich. Liegt das ML Depot nicht klar darüber, bringt das Modell keinen echten Mehrwert.
* *Alle gleich, nur ruhigere ...* ist der faire Vergleich für Varianten mit Vola Grenze: gleiche Auswahl an Aktien, nur ohne Modell.
* *Sharpe Ratio* = Rendite im Verhältnis zur Schwankung. Höher ist besser. Das ist die fairste Zahl, um
  Varianten mit unterschiedlichem Risiko zu vergleichen.
* *Max. Verlust* = größter Rückgang vom Höchststand. So viel hättest du zwischenzeitlich aushalten müssen.
* *Umsatz p.a.* = wie oft das Depot pro Jahr rechnerisch komplett ausgetauscht wird (100 % = einmal).
* Die Wirkung einer Grenze siehst du im Vergleich mit Variante 2, weil sich nur die Grenze unterscheidet.

**Universum:** {result.universe_note}
{result.sector_check}

**Einschränkungen:** Handel zum Schlusskurs, keine Steuern. Aktien, die den Index verlassen haben,
haben keine Branche (zählen nicht zur Branchengrenze). Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
"""
    (config.REPORT_DIR / f"{name}.md").write_text(text, encoding="utf-8")
    (config.REPORT_DIR / f"{name}_summary.json").write_text(
        json.dumps(summary(result), indent=2, ensure_ascii=False), encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    from .universe import (historical_symbols, load_sp500_history, load_sp500_sectors,
                           load_sp500_tickers, membership_mask)

    parser = argparse.ArgumentParser(description="Backtest der ML Strategie")
    parser.add_argument("--provider", default="alpaca", choices=["alpaca", "yfinance"])
    parser.add_argument("--years", type=int, default=SETTINGS.backtest_years, help="Jahre an Kursdaten")
    parser.add_argument("--name", default="backtest", help="Dateiname des Berichts in reports/")
    parser.add_argument("--reveal-holdout", action="store_true",
                        help="Prüfzeitraum mit auswerten (nur einmal ganz am Ende!)")
    parser.add_argument("--universe", default="historical", choices=["historical", "current"],
                        help="historical = damalige Indexmitglieder (Standard), current = nur heutige")
    parser.add_argument("--only-current", action="store_true",
                        help="Nur die aktuelle Einstellung testen statt aller Varianten")
    parser.add_argument("--experiment", default="grenzen",
                        help="Welche Varianten verglichen werden (siehe experiment_variants)")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    variants = None if args.only_current else experiment_variants(args.experiment)
    needs_etfs = bool(variants) and any(v.feature_set == "sector" for v in variants.values())
    needs_fund = bool(variants) and any(v.feature_set == "fundamental" for v in variants.values())
    start = (today_ny() - pd.DateOffset(years=args.years)).tz_localize(None).normalize()
    membership, note = None, "Nur heutige Indexmitglieder (Survivorship Bias: Firmen, die herausgefallen sind, fehlen)"
    if args.universe == "historical":
        history = load_sp500_history()
        symbols = historical_symbols(history, since=start)
    else:
        symbols = load_sp500_tickers()
    extra = [SETTINGS.benchmark] + (list(SECTOR_ETFS) if needs_etfs else [])
    end = None if args.reveal_holdout else pd.Timestamp(SETTINGS.backtest_holdout_start)
    prices = load_prices(symbols + [e for e in extra if e not in symbols], start=start, end=end,
                         provider=args.provider)
    if args.universe == "historical":
        stocks = prices.close.drop(columns=extra, errors="ignore")
        full = membership_mask(stocks.index, history)
        membership = full.reindex(columns=stocks.columns, fill_value=False)
        # Abdeckung: Anteil der Mitgliedstage, an denen die Aktie auch einen Kurs hat
        has_price = stocks.notna().reindex(columns=full.columns, fill_value=False)
        coverage = (has_price & full).to_numpy().sum() / max(full.to_numpy().sum(), 1)
        missing = sorted(set(full.columns[full.any()]) - set(stocks.columns[stocks.notna().any()]))
        note = (f"Damalige Zusammensetzung des S&P 500 an jedem Tag ({len(symbols)} Aktien insgesamt, "
                f"{int((history['date'] >= start).sum())} Indexstände, Quelle: github.com/fja05680/sp500). "
                f"Kursabdeckung: {coverage:.1%} der Mitgliedstage. Ohne Kurse: {len(missing)} Aktien"
                + (f" (z.B. {', '.join(missing[:15])})" if missing else "") + ".")
        log.info(note)

    fund_features = None
    if needs_fund:
        from .fundamentals import coverage_mask, fundamental_features, load_fundamentals
        stocks = prices.close.drop(columns=extra, errors="ignore")
        fund = load_fundamentals(list(stocks.columns))
        # Börsenwert braucht unbereinigte Kurse (die Aktienanzahl in den Meldungen ist unbereinigt)
        raw = load_prices(list(stocks.columns), start=start, end=end, provider=args.provider, adjustment="raw")
        close_raw = raw.close.reindex(index=stocks.index, columns=stocks.columns)
        fund_features = fundamental_features(fund, close_raw)
        has_fund = coverage_mask(fund_features)
        base_mask = membership if membership is not None else pd.DataFrame(True, index=stocks.index,
                                                                            columns=stocks.columns)
        member_days = int(base_mask.to_numpy().sum())
        membership = base_mask & has_fund.reindex_like(base_mask).fillna(False)
        share = membership.to_numpy().sum() / max(member_days, 1)
        note += (f" Fairer Vergleich für Fundamentaldaten: beide Varianten nur auf Aktien mit Fundamentaldaten "
                 f"({share:.0%} der Mitgliedstage, {fund['symbol'].nunique()} Firmen mit Daten der SEC). "
                 "Firmen, die es nicht mehr gibt, fehlen dabei meist, das Gesamtergebnis ist also wieder "
                 "etwas geschönt. Aussagekräftig ist der Vergleich der Varianten untereinander.")
        log.info(note)

    result = run_backtest(prices, sectors=load_sp500_sectors(), variants=variants, membership=membership,
                          fundamentals=fund_features)
    result.universe_note = note
    result.holdout_hidden = not args.reveal_holdout
    write_report(result, name=args.name)
    print(result.metrics().round(3).to_string())
    if result.ic is not None and len(result.ic):
        print(result.ic.groupby("model")["IC"].agg(["mean", "count"]).round(4).to_string())


if __name__ == "__main__":
    main()
