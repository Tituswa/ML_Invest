"""
Backtest: Wie hätte die Strategie in der Vergangenheit abgeschnitten?

Ablauf ("Walk Forward"): Wir laufen Tag für Tag durch die Geschichte und
tun so, als wäre das jeweils "heute":

  * Alle 63 Handelstage wird das Modell neu trainiert, aber NUR mit Daten,
    die an diesem Tag schon bekannt waren.
  * Jede Woche wird das Depot nach der Rangliste des Modells umgeschichtet.
  * Für jeden Umschichtungsumsatz werden Handelskosten abgezogen.

Verglichen wird mit:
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
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import model as ml
from . import config
from .config import SETTINGS, Settings
from .data import PriceData, load_prices, today_ny
from .features import FEATURE_COLUMNS, build_features, build_target
from .portfolio import select_portfolio, target_weights
from .report import markdown_table

log = logging.getLogger(__name__)
TRADING_DAYS = 252


@dataclass
class BacktestResult:
    returns: pd.DataFrame   # tägliche Renditen: Spalten "ML Depot", "SPY", "Alle gleich"
    turnover: float         # durchschnittlicher Umsatz pro Umschichtung
    n_retrains: int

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


def run_backtest(prices: PriceData, settings: Settings = SETTINGS,
                 sectors: dict[str, str] | None = None) -> BacktestResult:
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
    weights = pd.Series(dtype=float)
    booster = None
    rows, turnovers, n_retrains = [], [], 0

    for i in range(start, len(dates) - 1):
        today, tomorrow = dates[i], dates[i + 1]
        step = i - start

        # 1. Modell (neu) trainieren, nur mit Zielwerten, die heute schon bekannt sind
        if booster is None or step % settings.backtest_retrain_every == 0:
            cutoff = dates[i - settings.horizon_days]
            train_rows = data[date_level <= cutoff].dropna(subset=["target"])
            booster = ml.train(train_rows[FEATURE_COLUMNS], train_rows["target"])
            n_retrains += 1

        # 2. Umschichten
        cost = 0.0
        if step % settings.backtest_rebalance_every == 0:
            X_today = X.xs(today, level="date")
            prices_today = close.loc[today, X_today.index]
            X_today = X_today[prices_today >= settings.min_price]
            scores = ml.predict(booster, X_today)
            chosen = select_portfolio(scores, weights[weights > 0].index, settings.top_n, settings.keep_rank,
                                      sectors=sectors, max_per_sector=settings.max_per_sector)
            new_weights = pd.Series(target_weights(chosen, settings.max_weight, settings.cash_buffer))
            turnover = new_weights.sub(weights, fill_value=0).abs().sum()
            turnovers.append(turnover)
            cost = turnover * settings.cost_bps / 10_000
            weights = new_weights

        # 3. Einen Tag Rendite verbuchen (Bargeld bringt 0 %)
        r = daily_ret.loc[tomorrow, weights.index].fillna(0.0)
        port_return = float((weights * r).sum()) - cost
        grown = weights * (1 + r)
        cash = 1 - weights.sum()
        weights = grown / (grown.sum() + cash)
        rows.append((tomorrow, port_return))

    strategy = pd.Series(dict(rows), name="ML Depot")
    result = pd.DataFrame({"ML Depot": strategy})
    if bench in prices.close.columns:
        result["SPY"] = prices.close[bench].pct_change(fill_method=None).reindex(strategy.index)
    result["Alle gleich"] = daily_ret.mean(axis=1).reindex(strategy.index)
    return BacktestResult(result.fillna(0.0), float(np.mean(turnovers)) if turnovers else 0.0, n_retrains)


def write_report(result: BacktestResult, settings: Settings = SETTINGS) -> None:
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    result.equity.to_csv(config.REPORT_DIR / "backtest_equity.csv", float_format="%.5f")

    m = result.metrics()
    fmt = m.copy().astype(object)
    fmt.index.name = "Strategie"
    for col in m.columns:
        fmt[col] = m[col].map(lambda v: f"{v:.2f}" if col == "Sharpe Ratio" else f"{v:.1%}")

    start, end = result.returns.index[0].date(), result.returns.index[-1].date()
    text = f"""# Backtest Ergebnis

Zeitraum: {start} bis {end}
Aktien im Depot: {settings.top_n} (höchstens {settings.max_per_sector or "beliebig viele"} je Branche), Umschichtung alle {settings.backtest_rebalance_every} Handelstage,
neues Training alle {settings.backtest_retrain_every} Handelstage ({result.n_retrains} Trainings insgesamt)
Angenommene Kosten: {settings.cost_bps} Basispunkte je Umsatz, durchschnittlicher Umsatz je Umschichtung: {result.turnover:.0%}

{markdown_table(fmt)}

**So liest du das:**
* *Alle gleich* ist der wichtigste Vergleich. Liegt das ML Depot nicht klar darüber, bringt das Modell keinen echten Mehrwert.
* *Sharpe Ratio* = Rendite im Verhältnis zur Schwankung. Höher ist besser.
* *Max. Verlust* = größter Rückgang vom Höchststand. So viel hättest du zwischenzeitlich aushalten müssen.

**Einschränkungen:** Survivorship Bias (nur heutige Indexmitglieder), Handel zum Schlusskurs,
keine Steuern. Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
"""
    (config.REPORT_DIR / "backtest.md").write_text(text, encoding="utf-8")


def main(argv: list[str] | None = None) -> None:
    from .universe import load_sp500_sectors, load_sp500_tickers

    parser = argparse.ArgumentParser(description="Backtest der ML Strategie")
    parser.add_argument("--provider", default="alpaca", choices=["alpaca", "yfinance"])
    parser.add_argument("--years", type=int, default=8, help="Jahre an Kursdaten")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    symbols = load_sp500_tickers() + [SETTINGS.benchmark]
    start = today_ny() - pd.DateOffset(years=args.years)
    prices = load_prices(symbols, start=start, provider=args.provider)

    result = run_backtest(prices, sectors=load_sp500_sectors())
    write_report(result)
    print(result.metrics().round(3).to_string())


if __name__ == "__main__":
    main()
