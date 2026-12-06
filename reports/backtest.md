# Backtest Ergebnis

Zeitraum: 2021-12-08 bis 2026-12-04  
Aktien im Depot: 20, neues Training alle 63 Handelstage
(20 Trainings insgesamt, für alle Varianten dasselbe Modell)  
Angenommene Kosten: 5.0 Basispunkte je Umsatz

| Strategie | Gesamtrendite | Rendite p.a. | Volatilität p.a. | Sharpe Ratio | Max. Verlust (Drawdown) | Umsatz p.a. |
| --- | --- | --- | --- | --- | --- | --- |
| 1 Alt (wöchentlich, ohne Grenzen) | 219.3% | 26.3% | 33.5% | 0.87 | -34.2% | 1518% |
| 2 Alle 2 Wochen, ohne Grenzen | 198.5% | 24.6% | 33.6% | 0.82 | -37.1% | 1060% |
| 3 + Branchengrenze | 159.2% | 21.1% | 29.9% | 0.79 | -34.9% | 1148% |
| 4 + Vola Grenze | 47.4% | 8.1% | 18.1% | 0.52 | -19.2% | 1332% |
| 5 Neu (alles zusammen) | 46.4% | 8.0% | 18.0% | 0.52 | -18.6% | 1350% |
| SPY | 66.2% | 10.8% | 17.5% | 0.67 | -24.5% |  |
| Alle gleich | 92.0% | 14.0% | 16.9% | 0.86 | -20.4% |  |

**Varianten:**
* **1 Alt (wöchentlich, ohne Grenzen)**: Umschichtung alle 5 Handelstage, Branchengrenze: keine, Vola Grenze: keine
* **2 Alle 2 Wochen, ohne Grenzen**: Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: keine
* **3 + Branchengrenze**: Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **4 + Vola Grenze**: Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: oberste 20% ausgeschlossen
* **5 Neu (alles zusammen)**: Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: oberste 20% ausgeschlossen

**So liest du das:**
* *Alle gleich* ist der wichtigste Vergleich. Liegt das ML Depot nicht klar darüber, bringt das Modell keinen echten Mehrwert.
* *Sharpe Ratio* = Rendite im Verhältnis zur Schwankung. Höher ist besser. Das ist die fairste Zahl, um
  Varianten mit unterschiedlichem Risiko zu vergleichen.
* *Max. Verlust* = größter Rückgang vom Höchststand. So viel hättest du zwischenzeitlich aushalten müssen.
* *Umsatz p.a.* = wie oft das Depot pro Jahr rechnerisch komplett ausgetauscht wird (100 % = einmal).
* Die Wirkung einer Grenze siehst du im Vergleich mit Variante 2, weil sich nur die Grenze unterscheidet.

**Einschränkungen:** Survivorship Bias (nur heutige Indexmitglieder), Handel zum Schlusskurs,
keine Steuern. Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
