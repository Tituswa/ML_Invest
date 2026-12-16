# Status des ML Trading Bots

_Letzter Lauf: 2026-12-16 17:26 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **95,371.97 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-4.62%**
* SPY im gleichen Zeitraum: **-5.43%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| STX | 5,264.42 | 5.5% | Information Technology |
| HUM | 4,950.18 | 5.2% | Health Care |
| UDR | 4,853.08 | 5.1% | Real Estate |
| INVH | 4,814.04 | 5.0% | Real Estate |
| O | 4,749.63 | 5.0% | Real Estate |
| OKTA | 4,747.30 | 5.0% | Information Technology |
| CRL | 4,734.62 | 5.0% | Health Care |
| BE | 4,706.34 | 4.9% | Industrials |
| FRT | 4,699.48 | 4.9% | Real Estate |
| CMS | 4,696.00 | 4.9% | Utilities |
| CRWD | 4,635.16 | 4.9% | Information Technology |
| FE | 4,633.59 | 4.9% | Utilities |
| DUK | 4,623.72 | 4.8% | Utilities |
| VLO | 4,608.14 | 4.8% | Energy |
| VEEV | 4,572.98 | 4.8% | Health Care |
| PSX | 4,569.90 | 4.8% | Energy |
| PPL | 4,489.13 | 4.7% | Utilities |
| MPC | 4,435.83 | 4.7% | Energy |
| HPQ | 4,354.69 | 4.6% | Information Technology |
| MRNA | 4,233.68 | 4.4% | Health Care |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
