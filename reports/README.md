# Status des ML Trading Bots

_Letzter Lauf: 2026-12-07 18:15 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **99,986.40 $**
* Davon Bargeld: 71,288.43 $
* Rendite seit Start (2026-12-04): **+0.00%**
* SPY im gleichen Zeitraum: **+0.00%**

## Hinweise zu diesem Lauf

* Modell neu trainiert mit 606,647 Zeilen.
* Umschichtung: 20 Orders, Zieldepot mit 20 Aktien.

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| MRNA | 4,897.27 | 4.9% | Health Care |
| OKTA | 4,895.48 | 4.9% | Information Technology |
| DUK | 4,084.56 | 4.1% | Utilities |
| STX | 3,566.17 | 3.6% | Information Technology |
| HUM | 3,436.08 | 3.4% | Health Care |
| VEEV | 2,814.70 | 2.8% | Health Care |
| O | 2,766.90 | 2.8% | Real Estate |
| MPC | 2,236.80 | 2.2% | Energy |

## Orders dieses Laufs

| Aktie | Richtung | Betrag ($) | Komplett | Status |
| --- | --- | --- | --- | --- |
| MRNA | Kauf | 4,900.00 |  | submitted |
| DUK | Kauf | 4,900.00 |  | submitted |
| HUM | Kauf | 4,900.00 |  | submitted |
| OKTA | Kauf | 4,900.00 |  | submitted |
| VEEV | Kauf | 4,900.00 |  | submitted |
| STX | Kauf | 4,900.00 |  | submitted |
| MPC | Kauf | 4,900.00 |  | submitted |
| O | Kauf | 4,900.00 |  | submitted |
| PSX | Kauf | 4,900.00 |  | submitted |
| PPL | Kauf | 4,900.00 |  | submitted |
| CRWD | Kauf | 4,900.00 |  | submitted |
| CMS | Kauf | 4,900.00 |  | submitted |
| HPQ | Kauf | 4,900.00 |  | submitted |
| CRL | Kauf | 4,900.00 |  | submitted |
| FE | Kauf | 4,900.00 |  | submitted |
| UDR | Kauf | 4,900.00 |  | submitted |
| INVH | Kauf | 4,900.00 |  | submitted |
| FRT | Kauf | 4,900.00 |  | submitted |
| VLO | Kauf | 4,900.00 |  | submitted |
| BE | Kauf | 4,900.00 |  | submitted |

## Top 10 laut Modell (letzte Umschichtung)

| Aktie | Punktzahl |
| --- | --- |
| MRNA | 0.5848 |
| DUK | 0.583 |
| HUM | 0.5792 |
| OKTA | 0.575 |
| VEEV | 0.5743 |
| STX | 0.5691 |
| MPC | 0.5687 |
| O | 0.5686 |
| PSX | 0.567 |
| PPL | 0.5665 |

## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
