# Backtest Ergebnis

Zeitraum: 2019-01-07 bis 2026-12-07  
Aktien im Depot: 20, neues Training alle 63 Handelstage
(32 Trainingstermine, je Lernziel ein Modell, das sich alle Varianten mit diesem Ziel teilen)  
Angenommene Kosten: 5.0 Basispunkte je Umsatz  

| Strategie | Gesamtrendite | Rendite p.a. | Volatilität p.a. | Sharpe Ratio | Max. Verlust (Drawdown) | Umsatz p.a. |
| --- | --- | --- | --- | --- | --- | --- |
| A Live Einstellung | 109.9% | 9.8% | 16.4% | 0.66 | -37.2% | 917% |
| B + Fundamentaldaten | 146.8% | 12.1% | 17.4% | 0.74 | -34.3% | 739% |
| SPY | 220.2% | 15.9% | 19.0% | 0.87 | -33.8% |  |
| Alle gleich | 195.9% | 14.7% | 20.1% | 0.78 | -39.9% |  |
| Alle gleich, nur ruhigere 80% | 173.9% | 13.6% | 18.1% | 0.79 | -37.4% |  |

**Varianten:**
* **A Live Einstellung**: Rendite je Risiko, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **B + Fundamentaldaten**: Rendite je Risiko, Kurs + Fundamentalmerkmale, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine

## Stabilität: Sharpe Ratio je Jahr

Ein gutes Modell sollte nicht nur in einem einzigen Glücksjahr vorne liegen.

| Strategie | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 | besser als Alle gleich |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A Live Einstellung | 2.09 | 0.41 | 1.65 | -0.31 | 0.60 | 1.71 | 0.42 | 0.74 | 2 von 8 |
| B + Fundamentaldaten | 2.34 | 0.68 | 1.98 | -0.47 | 0.80 | 1.11 | 0.74 | 0.82 | 2 von 8 |
| SPY | 2.32 | 0.69 | 2.01 | -0.71 | 1.86 | 1.83 | 0.94 | 0.52 |  |
| Alle gleich | 2.23 | 0.55 | 2.00 | -0.37 | 1.11 | 1.11 | 0.77 | 1.27 |  |
| Alle gleich, nur ruhigere 80% | 2.39 | 0.56 | 2.07 | -0.32 | 0.96 | 1.34 | 0.59 | 1.15 |  |

**IC je Jahr:**

| Modell | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Rendite je Risiko | -0.007 | -0.049 | +0.036 | +0.033 | -0.043 | -0.009 | -0.031 | +0.008 |
| Rendite je Risiko, Kurs + Fundamentalmerkmale | +0.058 | -0.009 | +0.019 | +0.003 | -0.012 | -0.002 | -0.048 | -0.006 |

## Vorhersagequalität des Modells (IC)

| Modell | Ø IC | IC > 0 | Ø IC ruhigere Aktien | IC ruhigere Aktien > 0 | Messungen |
| --- | --- | --- | --- | --- | --- |
| Rendite je Risiko | -0.008 | 50% | -0.003 | 46% | 198 |
| Rendite je Risiko, Kurs + Fundamentalmerkmale | +0.000 | 53% | +0.010 | 55% | 198 |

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

**Universum:** Damalige Zusammensetzung des S&P 500 an jedem Tag (747 Aktien insgesamt, 498 Indexstände, Quelle: github.com/fja05680/sp500). Kursabdeckung: 98.8% der Mitgliedstage. Ohne Kurse: 9 Aktien (z.B. BHGE, BK, BLL, CCE, FI, JEC, MMC, PKI, WLTW). Fairer Vergleich für Fundamentaldaten: beide Varianten nur auf Aktien mit Fundamentaldaten (80% der Mitgliedstage, 598 Firmen mit Daten der SEC). Firmen, die es nicht mehr gibt, fehlen dabei meist, das Gesamtergebnis ist also wieder etwas geschönt. Aussagekräftig ist der Vergleich der Varianten untereinander.


**Einschränkungen:** Handel zum Schlusskurs, keine Steuern. Aktien, die den Index verlassen haben,
haben keine Branche (zählen nicht zur Branchengrenze). Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
