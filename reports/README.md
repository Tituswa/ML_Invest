# Status des ML Trading Bots

_Letzter Lauf: 2026-12-14 14:36 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **95,827.56 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-4.16%**
* SPY im gleichen Zeitraum: **-3.13%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| STX | 5,029.08 | 5.2% | Information Technology |
| UDR | 4,842.58 | 5.1% | Real Estate |
| INVH | 4,839.74 | 5.1% | Real Estate |
| O | 4,829.13 | 5.0% | Real Estate |
| FRT | 4,788.88 | 5.0% | Real Estate |
| CMS | 4,776.22 | 5.0% | Utilities |
| HUM | 4,744.39 | 5.0% | Health Care |
| DUK | 4,732.67 | 4.9% | Utilities |
| CRWD | 4,688.80 | 4.9% | Information Technology |
| PSX | 4,677.33 | 4.9% | Energy |
| FE | 4,675.87 | 4.9% | Utilities |
| VLO | 4,641.15 | 4.8% | Energy |
| VEEV | 4,640.65 | 4.8% | Health Care |
| OKTA | 4,633.71 | 4.8% | Information Technology |
| CRL | 4,613.49 | 4.8% | Health Care |
| BE | 4,609.39 | 4.8% | Industrials |
| MPC | 4,598.22 | 4.8% | Energy |
| MRNA | 4,571.69 | 4.8% | Health Care |
| PPL | 4,518.73 | 4.7% | Utilities |
| HPQ | 4,375.67 | 4.6% | Information Technology |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
