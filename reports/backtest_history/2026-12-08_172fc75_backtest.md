# Backtest Ergebnis

Zeitraum: 2019-01-07 bis 2025-12-31  
Aktien im Depot: 20, neues Training alle 63 Handelstage
(28 Trainingstermine, je Lernziel ein Modell, das sich alle Varianten mit diesem Ziel teilen)  
Angenommene Kosten: 5.0 Basispunkte je Umsatz  
**Prüfzeitraum ab 2026-01-01 ist ausgeblendet** (wird erst ganz am Ende einmal ausgewertet).  

| Strategie | Gesamtrendite | Rendite p.a. | Volatilität p.a. | Sharpe Ratio | Max. Verlust (Drawdown) | Umsatz p.a. |
| --- | --- | --- | --- | --- | --- | --- |
| A nur Kursmerkmale | 137.9% | 13.2% | 17.0% | 0.82 | -37.4% | 980% |
| B + Fundamentaldaten | 96.1% | 10.1% | 18.6% | 0.61 | -38.2% | 714% |
| SPY | 200.4% | 17.1% | 19.4% | 0.91 | -33.8% |  |
| Alle gleich | 152.9% | 14.2% | 20.8% | 0.74 | -39.6% |  |
| Alle gleich, nur ruhigere 80% | 139.1% | 13.3% | 18.7% | 0.76 | -37.2% |  |

**Varianten:**
* **A nur Kursmerkmale**: Rendite je Risiko, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **B + Fundamentaldaten**: Rendite je Risiko, Kurs + Fundamentalmerkmale, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine

## Stabilität: Sharpe Ratio je Jahr

Ein gutes Modell sollte nicht nur in einem einzigen Glücksjahr vorne liegen.

| Strategie | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | besser als Alle gleich |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A nur Kursmerkmale | 2.65 | 0.51 | 1.87 | -0.14 | 0.54 | 2.11 | 0.61 | 3 von 7 |
| B + Fundamentaldaten | 1.89 | 0.62 | 1.71 | -0.51 | 0.93 | 0.99 | 0.43 | 1 von 7 |
| SPY | 2.32 | 0.69 | 2.01 | -0.71 | 1.86 | 1.83 | 0.94 |  |
| Alle gleich | 2.23 | 0.55 | 2.01 | -0.40 | 1.13 | 1.09 | 0.74 |  |
| Alle gleich, nur ruhigere 80% | 2.39 | 0.56 | 2.07 | -0.36 | 0.99 | 1.33 | 0.56 |  |

**IC je Jahr:**

| Modell | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rendite je Risiko | -0.010 | -0.048 | +0.035 | +0.036 | -0.040 | -0.010 | -0.025 |
| Rendite je Risiko, Kurs + Fundamentalmerkmale | +0.050 | -0.011 | +0.019 | +0.005 | -0.013 | +0.010 | -0.036 |

## Vorhersagequalität des Modells (IC)

| Modell | Ø IC | IC > 0 | Ø IC ruhigere Aktien | IC ruhigere Aktien > 0 | Messungen |
| --- | --- | --- | --- | --- | --- |
| Rendite je Risiko | -0.009 | 49% | -0.001 | 49% | 174 |
| Rendite je Risiko, Kurs + Fundamentalmerkmale | +0.004 | 52% | +0.014 | 55% | 174 |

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

**Universum:** Damalige Zusammensetzung des S&P 500 an jedem Tag (747 Aktien insgesamt, 498 Indexstände, Quelle: github.com/fja05680/sp500). Kursabdeckung: 98.7% der Mitgliedstage. Ohne Kurse: 9 Aktien (z.B. BHGE, BK, BLL, CCE, FI, JEC, MMC, PKI, WLTW). Fairer Vergleich für Fundamentaldaten: beide Varianten nur auf Aktien mit Fundamentaldaten (83% der Mitgliedstage, 596 Firmen mit Daten der SEC). Firmen, die es nicht mehr gibt, fehlen dabei meist, das Gesamtergebnis ist also wieder etwas geschönt. Aussagekräftig ist der Vergleich der Varianten untereinander.


**Einschränkungen:** Handel zum Schlusskurs, keine Steuern. Aktien, die den Index verlassen haben,
haben keine Branche (zählen nicht zur Branchengrenze). Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
