# Status des ML Trading Bots

_Letzter Lauf: 2026-12-18 18:13 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **99,528.57 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-0.46%**
* SPY im gleichen Zeitraum: **-1.55%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| STX | 5,830.31 | 5.9% | Information Technology |
| BE | 5,312.91 | 5.3% | Industrials |
| OKTA | 5,152.16 | 5.2% | Information Technology |
| CRWD | 5,048.24 | 5.1% | Information Technology |
| VLO | 4,937.03 | 5.0% | Energy |
| UDR | 4,917.42 | 4.9% | Real Estate |
| HUM | 4,909.63 | 4.9% | Health Care |
| CRL | 4,869.32 | 4.9% | Health Care |
| INVH | 4,840.62 | 4.9% | Real Estate |
| PSX | 4,805.75 | 4.8% | Energy |
| MRNA | 4,786.74 | 4.8% | Health Care |
| O | 4,770.08 | 4.8% | Real Estate |
| FRT | 4,745.26 | 4.8% | Real Estate |
| MPC | 4,733.67 | 4.8% | Energy |
| CMS | 4,725.14 | 4.7% | Utilities |
| VEEV | 4,685.54 | 4.7% | Health Care |
| DUK | 4,670.20 | 4.7% | Utilities |
| FE | 4,656.56 | 4.7% | Utilities |
| HPQ | 4,616.52 | 4.6% | Information Technology |
| PPL | 4,515.29 | 4.5% | Utilities |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
