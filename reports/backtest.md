# Backtest Ergebnis

Zeitraum: 2019-01-07 bis 2025-12-31  
Aktien im Depot: 20, neues Training alle 63 Handelstage
(28 Trainingstermine, je Lernziel ein Modell, das sich alle Varianten mit diesem Ziel teilen)  
Angenommene Kosten: 5.0 Basispunkte je Umsatz  
**Prüfzeitraum ab 2026-01-01 ist ausgeblendet** (wird erst ganz am Ende einmal ausgewertet).  

| Strategie | Gesamtrendite | Rendite p.a. | Volatilität p.a. | Sharpe Ratio | Max. Verlust (Drawdown) | Umsatz p.a. |
| --- | --- | --- | --- | --- | --- | --- |
| A Live Einstellung | 113.1% | 11.5% | 16.4% | 0.74 | -36.0% | 944% |
| B + Branchenmerkmale | 91.2% | 9.7% | 16.9% | 0.64 | -34.1% | 1087% |
| C + Horizonte 5/20/60 | 90.2% | 9.7% | 16.2% | 0.65 | -37.6% | 853% |
| D + Gewichtung nach Risiko | 113.7% | 11.5% | 16.1% | 0.76 | -35.8% | 941% |
| E + Glättung 5 Tage | 78.9% | 8.7% | 16.7% | 0.58 | -39.7% | 892% |
| F + Glättung 5 Tage, wöchentlich | 71.5% | 8.0% | 16.9% | 0.54 | -40.0% | 1121% |
| SPY | 200.4% | 17.1% | 19.4% | 0.91 | -33.8% |  |
| Alle gleich | 145.5% | 13.7% | 20.9% | 0.72 | -40.1% |  |
| Alle gleich, nur ruhigere 80% | 131.8% | 12.8% | 18.8% | 0.74 | -37.5% |  |

**Varianten:**
* **A Live Einstellung**: Rendite je Risiko, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **B + Branchenmerkmale**: Rendite je Risiko, Kurs + Branchenmerkmale, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **C + Horizonte 5/20/60**: Rendite je Risiko, Horizonte 5/20/60, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **D + Gewichtung nach Risiko**: Rendite je Risiko, nach Risiko gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **E + Glättung 5 Tage**: Rendite je Risiko, geglättet 5 Tage, gleich gewichtet, Umschichtung alle 10 Handelstage, Branchengrenze: 4, Vola Grenze: keine
* **F + Glättung 5 Tage, wöchentlich**: Rendite je Risiko, geglättet 5 Tage, gleich gewichtet, Umschichtung alle 5 Handelstage, Branchengrenze: 4, Vola Grenze: keine

## Stabilität: Sharpe Ratio je Jahr

Ein gutes Modell sollte nicht nur in einem einzigen Glücksjahr vorne liegen.

| Strategie | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | besser als Alle gleich |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A Live Einstellung | 2.04 | 0.43 | 1.89 | 0.04 | 0.46 | 1.80 | 0.60 | 2 von 7 |
| B + Branchenmerkmale | 2.02 | 0.38 | 1.58 | -0.22 | 0.51 | 1.62 | 0.38 | 2 von 7 |
| C + Horizonte 5/20/60 | 2.21 | 0.16 | 2.00 | -0.23 | 0.71 | 1.71 | 0.42 | 4 von 7 |
| D + Gewichtung nach Risiko | 1.84 | 0.39 | 1.91 | 0.10 | 0.77 | 1.75 | 0.62 | 2 von 7 |
| E + Glättung 5 Tage | 2.18 | 0.16 | 1.74 | 0.11 | 0.16 | 1.41 | 0.40 | 3 von 7 |
| F + Glättung 5 Tage, wöchentlich | 1.89 | 0.07 | 1.82 | -0.08 | 0.02 | 1.58 | 0.64 | 2 von 7 |
| SPY | 2.32 | 0.69 | 2.01 | -0.71 | 1.86 | 1.83 | 0.94 |  |
| Alle gleich | 2.09 | 0.53 | 1.98 | -0.37 | 1.01 | 1.09 | 0.75 |  |
| Alle gleich, nur ruhigere 80% | 2.26 | 0.52 | 2.06 | -0.37 | 0.97 | 1.35 | 0.52 |  |

**IC je Jahr:**

| Modell | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rendite je Risiko | -0.001 | -0.057 | +0.028 | +0.035 | -0.038 | -0.003 | -0.034 |
| Rendite je Risiko, Horizonte 5/20/60 | -0.010 | -0.059 | +0.010 | +0.040 | -0.045 | +0.005 | -0.033 |
| Rendite je Risiko, Kurs + Branchenmerkmale | +0.014 | -0.055 | -0.004 | +0.050 | -0.010 | +0.003 | -0.028 |
| Rendite je Risiko, geglättet 5 Tage | -0.005 | -0.062 | +0.032 | +0.045 | -0.037 | -0.002 | -0.040 |

## Vorhersagequalität des Modells (IC)

| Modell | Ø IC | IC > 0 | Ø IC ruhigere Aktien | IC ruhigere Aktien > 0 | Messungen |
| --- | --- | --- | --- | --- | --- |
| Rendite je Risiko | -0.010 | 51% | -0.002 | 49% | 174 |
| Rendite je Risiko, Horizonte 5/20/60 | -0.013 | 51% | -0.006 | 49% | 174 |
| Rendite je Risiko, Kurs + Branchenmerkmale | -0.004 | 49% | +0.006 | 52% | 174 |
| Rendite je Risiko, geglättet 5 Tage | -0.010 | 52% | -0.002 | 47% | 174 |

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

**Universum:** Damalige Zusammensetzung des S&P 500 an jedem Tag (747 Aktien insgesamt, 499 Indexstände, Quelle: github.com/fja05680/sp500). Kursabdeckung: 98.7% der Mitgliedstage. Ohne Kurse: 9 Aktien (z.B. BHGE, BK, BLL, CCE, FI, JEC, MMC, PKI, WLTW).
Branchenzuordnung über ETFs stimmt bei 69% von 494 heutigen Mitgliedern mit der offiziellen Branche überein.

**Einschränkungen:** Handel zum Schlusskurs, keine Steuern. Aktien, die den Index verlassen haben,
haben keine Branche (zählen nicht zur Branchengrenze). Vergangene Ergebnisse sagen nichts Sicheres über die Zukunft.
