"""
Backtest: Wie hätte die Strategie in der Vergangenheit abgeschnitten?

Ablauf ("Walk Forward"): Wir laufen Tag für Tag durch die Geschichte und
tun so, als wäre das jeweils "heute":

  * Alle 63 Handelstage wird das Modell neu trainiert, aber NUR mit Daten,
    die an diesem Tag schon bekannt waren.
  * Alle 2 Wochen wird das Depot nach der Rangliste des Modells umgeschichtet.
  * Für jeden Umschichtungsumsatz werden Handelskosten abgezogen.

Es werden mehrere Varianten gleichzeitig gerechnet (alter Rhythmus, ohne
Grenzen, nur Branchengrenze, nur Vola Grenze, alles zusammen). So siehst du
in einem Lauf, welche Regel was bewirkt.

Verglichen wird außerdem mit:
  * SPY (S&P 500 ETF kaufen und liegen lassen)
  * "Alle gleich": alle Aktien des Universums mit gleichem Gewicht.
    Ist das ML Depot nicht besser als das, hat das Modell nichts gelernt.

Starten:  python -m bot.backtest --provider alpaca --years 8

Wichtige Einschränkungen (stehen auch im Bericht):
  * Survivorship Bias, siehe universe.py
  * Gehandelt wird im Backtest zum Schlusskurs des Signaltages. Live wird
    erst am nächsten Handelstag gekauft. Kleine Abweichungen sind normal.
  * Ein guter Backtest ist KEIN Beweis, dass es in Zukunft funktioniert.
"""

from __future__ import annotations

import argparse
import logging
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from . import model as ml
from . import config
from .config import SETTINGS, Settings
from .data import PriceData, load_prices, today_ny
from .features import FEATURE_COLUMNS, build_features, build_target
from .portfolio import filter_candidates, select_portfolio, target_weights
from .report import markdown_table

log = logging.getLogger(__name__)
TRADING_DAYS = 252


@dataclass
class BacktestResult:
    returns: pd.DataFrame          # tägliche Renditen, eine Spalte je Variante plus "SPY" und "Alle gleich"
    turnover: dict[str, float]     # durchschnittlicher Umsatz (Käufe + Verkäufe) pro Umschichtung je Variante
    n_retrains: int
    variants: dict[str, Settings]  # Einstellungen je Variante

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


def default_variants(settings: Settings = SETTINGS) -> dict[str, Settings]:
    """
    Die Varianten, die der Backtest gleichzeitig vergleicht.

    Variante 2 ist die Basis für den Vergleich der Grenzen: Sie unterscheidet
    sich von 3, 4 und 5 jeweils nur in den Grenzen, nicht im Rhythmus.
    """
    base = replace(settings, max_per_sector=None, vol_exclude_top=None)
    return {
        "1 Alt (wöchentlich, ohne Grenzen)": replace(base, backtest_rebalance_every=5),
        "2 Alle 2 Wochen, ohne Grenzen": base,
        "3 + Branchengrenze": replace(base, max_per_sector=settings.max_per_sector),
        "4 + Vola Grenze": replace(base, vol_exclude_top=settings.vol_exclude_top),
        "5 Neu (alles zusammen)": settings,
    }


@dataclass
class _Book:
    """Buchhaltung einer Variante während des Backtests."""
    settings: Settings
    weights: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    returns: list = field(default_factory=list)
    turnovers: list = field(default_factory=list)


