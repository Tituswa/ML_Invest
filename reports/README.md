# Status des ML Trading Bots

_Letzter Lauf: 2026-12-31 18:55 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **100,744.78 $**
* Davon Bargeld: 1,991.47 $
* Rendite seit Start (2026-12-04): **+0.76%**
* SPY im gleichen Zeitraum: **+0.54%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| OKTA | 5,418.08 | 5.4% | Information Technology |
| PSX | 5,134.50 | 5.1% | Energy |
| CRWD | 5,129.27 | 5.1% | Information Technology |
| VLO | 5,114.83 | 5.1% | Energy |
| MPC | 5,109.73 | 5.1% | Energy |
| MRNA | 5,097.37 | 5.1% | Health Care |
| HPQ | 5,094.14 | 5.1% | Information Technology |
| VEEV | 4,952.48 | 4.9% | Health Care |
| CRL | 4,950.86 | 4.9% | Health Care |
| UDR | 4,923.33 | 4.9% | Real Estate |
| BBY | 4,896.59 | 4.9% | Consumer Discretionary |
| O | 4,874.39 | 4.8% | Real Estate |
| PWR | 4,860.74 | 4.8% | Industrials |
| FRT | 4,856.94 | 4.8% | Real Estate |
| INVH | 4,856.78 | 4.8% | Real Estate |
| STX | 4,789.67 | 4.8% | Information Technology |
| TGT | 4,739.04 | 4.7% | Consumer Staples |
| RVTY | 4,720.65 | 4.7% | Health Care |
| BEN | 4,688.29 | 4.7% | Financials |
| SN | 4,545.62 | 4.5% | Consumer Discretionary |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
