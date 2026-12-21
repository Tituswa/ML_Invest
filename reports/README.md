# Status des ML Trading Bots

_Letzter Lauf: 2026-12-21 15:52 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **99,350.40 $**
* Davon Bargeld: 1,992.11 $
* Rendite seit Start (2026-12-04): **-0.64%**
* SPY im gleichen Zeitraum: **-0.09%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Umschichtung: 25 Orders, Zieldepot mit 20 Aktien.
* Live IC: noch keine Messung (die erste ist ca. 20 Handelstage nach der ersten Rangliste möglich).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| STX | 4,873.36 | 4.9% | Information Technology |
| INVH | 4,871.08 | 4.9% | Real Estate |
| VLO | 4,870.81 | 4.9% | Energy |
| MPC | 4,870.32 | 4.9% | Energy |
| BEN | 4,869.36 | 4.9% | Financials |
| O | 4,869.35 | 4.9% | Real Estate |
| CRL | 4,869.34 | 4.9% | Health Care |
| HPQ | 4,869.33 | 4.9% | Information Technology |
| FRT | 4,869.27 | 4.9% | Real Estate |
| PSX | 4,869.26 | 4.9% | Energy |
| PWR | 4,868.73 | 4.9% | Industrials |
| BBY | 4,868.46 | 4.9% | Consumer Discretionary |
| VEEV | 4,867.82 | 4.9% | Health Care |
| CRWD | 4,867.15 | 4.9% | Information Technology |
| UDR | 4,866.87 | 4.9% | Real Estate |
| SN | 4,865.36 | 4.9% | Consumer Discretionary |
| MRNA | 4,865.13 | 4.9% | Health Care |
| RVTY | 4,862.66 | 4.9% | Health Care |
| TGT | 4,860.55 | 4.9% | Consumer Staples |
| OKTA | 4,860.03 | 4.9% | Information Technology |

## Orders dieses Laufs

| Aktie | Richtung | Betrag ($) | Komplett | Status |
| --- | --- | --- | --- | --- |
| BE | Verkauf | 5,231.78 | ja | filled |
| CMS | Verkauf | 4,702.85 | ja | filled |
| DUK | Verkauf | 4,653.84 | ja | filled |
| FE | Verkauf | 4,665.43 | ja | filled |
| HUM | Verkauf | 4,945.28 | ja | filled |
| PPL | Verkauf | 4,518.71 | ja | filled |
| CRWD | Verkauf | 164.22 |  | filled |
| VLO | Verkauf | 122.58 |  | filled |
| OKTA | Verkauf | 264.51 |  | filled |
| CRL | Verkauf | 82.21 |  | filled |
| STX | Verkauf | 944.12 |  | filled |
| RVTY | Kauf | 4,869.37 |  | filled |
| SN | Kauf | 4,869.37 |  | filled |
| BBY | Kauf | 4,869.37 |  | filled |
| PWR | Kauf | 4,869.37 |  | filled |
| BEN | Kauf | 4,869.37 |  | filled |
| TGT | Kauf | 4,869.37 |  | filled |
| MRNA | Kauf | 230.95 |  | filled |
| HPQ | Kauf | 174.38 |  | filled |
| FRT | Kauf | 156.01 |  | filled |
| O | Kauf | 148.98 |  | filled |
| VEEV | Kauf | 136.42 |  | filled |
| MPC | Kauf | 122.44 |  | filled |
| INVH | Kauf | 59.76 |  | filled |
| PSX | Kauf | 50.15 |  | filled |

## Top 10 laut Modell (letzte Umschichtung)

| Aktie | Punktzahl |
| --- | --- |
| CRWD | 0.6456 |
| MRNA | 0.5979 |
| RVTY | 0.5939 |
| FTNT | 0.5883 |
| SN | 0.579 |
| FFIV | 0.5745 |
| ILMN | 0.5687 |
| VEEV | 0.5675 |
| VLO | 0.5635 |
| ANET | 0.5607 |

## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
