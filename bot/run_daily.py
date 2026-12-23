"""
Der tägliche Lauf. Wird von GitHub Actions an jedem Börsentag gestartet.

Ablauf:
  1. Welcher Börsentag ist dran?
       Börse offen          -> heute
       Börse geschlossen    -> der letzte abgeschlossene Börsentag, falls er noch nicht
                               erledigt ist (GitHub startet geplante Läufe oft Stunden zu spät).
                               Gerechnet wird mit den Schlusskursen, die Orders werden zur
                               Eröffnung des nächsten Börsentags ausgeführt.
                               Ist er schon erledigt, passiert nichts.
  2. Modell zu alt (oder noch keins da)? -> Kurse der letzten Jahre laden und neu trainieren.
  3. Umschichtung fällig (alle 2 Wochen)?
       -> aktuelle Merkmale berechnen
       -> Modell bewertet alle Aktien
       -> optional: schwankungsstärkste Aktien aussortieren (vol_exclude_top)
       -> Zieldepot bestimmen (höchstens 4 Aktien je Branche)
       -> Kauf und Verkaufsorders an das Alpaca Papierdepot schicken
  4. Depotwert protokollieren, Bericht und Depot Momentaufnahme schreiben.

Starten:
  python -m bot.run_daily                    normaler Lauf
  python -m bot.run_daily --dry-run          nur anzeigen, was passieren würde
  python -m bot.run_daily --force-rebalance  sofort umschichten
  python -m bot.run_daily --force-retrain    sofort neu trainieren
"""

from __future__ import annotations

import argparse
import logging
from datetime import date
from typing import Callable

import pandas as pd

from . import model as ml
from .broker import AlpacaPaperBroker
from . import config, live_ic
from .config import SETTINGS, Settings
from .chart import write_performance_chart
from .data import PriceData, load_prices, today_ny
from .features import SECTOR_ETFS, assign_sectors, build_features, feature_columns, latest_features
from .portfolio import filter_candidates, plan_orders, select_portfolio, target_weights
from .report import append_trades, refresh_benchmark, update_equity_log, write_status_report
from .snapshot import save_snapshot
from .state import BotState, load_state, save_state
from .universe import load_sp500_sectors, load_sp500_tickers

log = logging.getLogger("bot")

PriceLoader = Callable[[list[str], pd.Timestamp], PriceData]

# Für die Merkmale braucht es gut ein Jahr Vorlauf (252 Handelstage).
FEATURE_LOOKBACK_DAYS = 450


