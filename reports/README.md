# Status des ML Trading Bots

_Letzter Lauf: 2026-12-28 17:58 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **100,884.97 $**
* Davon Bargeld: 1,991.47 $
* Rendite seit Start (2026-12-04): **+0.90%**
* SPY im gleichen Zeitraum: **+2.00%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| HPQ | 5,202.92 | 5.2% | Information Technology |
| UDR | 5,090.75 | 5.0% | Real Estate |
| O | 5,068.48 | 5.0% | Real Estate |
| INVH | 5,063.11 | 5.0% | Real Estate |
| OKTA | 5,024.14 | 5.0% | Information Technology |
| CRL | 5,013.48 | 5.0% | Health Care |
| PSX | 5,006.22 | 5.0% | Energy |
| FRT | 4,986.74 | 4.9% | Real Estate |
| VEEV | 4,968.63 | 4.9% | Health Care |
| BBY | 4,965.21 | 4.9% | Consumer Discretionary |
| PWR | 4,933.37 | 4.9% | Industrials |
| TGT | 4,926.17 | 4.9% | Consumer Staples |
| VLO | 4,924.46 | 4.9% | Energy |
| CRWD | 4,910.23 | 4.9% | Information Technology |
| MPC | 4,900.84 | 4.9% | Energy |
| BEN | 4,880.24 | 4.8% | Financials |
| STX | 4,825.46 | 4.8% | Information Technology |
| RVTY | 4,816.64 | 4.8% | Health Care |
| SN | 4,708.73 | 4.7% | Consumer Discretionary |
| MRNA | 4,678.15 | 4.6% | Health Care |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
