# Status des ML Trading Bots

_Letzter Lauf: 2026-12-29 18:10 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **102,032.94 $**
* Davon Bargeld: 1,991.47 $
* Rendite seit Start (2026-12-04): **+2.05%**
* SPY im gleichen Zeitraum: **+1.77%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| HPQ | 5,302.03 | 5.2% | Information Technology |
| OKTA | 5,279.97 | 5.2% | Information Technology |
| PSX | 5,154.14 | 5.1% | Energy |
| VLO | 5,099.48 | 5.0% | Energy |
| MRNA | 5,089.56 | 5.0% | Health Care |
| MPC | 5,064.04 | 5.0% | Energy |
| CRWD | 5,031.43 | 4.9% | Information Technology |
| UDR | 5,031.00 | 4.9% | Real Estate |
| O | 5,024.87 | 4.9% | Real Estate |
| CRL | 4,999.51 | 4.9% | Health Care |
| BBY | 4,973.63 | 4.9% | Consumer Discretionary |
| FRT | 4,954.91 | 4.9% | Real Estate |
| PWR | 4,951.44 | 4.9% | Industrials |
| VEEV | 4,944.15 | 4.8% | Health Care |
| INVH | 4,943.80 | 4.8% | Real Estate |
| TGT | 4,896.40 | 4.8% | Consumer Staples |
| STX | 4,881.01 | 4.8% | Information Technology |
| BEN | 4,869.36 | 4.8% | Financials |
| RVTY | 4,811.00 | 4.7% | Health Care |
| SN | 4,739.75 | 4.6% | Consumer Discretionary |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
