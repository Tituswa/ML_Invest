# Status des ML Trading Bots

_Letzter Lauf: 2026-12-08 16:01 UTC_ (Alpaca **Papierdepot**, kein echtes Geld)

## Überblick

* Depotwert: **99,165.46 $**
* Davon Bargeld: 2,000.19 $
* Rendite seit Start (2026-12-04): **-0.82%**
* SPY im gleichen Zeitraum: **-0.95%**

![Depotwert gegen SPY, beide starten bei 100](performance.svg)

## Hinweise zu diesem Lauf

* Keine Umschichtung fällig (Rhythmus: alle 14 Tage).

## Aktuelle Positionen

| Aktie | Wert ($) | Anteil | Branche |
| --- | --- | --- | --- |
| OKTA | 5,313.18 | 5.4% | Information Technology |
| CRWD | 5,188.18 | 5.2% | Information Technology |
| CMS | 4,873.25 | 4.9% | Utilities |
| FE | 4,871.06 | 4.9% | Utilities |
| DUK | 4,869.87 | 4.9% | Utilities |
| INVH | 4,865.43 | 4.9% | Real Estate |
| MRNA | 4,861.47 | 4.9% | Health Care |
| PPL | 4,854.57 | 4.9% | Utilities |
| FRT | 4,852.03 | 4.9% | Real Estate |
| O | 4,847.98 | 4.9% | Real Estate |
| UDR | 4,832.73 | 4.9% | Real Estate |
| HPQ | 4,821.63 | 4.9% | Information Technology |
| PSX | 4,818.93 | 4.9% | Energy |
| CRL | 4,811.79 | 4.9% | Health Care |
| VEEV | 4,802.99 | 4.8% | Health Care |
| STX | 4,798.59 | 4.8% | Information Technology |
| VLO | 4,766.69 | 4.8% | Energy |
| MPC | 4,756.20 | 4.8% | Energy |
| HUM | 4,741.03 | 4.8% | Health Care |
| BE | 4,617.68 | 4.7% | Industrials |

## Orders dieses Laufs

_Heute keine Orders._


## Modell

* Trainiert am: 2026-12-07T18:15:05+00:00
* Lernziel: risk_adjusted
* Trainingszeilen: 606,647
* Wichtigste Merkmale: vol_63 (15%), mom_12_1 (14%), ret_63 (13%), drawdown_252 (10%), ret_126 (9%)

Verlauf des Depotwerts: [equity_log.csv](equity_log.csv) · Alle Orders: [trade_log.csv](trade_log.csv) · Backtest: [backtest.md](backtest.md)
