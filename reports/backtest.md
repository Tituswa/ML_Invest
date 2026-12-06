# Backtest Ergebnis

Zeitraum: 2021-12-08 bis 2026-12-04  
Aktien im Depot: 20, neues Training alle 63 Handelstage
(20 Trainingstermine, je Lernziel ein Modell, das sich alle Varianten mit diesem Ziel teilen)  
Angenommene Kosten: 5.0 Basispunkte je Umsatz

| Strategie | Gesamtrendite | Rendite p.a. | Volatilität p.a. | Sharpe Ratio | Max. Verlust (Drawdown) | Umsatz p.a. |
| --- | --- | --- | --- | --- | --- | --- |
| 1 Altes Ziel, ohne Grenzen | 198.5% | 24.6% | 33.6% | 0.82 | -37.1% | 1061% |
| 2 Altes Ziel, alle Grenzen | 46.4% | 8.0% | 18.0% | 0.52 | -18.6% | 1350% |
| 3 Neues Ziel, ohne Grenzen | 175.3% | 22.6% | 22.6% | 1.02 | -22.9% | 1142% |
| 4 Neues Ziel + Branchengrenze | 176.7% | 22.7% | 21.1% | 1.08 | -21.8% | 1200% |
| 5 Neues Ziel + Vola Grenze | 58.7% | 9.7% | 14.1% | 0.73 | -14.7% | 1096% |
| 6 Neues Ziel, alle Grenzen | 49.9% | 8.5% | 14.1% | 0.65 | -16.4% | 1172% |
| SPY | 66.2% | 10.8% | 17.5% | 0.67 | -24.5% |  |
| Alle gleich | 92.0% | 14.0% | 16.9% | 0.86 | -20.4% |  |
| Alle gleich, nur ruhigere 80% | 62.3% | 10.2% | 15.1% | 0.72 | -18.6% |  |

**Varianten:**
* **1 Altes Ziel, ohne Grenzen**: Lernziel: Rendite, Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: keine
* **2 Altes Ziel, alle Grenzen**: Lernziel: Rendite, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: oberste 20% ausgeschlossen
* **3 Neues Ziel, ohne Grenzen**: Lernziel: Rendite je Risiko, Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: keine
* **4 Neues Ziel + Branchengrenze**: Lernziel: Rendite je Risiko, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **5 Neues Ziel + Vola Grenze**: Lernziel: Rendite je Risiko, Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: oberste 20% ausgeschlossen
* **6 Neues Ziel, alle Grenzen**: Lernziel: Rendite je Risiko, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: oberste 20% ausgeschlossen

## Vorhersagequalität des Modells (IC)

| Lernziel | Ø IC | IC > 0 | Ø IC ruhigere Aktien | IC ruhigere Aktien > 0 | Messungen |
| --- | --- | --- | --- | --- | --- |
| Rendite | +0.009 | 47% | -0.001 | 44% | 124 |
| Rendite je Risiko | +0.005 | 49% | +0.003 | 49% | 124 |

Der *IC* (Information Coefficient) misst alle 10 Handelstage, wie gut die Rangliste des Modells zur
tatsächlichen Rendite der folgenden 20 Handelstage passt. Er hängt nicht von den Portfolioregeln ab.
* +1 = perfekte Vorhersage, 0 = reiner Zufall, negativ = eher falsch herum.
* Als grobe Faustregel gilt ein durchschnittlicher IC ab etwa +0,03 bis +0,05 bereits als brauchbar,
  wenn er über viele Messungen stabil positiv ist.
* *IC ruhigere Aktien* misst dasselbe nur unter den Aktien, die nach der Vola Grenze übrig bleiben.
  Hier zeigt sich, ob das Modell auch ohne die riskantesten Aktien etwas erkennt.

**So liest du das:**
* *Alle gleich* ist der wichtigste Vergleich. Liegt das ML Depot nicht klar darüber, bringt das Modell keinen echten Mehrwert.
* *Alle gleich, nur ruhigere ...* ist der faire Vergleich für Varianten mit Vola Grenze: gleiche Auswahl an Aktien, nur ohne Modell.
* *Sharpe Ratio* = Rendite im Verhältnis zur Schwankung. Höher ist besser. Das ist die fairste Zahl, um
  Varianten mit unterschiedlichem Risiko zu vergleichen.
* *Max. Verlust* = größter Rückgang vom Höchststand. So viel hättest du zwischenzeitlich aushalten müssen.
* *Umsatz p.a.* = wie oft das Depot pro Jahr rechnerisch komplett ausgetauscht wird (100 % = einmal).
* Die Wirkung einer Grenze siehst du im Vergleich mit Variante 2, weil sich nur die Grenze unterscheidet.

**Einschränkungen:** Survivorship Bias (nur heutige Indexmitglieder), Handel zum Schlusskurs,
keine Steuern. Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
