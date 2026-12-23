# Status des ML Trading Bots

_Letzter Lauf: 2026-12-23 15:54 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **99,751.43 $**
* Davon Bargeld: 1,991.47 $
* Rendite seit Start (2026-12-04): **-0.24%**
* SPY im gleichen Zeitraum: **+0.09%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| HPQ | 5,107.84 | 5.1% | Information Technology |
| OKTA | 4,986.18 | 5.0% | Information Technology |
| O | 4,968.07 | 5.0% | Real Estate |
| UDR | 4,961.41 | 5.0% | Real Estate |
| PSX | 4,956.19 | 5.0% | Energy |
| INVH | 4,953.66 | 5.0% | Real Estate |
| VLO | 4,951.11 | 5.0% | Energy |
| MRNA | 4,940.30 | 5.0% | Health Care |
| MPC | 4,921.87 | 4.9% | Energy |
| CRWD | 4,912.91 | 4.9% | Information Technology |
| FRT | 4,887.88 | 4.9% | Real Estate |
| VEEV | 4,878.91 | 4.9% | Health Care |
| CRL | 4,851.55 | 4.9% | Health Care |
| TGT | 4,850.83 | 4.9% | Consumer Staples |
| BBY | 4,844.28 | 4.9% | Consumer Discretionary |
| PWR | 4,827.29 | 4.8% | Industrials |
| BEN | 4,808.75 | 4.8% | Financials |
| RVTY | 4,789.82 | 4.8% | Health Care |
| STX | 4,788.22 | 4.8% | Information Technology |
| SN | 4,573.79 | 4.6% | Consumer Discretionary |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
