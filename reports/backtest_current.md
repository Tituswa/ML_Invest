# Backtest Ergebnis

Zeitraum: 2019-01-07 bis 2025-12-31  
Aktien im Depot: 20, neues Training alle 63 Handelstage
(28 Trainingstermine, je Lernziel ein Modell, das sich alle Varianten mit diesem Ziel teilen)  
Angenommene Kosten: 5.0 Basispunkte je Umsatz  
**Prüfzeitraum ab 2026-01-01 ist ausgeblendet** (wird erst ganz am Ende einmal ausgewertet).  

| Strategie | Gesamtrendite | Rendite p.a. | Volatilität p.a. | Sharpe Ratio | Max. Verlust (Drawdown) | Umsatz p.a. |
| --- | --- | --- | --- | --- | --- | --- |
| 1 Altes Ziel, ohne Grenzen | 419.9% | 26.7% | 33.2% | 0.88 | -57.0% | 1056% |
| 2 Altes Ziel, alle Grenzen | 199.7% | 17.0% | 21.5% | 0.84 | -36.6% | 1468% |
| 3 Neues Ziel, ohne Grenzen | 193.8% | 16.7% | 17.5% | 0.97 | -33.3% | 1014% |
| 4 Neues Ziel + Branchengrenze | 235.6% | 19.0% | 17.5% | 1.08 | -34.2% | 1073% |
| 5 Neues Ziel + Vola Grenze | 135.5% | 13.1% | 16.5% | 0.83 | -33.3% | 974% |
| 6 Neues Ziel, alle Grenzen | 151.8% | 14.2% | 16.6% | 0.88 | -34.2% | 1034% |
| SPY | 200.4% | 17.1% | 19.4% | 0.91 | -33.8% |  |
| Alle gleich | 245.9% | 19.5% | 20.8% | 0.96 | -38.2% |  |
| Alle gleich, nur ruhigere 80% | 175.8% | 15.7% | 18.8% | 0.87 | -36.4% |  |

**Varianten:**
* **1 Altes Ziel, ohne Grenzen**: Lernziel: Rendite, Merkmale: Kursmerkmale, Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: keine
* **2 Altes Ziel, alle Grenzen**: Lernziel: Rendite, Merkmale: Kursmerkmale, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: oberste 20% ausgeschlossen
* **3 Neues Ziel, ohne Grenzen**: Lernziel: Rendite je Risiko, Merkmale: Kursmerkmale, Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: keine
* **4 Neues Ziel + Branchengrenze**: Lernziel: Rendite je Risiko, Merkmale: Kursmerkmale, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **5 Neues Ziel + Vola Grenze**: Lernziel: Rendite je Risiko, Merkmale: Kursmerkmale, Umschichtung alle 10 Handelstage, Branchengrenze: keine, Vola Grenze: oberste 20% ausgeschlossen
* **6 Neues Ziel, alle Grenzen**: Lernziel: Rendite je Risiko, Merkmale: Kursmerkmale, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: oberste 20% ausgeschlossen

## Stabilität: Sharpe Ratio je Jahr

Ein gutes Modell sollte nicht nur in einem einzigen Glücksjahr vorne liegen.

| Strategie | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | besser als Alle gleich |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Altes Ziel, ohne Grenzen | 1.44 | 0.70 | 1.33 | -0.52 | 1.63 | 1.27 | 1.59 | 2 von 7 |
| 2 Altes Ziel, alle Grenzen | 1.73 | 0.58 | 1.85 | -0.30 | 0.79 | 1.58 | 1.24 | 2 von 7 |
| 3 Neues Ziel, ohne Grenzen | 1.60 | 0.80 | 1.91 | 0.24 | 1.07 | 1.38 | 1.12 | 3 von 7 |
| 4 Neues Ziel + Branchengrenze | 1.86 | 0.80 | 1.87 | 0.02 | 1.75 | 1.30 | 1.61 | 4 von 7 |
| 5 Neues Ziel + Vola Grenze | 1.89 | 0.51 | 1.70 | 0.14 | 0.78 | 2.06 | 0.62 | 2 von 7 |
| 6 Neues Ziel, alle Grenzen | 2.18 | 0.52 | 1.75 | -0.06 | 1.17 | 1.92 | 0.93 | 2 von 7 |
| SPY | 2.32 | 0.69 | 2.01 | -0.71 | 1.86 | 1.83 | 0.94 |  |
| Alle gleich | 2.46 | 0.75 | 2.17 | -0.33 | 1.55 | 1.66 | 0.98 |  |
| Alle gleich, nur ruhigere 80% | 2.57 | 0.63 | 2.17 | -0.29 | 1.22 | 1.59 | 0.66 |  |

**IC je Jahr:**

| Modell | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rendite | -0.010 | -0.019 | +0.025 | -0.008 | +0.003 | +0.005 | +0.043 |
| Rendite je Risiko | -0.026 | -0.058 | +0.015 | +0.028 | -0.042 | -0.032 | -0.013 |

## Vorhersagequalität des Modells (IC)

| Modell | Ø IC | IC > 0 | Ø IC ruhigere Aktien | IC ruhigere Aktien > 0 | Messungen |
| --- | --- | --- | --- | --- | --- |
| Rendite | +0.005 | 49% | +0.003 | 48% | 174 |
| Rendite je Risiko | -0.018 | 42% | -0.008 | 47% | 174 |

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

**Universum:** Nur heutige Indexmitglieder (Survivorship Bias: Firmen, die herausgefallen sind, fehlen)


**Einschränkungen:** Handel zum Schlusskurs, keine Steuern. Aktien, die den Index verlassen haben,
haben keine Branche (zählen nicht zur Branchengrenze). Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