def run(
    broker,
    price_loader: PriceLoader,
    universe: list[str],
    today: date,
    settings: Settings = SETTINGS,
    dry_run: bool = False,
    force_rebalance: bool = False,
    force_retrain: bool = False,
    sectors: dict[str, str] | None = None,
) -> dict:
    notes: list[str] = []
    state = load_state()
    bench = settings.benchmark

    # 1. Welcher Börsentag ist dran?
    catch_up = not broker.market_is_open()
    if catch_up:
        day = broker.last_closed_trading_day()
        if day is None or (state.last_run is not None and state.last_run >= day.isoformat()):
            if not dry_run:
                log.info("Börse ist geschlossen und der letzte Börsentag (%s) ist erledigt. Nichts zu tun.", day)
                return {"status": "market_closed"}
            notes.append("Probelauf bei geschlossener Börse.")
        else:
            log.info("Börse ist geschlossen: arbeite den Börsentag %s nach (Orders zur nächsten Eröffnung).", day)
            notes.append(f"Nachgeholter Lauf für den Börsentag {day.isoformat()} (Schlusskurse). "
                         "Orders werden zur Eröffnung des nächsten Börsentags ausgeführt.")
            today = day
    elif not dry_run and not force_rebalance and not force_retrain and state.last_run == today.isoformat():
        # Es gibt viele Startzeiten: Ist heute schon alles erledigt, passiert nichts weiter
        log.info("Heute (%s) ist schon alles erledigt. Nichts zu tun.", today)
        return {"status": "already_done"}
    ts_today = pd.Timestamp(today)

    if catch_up:
        # Nur Kurse bis zum nachgeholten Börsentag, nichts von einem angefangenen Folgetag
        raw_loader = price_loader

        def price_loader(symbols, start, **kwargs):  # noqa: F811
            p = raw_loader(symbols, start, **kwargs)
            keep = p.close.index <= ts_today
            return PriceData(p.close[keep], p.volume.reindex(p.close.index[keep]))

    account = broker.account()
    tradable = broker.tradable_symbols()
    symbols = sorted(set(universe) & tradable)
    log.info("Universum: %d Aktien (%d im Index, davon handelbar: %d)", len(symbols), len(universe), len(symbols))

    target_changed = config.MODEL_FILE.exists() and ml.saved_target() != settings.target
    if target_changed:
        notes.append(f"Lernziel geändert auf '{settings.target}', Modell wird neu trainiert.")
    wanted_features = feature_columns(settings.feature_set)
    if config.MODEL_FILE.exists() and not target_changed and ml.saved_features() not in (None, wanted_features):
        target_changed = True
        notes.append(f"Merkmalssatz geändert auf '{settings.feature_set}', Modell wird neu trainiert.")
    horizons = list(settings.ensemble_horizons) or [settings.horizon_days]
    saved_h = ml.saved_horizons() or [settings.horizon_days]
    if config.MODEL_FILE.exists() and not target_changed and saved_h != horizons:
        target_changed = True
        notes.append(f"Horizonte geändert auf {horizons}, Modelle werden neu trainiert.")
    # Branchen ETFs werden nur für die Branchenmerkmale gebraucht
    etfs = list(SECTOR_ETFS) if settings.feature_set == "sector" else []

    def fundamental_inputs(stocks: PriceData, start: pd.Timestamp):
        """Für feature_set="fundamental": rohe Fundamentalmerkmale und Maske (nur Aktien mit Daten)."""
        if settings.feature_set != "fundamental":
            return None, None
        from .fundamentals import coverage_mask, fundamental_features, load_fundamentals
        fund = load_fundamentals(list(stocks.close.columns))
        raw = price_loader(list(stocks.close.columns), start, adjustment="raw")
        close_raw = raw.close.reindex(index=stocks.close.index, columns=stocks.close.columns)
        feats = fundamental_features(fund, close_raw)
        return feats, coverage_mask(feats)

    def sector_table(p: PriceData, stocks: PriceData):
        if not etfs:
            return None
        available = [e for e in etfs if e in p.close.columns]
        return assign_sectors(stocks.close, p.close[available])
    need_retrain = force_retrain or not config.MODEL_FILE.exists() or target_changed or \
        BotState.days_since(state.last_train, today) >= settings.retrain_every_days
    need_rebalance = force_rebalance or need_retrain or \
        BotState.days_since(state.last_rebalance, today) >= settings.rebalance_every_days

    prices: PriceData | None = None

    # 2. Training
    if need_retrain:
        log.info("Trainiere Modell neu ...")
        prices = price_loader(symbols + [bench] + etfs, ts_today - pd.DateOffset(years=settings.history_years))
        stocks = prices.subset(symbols)
        sec = sector_table(prices, stocks)
        fund, fund_mask = fundamental_inputs(stocks, ts_today - pd.DateOffset(years=settings.history_years))
        for h in horizons:  # ein Modell je Horizont (normalerweise nur einer)
            X, y = ml.make_training_data(stocks.close, stocks.volume, h, settings.target, sectors=sec,
                                         fundamentals=fund, mask=fund_mask)
            booster = ml.train(X, y)
            dates = X.index.get_level_values("date")
            ml.save(booster, {"rows": int(len(X)), "target": settings.target, "feature_set": settings.feature_set,
                              "horizons": horizons, "data_from": str(dates.min().date()),
                              "data_to": str(dates.max().date()), "n_symbols": int(stocks.close.shape[1])},
                    model_file=ml.model_file_for(h, settings.horizon_days))
        state.last_train = today.isoformat()
        notes.append(f"Modell neu trainiert mit {len(X):,} Zeilen"
                     + (f" ({len(horizons)} Horizonte: {horizons})." if len(horizons) > 1 else "."))

    # 3. Umschichten
    results: list[dict] = []
    top_scores = None
    if need_rebalance:
        if prices is None:
            lookback = FEATURE_LOOKBACK_DAYS + (400 if etfs else 0)  # Branchenzuordnung braucht 1 Jahr mehr
            prices = price_loader(symbols + [bench] + etfs, ts_today - pd.Timedelta(days=lookback))
        stocks = prices.subset(symbols)
        boosters = {h: ml.load(ml.model_file_for(h, settings.horizon_days)) for h in horizons}

        fund, fund_mask = fundamental_inputs(stocks, stocks.close.index[0])
        features = build_features(stocks.close, stocks.volume, mask=fund_mask,
                                  sectors=sector_table(prices, stocks), fundamentals=fund)
        X_latest = latest_features(features)
        last_close = stocks.close.ffill().iloc[-1]
        X_latest = filter_candidates(X_latest, last_close, settings.min_price, settings.vol_exclude_top)
        all_scores = ml.combined_scores(boosters, features, settings.score_smoothing_days)
        scores = all_scores.reindex(X_latest.index).dropna().sort_values(ascending=False)
        top_scores = scores
        live_ic_note = None
        if not dry_run:
            try:  # nur Auswertung: darf den Handel nie stören
                live_ic.record_scores(today.isoformat(), all_scores)
                live_ic_note = live_ic.summary_text(live_ic.update_live_ic(stocks.close, settings.horizon_days))
            except Exception as exc:  # noqa: BLE001
                log.warning("Live IC konnte nicht berechnet werden: %s", exc)

        positions = broker.positions()
        chosen = select_portfolio(scores, positions.keys(), settings.top_n, settings.keep_rank,
                                  sectors=sectors, max_per_sector=settings.max_per_sector)
        vol_63 = stocks.close.pct_change(fill_method=None).iloc[-63:].std()
        weights = target_weights(chosen, settings.max_weight, settings.cash_buffer,
                                 method=settings.weighting, vol=vol_63)
        orders = plan_orders(weights, positions, account.equity, settings.min_trade_usd)

        log.info("Zieldepot: %s", ", ".join(chosen))
        if sectors:
            counts = pd.Series([sectors.get(s, "Unbekannt") for s in chosen]).value_counts()
            log.info("Branchen: %s", ", ".join(f"{k} {v}" for k, v in counts.items()))
        for order in orders:
            log.info("  %s", order)

        if dry_run:
            results = [{"symbol": o.symbol, "side": o.side, "notional": o.notional,
                        "close_all": o.close_all, "status": "probelauf", "detail": ""} for o in orders]
            notes.append("Probelauf: es wurden KEINE Orders gesendet.")
        else:
            results = broker.execute(orders, queued=catch_up)
            state.last_rebalance = today.isoformat()
        notes.append(f"Umschichtung: {len(orders)} Orders, Zieldepot mit {len(chosen)} Aktien.")
        if live_ic_note:
            notes.append(live_ic_note)
    else:
        notes.append(f"Keine Umschichtung fällig (Rhythmus: alle {settings.rebalance_every_days} Tage).")

    # 4. Protokoll und Bericht
    if prices is None or bench not in prices.close.columns:
        prices_bench = price_loader([bench], ts_today - pd.Timedelta(days=30))
    else:
        prices_bench = prices
    bench_series = prices_bench.close[bench].dropna()
    last_day = str(bench_series.index[-1].date())
    bench_close = float(bench_series.iloc[-1])

    account = broker.account()
    if state.start_equity is None:
        state.start_date, state.start_equity, state.start_benchmark = last_day, account.equity, bench_close

    if not dry_run:
        # Börse offen: last_equity = Wert zum letzten Schluss (passt zum letzten SPY Tageskurs).
        # Nach Börsenschluss: equity = Wert zum Schluss des nachgeholten Tages.
        equity_close = account.equity if catch_up else account.last_equity
        equity_log = update_equity_log(last_day, equity_close, bench_close)
        try:  # Lücken füllen (Tage ohne eigenen Lauf), mit den Werten aus dem Verlauf bei Alpaca
            filled = fill_equity_gaps(broker.equity_history(), bench_series, last_day, state.start_date)
            if filled is not None:
                equity_log = filled
        except Exception as exc:  # noqa: BLE001
            log.warning("Depotverlauf von Alpaca nicht abrufbar: %s", exc)
        try:  # SPY seit dem Start mit einheitlicher Dividendenanpassung (fairer Vergleich)
            if state.start_date:
                full = price_loader([bench], pd.Timestamp(state.start_date) - pd.Timedelta(days=5))
                bench_full = full.close[bench].dropna()
                refreshed = refresh_benchmark(bench_full)
                if refreshed is not None:
                    equity_log = refreshed
                start_ts = pd.Timestamp(state.start_date)
                if start_ts in bench_full.index:
                    state.start_benchmark = float(bench_full.loc[start_ts])
                bench_close = float(bench_full.iloc[-1])
        except Exception as exc:  # noqa: BLE001
            log.warning("SPY Vergleich konnte nicht aktualisiert werden: %s", exc)
        try:  # Diagramm ist nur Anzeige: Fehler dürfen den Lauf nicht stören
            write_performance_chart(equity_log, config.REPORT_DIR / "performance.svg")
        except Exception as exc:  # noqa: BLE001
            log.warning("Diagramm konnte nicht erstellt werden: %s", exc)
        append_trades(today.isoformat(), results)
        state.last_run = today.isoformat()
        save_state(state)

    write_status_report(state, account.equity, account.cash, broker.positions(), bench_close,
                        results, notes, top_scores, sectors)
    save_snapshot(broker, sectors)  # reports/depot.md und depot.json aktualisieren
    log.info("Fertig. Depotwert: %.2f $", account.equity)
    return {"status": "ok", "retrained": need_retrain, "rebalanced": need_rebalance,
            "orders": results, "equity": account.equity}


