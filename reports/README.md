# Status des ML Trading Bots

_Letzter Lauf: 2026-12-16 06:01 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **94,482.32 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-5.50%**
* SPY im gleichen Zeitraum: **-5.43%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Nachgeholter Lauf für den Börsentag 2026-12-15 (Schlusskurse). Orders werden zur Eröffnung des nächsten Börsentags ausgeführt.
* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| STX | 5,055.80 | 5.4% | Information Technology |
| OKTA | 4,852.56 | 5.1% | Information Technology |
| UDR | 4,845.20 | 5.1% | Real Estate |
| INVH | 4,829.10 | 5.1% | Real Estate |
| HUM | 4,757.17 | 5.0% | Health Care |
| O | 4,756.64 | 5.0% | Real Estate |
| FRT | 4,702.95 | 5.0% | Real Estate |
| CMS | 4,696.34 | 5.0% | Utilities |
| DUK | 4,666.48 | 4.9% | Utilities |
| CRWD | 4,663.26 | 4.9% | Information Technology |
| VEEV | 4,641.70 | 4.9% | Health Care |
| BE | 4,591.31 | 4.9% | Industrials |
| FE | 4,586.62 | 4.9% | Utilities |
| CRL | 4,540.27 | 4.8% | Health Care |
| PSX | 4,491.38 | 4.8% | Energy |
| VLO | 4,484.55 | 4.7% | Energy |
| PPL | 4,447.15 | 4.7% | Utilities |
| MPC | 4,388.01 | 4.6% | Energy |
| MRNA | 4,259.13 | 4.5% | Health Care |
| HPQ | 4,226.50 | 4.5% | Information Technology |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