def run_backtest(
    prices: PriceData,
    settings: Settings = SETTINGS,
    sectors: dict[str, str] | None = None,
    variants: dict[str, Settings] | None = None,
) -> BacktestResult:
    """
    Rechnet eine oder mehrere Varianten gleichzeitig.

    Ohne `variants` wird nur `settings` unter dem Namen "ML Depot" gerechnet.
    Modell, Training und Horizont kommen immer aus `settings`, nur die
    Portfolioregeln (Rhythmus, Grenzen, ...) unterscheiden sich je Variante.
    Dadurch muss das Modell nur einmal trainiert werden.
    """
    variants = variants or {"ML Depot": settings}
    bench = settings.benchmark
    close = prices.close.drop(columns=[bench], errors="ignore")
    volume = prices.volume.drop(columns=[bench], errors="ignore")

    X = build_features(close, volume)
    data = X.join(build_target(close, settings.horizon_days), how="left")
    dates = X.index.get_level_values("date").unique().sort_values()
    daily_ret = close.pct_change(fill_method=None)

    start = settings.backtest_min_train_days
    if len(dates) < start + settings.horizon_days + 20:
        raise ValueError(
            f"Zu wenig Historie für den Backtest: {len(dates)} Tage mit Merkmalen, "
            f"benötigt mindestens {start + settings.horizon_days + 20}."
        )

    date_level = data.index.get_level_values("date")
    books = {name: _Book(v) for name, v in variants.items()}
    booster = None
    n_retrains = 0

    for i in range(start, len(dates) - 1):
        today, tomorrow = dates[i], dates[i + 1]
        step = i - start

        # 1. Modell (neu) trainieren, nur mit Zielwerten, die heute schon bekannt sind
        if booster is None or step % settings.backtest_retrain_every == 0:
            cutoff = dates[i - settings.horizon_days]
            train_rows = data[date_level <= cutoff].dropna(subset=["target"])
            booster = ml.train(train_rows[FEATURE_COLUMNS], train_rows["target"])
            n_retrains += 1
            log.info("Backtest: Training %d am %s", n_retrains, today.date())

        X_today = None
        r = daily_ret.loc[tomorrow]
        for book in books.values():
            s = book.settings
            # 2. Umschichten, wenn diese Variante an der Reihe ist
            cost = 0.0
            if step % s.backtest_rebalance_every == 0:
                if X_today is None:  # nur einmal pro Tag berechnen, gilt für alle Varianten
                    X_today = X.xs(today, level="date")
                    scores_all = ml.predict(booster, X_today)
                candidates = filter_candidates(X_today, close.loc[today], s.min_price, s.vol_exclude_top)
                chosen = select_portfolio(scores_all.loc[candidates.index], book.weights[book.weights > 0].index,
                                          s.top_n, s.keep_rank, sectors=sectors, max_per_sector=s.max_per_sector)
                new_weights = pd.Series(target_weights(chosen, s.max_weight, s.cash_buffer))
                turnover = new_weights.sub(book.weights, fill_value=0).abs().sum()
                book.turnovers.append(turnover)
                cost = turnover * s.cost_bps / 10_000
                book.weights = new_weights

            # 3. Einen Tag Rendite verbuchen (Bargeld bringt 0 %)
            w = book.weights
            rr = r.reindex(w.index).fillna(0.0)
            book.returns.append((tomorrow, float((w * rr).sum()) - cost))
            grown = w * (1 + rr)
            book.weights = grown / (grown.sum() + (1 - w.sum()))

    result = pd.DataFrame({name: pd.Series(dict(b.returns)) for name, b in books.items()})
    if bench in prices.close.columns:
        result["SPY"] = prices.close[bench].pct_change(fill_method=None).reindex(result.index)
    result["Alle gleich"] = daily_ret.mean(axis=1).reindex(result.index)
    turnover = {name: float(np.mean(b.turnovers)) if b.turnovers else 0.0 for name, b in books.items()}
    return BacktestResult(result.fillna(0.0), turnover, n_retrains, variants)


def write_report(result: BacktestResult, settings: Settings = SETTINGS) -> None:
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    result.equity.to_csv(config.REPORT_DIR / "backtest_equity.csv", float_format="%.5f")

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
        f"* **{name}**: Umschichtung alle {v.backtest_rebalance_every} Handelstage, "
        f"Branchengrenze: {v.max_per_sector or 'keine'}, "
        f"Vola Grenze: {f'oberste {v.vol_exclude_top:.0%} ausgeschlossen' if v.vol_exclude_top else 'keine'}"
        for name, v in result.variants.items()
    )

    start, end = result.returns.index[0].date(), result.returns.index[-1].date()
    text = f"""# Backtest Ergebnis

Zeitraum: {start} bis {end}  
Aktien im Depot: {settings.top_n}, neues Training alle {settings.backtest_retrain_every} Handelstage
({result.n_retrains} Trainings insgesamt, für alle Varianten dasselbe Modell)  
Angenommene Kosten: {settings.cost_bps} Basispunkte je Umsatz

{markdown_table(fmt)}

**Varianten:**
{variant_lines}

**So liest du das:**
* *Alle gleich* ist der wichtigste Vergleich. Liegt das ML Depot nicht klar darüber, bringt das Modell keinen echten Mehrwert.
* *Sharpe Ratio* = Rendite im Verhältnis zur Schwankung. Höher ist besser. Das ist die fairste Zahl, um
  Varianten mit unterschiedlichem Risiko zu vergleichen.
* *Max. Verlust* = größter Rückgang vom Höchststand. So viel hättest du zwischenzeitlich aushalten müssen.
* *Umsatz p.a.* = wie oft das Depot pro Jahr rechnerisch komplett ausgetauscht wird (100 % = einmal).
* Die Wirkung einer Grenze siehst du im Vergleich mit Variante 2, weil sich nur die Grenze unterscheidet.

**Einschränkungen:** Survivorship Bias (nur heutige Indexmitglieder), Handel zum Schlusskurs,
keine Steuern. Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
"""
    (config.REPORT_DIR / "backtest.md").write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    from .universe import load_sp500_sectors, load_sp500_tickers

    parser = argparse.ArgumentParser(description="Backtest der ML Strategie")
    parser.add_argument("--provider", default="alpaca", choices=["alpaca", "yfinance"])
    parser.add_argument("--years", type=int, default=8, help="Jahre an Kursdaten")
    parser.add_argument("--only-current", action="store_true",
                        help="Nur die aktuelle Einstellung testen statt aller Varianten")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    symbols = load_sp500_tickers() + [SETTINGS.benchmark]
    start = today_ny() - pd.DateOffset(years=args.years)
    prices = load_prices(symbols, start=start, provider=args.provider)

    variants = None if args.only_current else default_variants()
    result = run_backtest(prices, sectors=load_sp500_sectors(), variants=variants)
    write_report(result)
    print(result.metrics().round(3).to_string())


if __name__ == "__main__":
    main()