def fill_equity_gaps(history: dict, bench_series: pd.Series, last_day: str,
                     start_day: str | None) -> pd.DataFrame | None:
    """
    Trägt für jeden Börsentag (ab Start, bis last_day) den Depotwert zum Schluss aus dem
    Alpaca Verlauf ein. So fehlt im Protokoll kein Tag, auch wenn an dem Tag kein Lauf kam.
    """
    result = None
    for ts, spy in bench_series.items():
        day = ts.date()
        iso = day.isoformat()
        if iso > last_day or (start_day and iso <= start_day) or day not in history:
            continue
        result = update_equity_log(iso, history[day], float(spy))
    return result


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Täglicher Lauf des ML Trading Bots")
    parser.add_argument("--dry-run", action="store_true", help="Keine Orders senden, nichts speichern")
    parser.add_argument("--force-rebalance", action="store_true")
    parser.add_argument("--force-retrain", action="store_true")
    parser.add_argument("--provider", default="alpaca", choices=["alpaca", "yfinance"], help="Datenquelle")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    broker = AlpacaPaperBroker()

    def loader(symbols: list[str], start: pd.Timestamp, adjustment: str = "all") -> PriceData:
        return load_prices(symbols, start=start, provider=args.provider, adjustment=adjustment)

    run(broker, loader, load_sp500_tickers(), today_ny().date(),
        dry_run=args.dry_run, force_rebalance=args.force_rebalance, force_retrain=args.force_retrain,
        sectors=load_sp500_sectors())


if __name__ == "__main__":
    main()
