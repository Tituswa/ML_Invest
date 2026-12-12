# Status des ML Trading Bots

_Letzter Lauf: 2026-12-12 10:38 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **94,953.67 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-5.03%**
* SPY im gleichen Zeitraum: **-3.13%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Nachgeholter Lauf für den Börsentag 2026-12-11 (Schlusskurse). Orders werden zur Eröffnung des nächsten Börsentags ausgeführt.
* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| STX | 4,897.59 | 5.2% | Information Technology |
| INVH | 4,827.33 | 5.1% | Real Estate |
| UDR | 4,796.62 | 5.1% | Real Estate |
| O | 4,788.40 | 5.0% | Real Estate |
| FRT | 4,759.80 | 5.0% | Real Estate |
| CMS | 4,744.34 | 5.0% | Utilities |
| HUM | 4,731.39 | 5.0% | Health Care |
| DUK | 4,716.68 | 5.0% | Utilities |
| FE | 4,659.69 | 4.9% | Utilities |
| CRL | 4,617.87 | 4.9% | Health Care |
| PSX | 4,617.75 | 4.9% | Energy |
| VLO | 4,611.61 | 4.9% | Energy |
| VEEV | 4,603.77 | 4.8% | Health Care |
| CRWD | 4,580.13 | 4.8% | Information Technology |
| MPC | 4,568.13 | 4.8% | Energy |
| MRNA | 4,567.22 | 4.8% | Health Care |
| OKTA | 4,522.89 | 4.8% | Information Technology |
| PPL | 4,511.84 | 4.8% | Utilities |
| BE | 4,419.01 | 4.7% | Industrials |
| HPQ | 4,411.41 | 4.6% | Information Technology |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
