# Status des ML Trading Bots

_Letzter Lauf: 2026-12-17 15:14 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **98,469.19 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-1.52%**
* SPY im gleichen Zeitraum: **-4.39%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| STX | 5,924.99 | 6.0% | Information Technology |
| BE | 5,417.14 | 5.5% | Industrials |
| MRNA | 5,117.56 | 5.2% | Health Care |
| OKTA | 4,948.34 | 5.0% | Information Technology |
| HUM | 4,896.91 | 5.0% | Health Care |
| UDR | 4,872.78 | 4.9% | Real Estate |
| CRL | 4,847.98 | 4.9% | Health Care |
| INVH | 4,798.98 | 4.9% | Real Estate |
| CRWD | 4,791.92 | 4.9% | Information Technology |
| O | 4,741.16 | 4.8% | Real Estate |
| VLO | 4,720.15 | 4.8% | Energy |
| CMS | 4,708.68 | 4.8% | Utilities |
| FRT | 4,673.87 | 4.7% | Real Estate |
| PSX | 4,645.88 | 4.7% | Energy |
| FE | 4,635.16 | 4.7% | Utilities |
| DUK | 4,626.14 | 4.7% | Utilities |
| VEEV | 4,573.93 | 4.6% | Health Care |
| MPC | 4,570.89 | 4.6% | Energy |
| PPL | 4,484.54 | 4.6% | Utilities |
| HPQ | 4,472.01 | 4.5% | Information Technology |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
