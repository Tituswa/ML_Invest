# Backtest Ergebnis

Zeitraum: 2021-12-08 bis 2026-12-04
Aktien im Depot: 20, Umschichtung alle 5 Handelstage,
neues Training alle 63 Handelstage (20 Trainings insgesamt)
Angenommene Kosten: 5.0 Basispunkte je Umsatz, durchschnittlicher Umsatz je Umschichtung: 60%

| Strategie | Gesamtrendite | Rendite p.a. | Volatilität p.a. | Sharpe Ratio | Max. Verlust (Drawdown) |
| --- | --- | --- | --- | --- | --- |
| ML Depot | 219.3% | 26.3% | 33.5% | 0.87 | -34.2% |
| SPY | 66.2% | 10.8% | 17.5% | 0.67 | -24.5% |
| Alle gleich | 92.0% | 14.0% | 16.9% | 0.86 | -20.4% |

**So liest du das:**
* *Alle gleich* ist der wichtigste Vergleich. Liegt das ML Depot nicht klar darüber, bringt das Modell keinen echten Mehrwert.
* *Sharpe Ratio* = Rendite im Verhältnis zur Schwankung. Höher ist besser.
* *Max. Verlust* = größter Rückgang vom Höchststand. So viel hättest du zwischenzeitlich aushalten müssen.

**Einschränkungen:** Survivorship Bias (nur heutige Indexmitglieder), Handel zum Schlusskurs,
keine Steuern. Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
