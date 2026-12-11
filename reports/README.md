# Status des ML Trading Bots

_Letzter Lauf: 2026-12-11 07:45 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **95,935.65 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-4.05%**
* SPY im gleichen Zeitraum: **-3.38%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Nachgeholter Lauf für den Börsentag 2026-12-10 (Schlusskurse). Orders werden zur Eröffnung des nächsten Börsentags ausgeführt.
* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| HUM | 4,850.94 | 5.1% | Health Care |
| CMS | 4,820.45 | 5.0% | Utilities |
| PSX | 4,818.74 | 5.0% | Energy |
| DUK | 4,796.62 | 5.0% | Utilities |
| FRT | 4,785.84 | 5.0% | Real Estate |
| O | 4,783.52 | 5.0% | Real Estate |
| INVH | 4,783.03 | 5.0% | Real Estate |
| UDR | 4,774.30 | 5.0% | Real Estate |
| STX | 4,765.52 | 5.0% | Information Technology |
| VLO | 4,763.36 | 5.0% | Energy |
| FE | 4,756.76 | 5.0% | Utilities |
| MPC | 4,666.66 | 4.9% | Energy |
| VEEV | 4,662.58 | 4.9% | Health Care |
| PPL | 4,641.23 | 4.8% | Utilities |
| CRL | 4,631.16 | 4.8% | Health Care |
| MRNA | 4,597.14 | 4.8% | Health Care |
| CRWD | 4,590.62 | 4.8% | Information Technology |
| HPQ | 4,577.67 | 4.8% | Information Technology |
| OKTA | 4,455.34 | 4.6% | Information Technology |
| BE | 4,413.98 | 4.6% | Industrials |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
