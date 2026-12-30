# Status des ML Trading Bots

_Letzter Lauf: 2026-12-30 15:22 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **102,829.28 $**
* Davon Bargeld: 1,991.47 $
* Rendite seit Start (2026-12-04): **+2.84%**
* SPY im gleichen Zeitraum: **+1.46%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| OKTA | 5,701.00 | 5.5% | Information Technology |
| CRWD | 5,336.54 | 5.2% | Information Technology |
| MRNA | 5,295.44 | 5.1% | Health Care |
| HPQ | 5,277.05 | 5.1% | Information Technology |
| PSX | 5,121.28 | 5.0% | Energy |
| MPC | 5,053.53 | 4.9% | Energy |
| VLO | 5,039.87 | 4.9% | Energy |
| CRL | 5,037.11 | 4.9% | Health Care |
| BBY | 5,017.27 | 4.9% | Consumer Discretionary |
| VEEV | 5,003.31 | 4.9% | Health Care |
| O | 4,998.32 | 4.9% | Real Estate |
| UDR | 4,992.27 | 4.9% | Real Estate |
| FRT | 4,954.91 | 4.8% | Real Estate |
| PWR | 4,948.52 | 4.8% | Industrials |
| INVH | 4,912.40 | 4.8% | Real Estate |
| STX | 4,895.34 | 4.8% | Information Technology |
| TGT | 4,890.02 | 4.8% | Consumer Staples |
| BEN | 4,828.17 | 4.7% | Financials |
| RVTY | 4,826.24 | 4.7% | Health Care |
| SN | 4,704.92 | 4.6% | Consumer Discretionary |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
