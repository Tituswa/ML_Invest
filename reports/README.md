# Status des ML Trading Bots

_Letzter Lauf: 2026-12-22 19:29 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **99,417.81 $**
* Davon Bargeld: 1,991.47 $
* Rendite seit Start (2026-12-04): **-0.57%**
* SPY im gleichen Zeitraum: **+0.47%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| HPQ | 5,101.39 | 5.1% | Information Technology |
| MRNA | 5,033.90 | 5.1% | Health Care |
| PSX | 4,955.30 | 5.0% | Energy |
| O | 4,945.81 | 5.0% | Real Estate |
| VLO | 4,944.82 | 5.0% | Energy |
| OKTA | 4,934.84 | 5.0% | Information Technology |
| MPC | 4,928.61 | 5.0% | Energy |
| UDR | 4,908.23 | 4.9% | Real Estate |
| INVH | 4,889.97 | 4.9% | Real Estate |
| FRT | 4,878.24 | 4.9% | Real Estate |
| TGT | 4,855.04 | 4.9% | Consumer Staples |
| CRWD | 4,850.86 | 4.9% | Information Technology |
| BBY | 4,846.63 | 4.9% | Consumer Discretionary |
| PWR | 4,841.67 | 4.9% | Industrials |
| VEEV | 4,834.43 | 4.9% | Health Care |
| CRL | 4,834.38 | 4.9% | Health Care |
| BEN | 4,805.64 | 4.8% | Financials |
| RVTY | 4,799.58 | 4.8% | Health Care |
| STX | 4,737.14 | 4.8% | Information Technology |
| SN | 4,499.85 | 4.5% | Consumer Discretionary |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
