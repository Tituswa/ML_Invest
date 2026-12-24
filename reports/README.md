# Status des ML Trading Bots

_Letzter Lauf: 2026-12-24 17:50 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **101,249.75 $**
* Davon Bargeld: 1,991.47 $
* Rendite seit Start (2026-12-04): **+1.26%**
* SPY im gleichen Zeitraum: **+1.20%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| HPQ | 5,315.73 | 5.3% | Information Technology |
| MRNA | 5,181.54 | 5.1% | Health Care |
| UDR | 5,068.43 | 5.0% | Real Estate |
| INVH | 5,059.52 | 5.0% | Real Estate |
| OKTA | 5,052.22 | 5.0% | Information Technology |
| O | 5,029.41 | 5.0% | Real Estate |
| CRL | 5,000.07 | 4.9% | Health Care |
| PSX | 4,990.14 | 4.9% | Energy |
| CRWD | 4,966.33 | 4.9% | Information Technology |
| FRT | 4,945.49 | 4.9% | Real Estate |
| PWR | 4,945.20 | 4.9% | Industrials |
| VLO | 4,943.54 | 4.9% | Energy |
| MPC | 4,942.35 | 4.9% | Energy |
| VEEV | 4,912.97 | 4.9% | Health Care |
| BEN | 4,880.24 | 4.8% | Financials |
| STX | 4,858.38 | 4.8% | Information Technology |
| BBY | 4,857.69 | 4.8% | Consumer Discretionary |
| RVTY | 4,823.65 | 4.8% | Health Care |
| TGT | 4,807.69 | 4.7% | Consumer Staples |
| SN | 4,677.71 | 4.6% | Consumer Discretionary |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
