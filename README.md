# ML Trading Bot (Lernprojekt)

Ein Machine Learning Bot, der jeden Börsentag selbstständig Kursdaten lädt, ein Modell trainiert
und damit ein **Alpaca Papierdepot** (Spielgeld) verwaltet. Alles läuft automatisch über GitHub Actions.

> ⚠️ Das ist ein Lernprojekt und keine Anlageberatung. Der Bot handelt absichtlich nur im Papierdepot.
> Ein gutes Ergebnis im Papierdepot oder Backtest ist kein Beweis, dass die Strategie mit echtem Geld funktioniert.

## Was macht der Bot?

```
 jeden Börsentag (GitHub Actions)
          │
          ▼
 1. Kursdaten der S&P 500 Aktien von Alpaca laden
          │
          ▼
 2. Merkmale berechnen (Momentum, Volatilität, Trend, ...)
          │
          ▼
 3. Modell (LightGBM) bewertet jede Aktie        ◄── einmal im Monat neu trainiert
          │
          ▼
 4. Die 20 besten Aktien bilden das Zieldepot    ◄── alle 2 Wochen umgeschichtet
    (höchstens 4 aus derselben Branche)
          │
          ▼
 5. Kauf und Verkaufsorders an das Alpaca Papierdepot
          │
          ▼
 6. Bericht in reports/README.md speichern
```

**Die Idee dahinter:** Das Modell schaut sich für jede Aktie an, wie sie sich in den letzten Wochen und Monaten
verhalten hat. Daraus lernt es aus der Vergangenheit, welche Muster eher zu einer besseren Entwicklung in den
nächsten ca. 4 Wochen geführt haben, **im Vergleich zu den anderen Aktien**. Es versucht also nicht zu erraten,
ob der ganze Markt steigt oder fällt, sondern nur, welche Aktien relativ besser laufen.

**Lernziel:** In `bot/config.py` legt `target` fest, was „besser laufen“ heißt. Mit `"return"` zählt nur die
Rendite. Mit `"risk_adjusted"` zählt die Rendite im Verhältnis zur Schwankung. Der erste Backtest hat gezeigt,
dass das Modell mit reiner Rendite vor allem lernt, riskante Aktien zu kaufen. Der Backtest vergleicht beide Ziele
und misst mit dem *IC*, ob das Modell überhaupt Vorhersagekraft hat.

## Einrichtung Schritt für Schritt

### 1. Alpaca Papierkonto anlegen

1. Auf [alpaca.markets](https://alpaca.markets) kostenlos registrieren.
2. Im Dashboard oben links auf **Paper Trading** wechseln (das Papierkonto hat 100.000 $ Spielgeld).
3. Rechts unter **API Keys** auf **Generate New Keys** klicken.
4. Den **API Key ID** und den **Secret Key** kopieren. Der Secret Key wird nur einmal angezeigt!

### 2. Schlüssel in GitHub hinterlegen

Die Schlüssel gehören **niemals** direkt in den Code. Stattdessen:

1. Im Repository auf **Settings** → **Secrets and variables** → **Actions** gehen.
2. **New repository secret** anlegen: Name `ALPACA_API_KEY`, Wert = API Key ID.
3. Noch einmal: Name `ALPACA_SECRET_KEY`, Wert = Secret Key.

### 3. Probelauf starten

1. Im Repository auf **Actions** → **Täglicher Lauf** → **Run workflow** klicken.
2. Das Häkchen bei **Probelauf** ist schon gesetzt. Einfach starten.
3. Nach ein paar Minuten auf den Lauf klicken: In der Zusammenfassung siehst du, welche Aktien der Bot
   kaufen **würde**. Es werden dabei keine Orders gesendet.

### 4. Bot scharf schalten

Ab jetzt startet GitHub den Bot an jedem Werktag stündlich (jeweils Minute 23, dazu Samstag früh).
GitHub startet geplante Läufe bei hoher Auslastung oft Stunden zu spät oder gar nicht. Deshalb gibt es
so viele Startzeiten. Nur der erste Lauf für einen Börsentag arbeitet, alle weiteren tun nichts.
Du kannst den ersten echten Lauf auch sofort starten: **Run workflow** mit **Probelauf** abgehakt.

Den aktuellen Stand findest du immer in [`reports/README.md`](reports/README.md).
Alle Positionen mit Einstandskurs, Gewinn oder Verlust und die letzten Orders stehen in
[`reports/depot.md`](reports/depot.md). Diese Datei wird nach jedem Lauf und an Werktagen nach Börsenschluss
aktualisiert. Per Knopfdruck geht es über **Actions** → **Depot abfragen** → **Run workflow**.
Dieser Workflow liest nur, er kauft und verkauft nichts.

### 5. Backtest ansehen

**Actions** → **Backtest** → **Run workflow**. Das dauert etwa 5 bis 15 Minuten. Danach steht das Ergebnis in
[`reports/backtest.md`](reports/backtest.md). Ältere Ergebnisse liegen in `reports/backtest_history/`.

So arbeitet der Backtest:
* **Damalige Indexmitglieder:** An jedem Tag zählen nur die Aktien, die damals im S&P 500 waren, auch solche,
  die es heute nicht mehr gibt (Quelle: Datenset [fja05680/sp500](https://github.com/fja05680/sp500)).
  Das verhindert den Survivorship Bias.
* **11 Jahre Daten**, gehandelt wird ab etwa 2018 (die ersten 2 Jahre dienen nur dem Training).
* **Prüfzeitraum ab 2026 bleibt ausgeblendet.** Entscheidungen fallen nur auf Basis der Jahre davor.
  Erst ganz am Ende wird einmal mit `--reveal-holdout` nachgesehen, ob sich das Ergebnis hält.
* **Experimente:** Jede Neuerung wird gegen die Live Einstellung (Variante A) getestet. Welche Varianten
  gerechnet werden, steht in `experiment_variants` in `bot/backtest.py`.
* **Automatischer Start:** Enthält eine Commit Nachricht `[backtest]` oder z.B. `[backtest:einzeln]`,
  startet der Backtest von selbst.

## Aufbau des Projekts

| Datei | Aufgabe |
| --- | --- |
| `bot/config.py` | Alle Einstellungen (Anzahl Aktien, Rhythmus, ...). **Hier kannst du experimentieren.** |
| `bot/universe.py` | Liste der S&P 500 Aktien |
| `bot/data.py` | Kursdaten laden |
| `bot/features.py` | Merkmale und Zielgröße berechnen |
| `bot/model.py` | Modell trainieren, speichern, vorhersagen |
| `bot/portfolio.py` | Zieldepot bestimmen und Orders planen |
| `bot/broker.py` | Verbindung zum Alpaca Papierdepot |
| `bot/run_daily.py` | Der tägliche Ablauf |
| `bot/backtest.py` | Simulation mit historischen Daten |
| `bot/report.py` | Berichte schreiben |
| `bot/snapshot.py` | Depot abfragen (nur lesen) und in `reports/depot.md` speichern |
| `bot/chart.py` | Diagramm Depotwert gegen SPY (`reports/performance.svg`) |
| `bot/live_ic.py` | Misst live, wie gut die Rangliste zur späteren Rendite passt (`reports/live_ic.csv`) |
| `bot/health.py` | Prüft abends, ob der Bot gelaufen ist. Probleme landen als GitHub Issue |
| `tests/` | Automatische Tests mit künstlichen Kursdaten |
| `.github/workflows/` | Zeitpläne für GitHub Actions |

## Lokal ausprobieren (optional)

Du brauchst Python 3.12 oder neuer.

```bash
pip install -r requirements.txt
```

```bash
python -m pytest -q
```

Backtest ohne Alpaca Schlüssel mit Yahoo Finance Daten:

```bash
python -m bot.backtest --provider yfinance --years 8
```

## Wichtige Begriffe

* **Feature / Merkmal:** eine Kennzahl, aus der das Modell lernt, z.B. die Rendite der letzten 3 Monate.
* **Target / Zielgröße:** das, was das Modell vorhersagen soll. Hier: der Rang der Rendite in den nächsten 20 Handelstagen.
* **Overfitting:** Das Modell lernt Zufallsmuster auswendig. Sieht im Test super aus, funktioniert später nicht.
* **Look ahead Bias:** Versehentlich Informationen aus der Zukunft benutzen. Der Test `test_no_lookahead` prüft das.
* **Walk Forward:** Backtest, bei dem das Modell immer nur mit Daten trainiert wird, die zu dem Zeitpunkt bekannt waren.
* **Survivorship Bias:** Es werden nur Firmen getestet, die heute noch existieren. Lässt Backtests zu gut aussehen.
* **Benchmark:** Vergleichsmaßstab. Hier SPY (S&P 500 ETF) und „Alle gleich" (alle Aktien gleich gewichtet).

## Ideen zum Weiterlernen

1. In `bot/config.py` `top_n` auf 10 oder 40 ändern und den Backtest vergleichen.
2. In `bot/config.py` die Grenzen `max_per_sector` und `vol_exclude_top` verändern oder mit `None` abschalten.
   Der Backtest vergleicht automatisch mehrere Varianten, siehe `default_variants` in `bot/backtest.py`.
3. In `bot/features.py` ein neues Merkmal ergänzen (z.B. Rendite der letzten 10 Tage).
4. Die Wichtigkeit der Merkmale in `models/model_info.json` ansehen: Was nutzt das Modell am meisten?
5. Die Optionen in `bot/config.py` ausprobieren: `feature_set`, `ensemble_horizons`, `weighting`
   und `score_smoothing_days`. Live genutzt wird `feature_set = "base"` (nur Kursmerkmale).
   Die Fundamentaldaten der SEC (`"fundamental"`, braucht das GitHub Secret `SEC_USER_AGENT`) waren am
   08.12.2026 kurz live, haben die Backtest Regel mit größerer Aktienauswahl aber nicht mehr erfüllt.

## Gut zu wissen

* **Fehlermeldungen:** Scheitert ein Lauf oder ist der Bot an einem Börsentag gar nicht gelaufen, legt GitHub
  automatisch ein Issue an (Reiter **Issues**). Benachrichtigungen dazu stellst du unter
  github.com → Settings → Notifications ein.
* **Verspätete Läufe:** GitHub startet geplante Läufe oft Stunden zu spät. Ist die Börse dann schon zu, holt der
  Bot den letzten Börsentag mit den Schlusskursen nach. Seine Orders werden zur nächsten Eröffnung ausgeführt.
  Ein Issue gibt es erst, wenn ein Börsentag bis zur nächsten Eröffnung nicht erledigt wurde.
* Der Bot verkauft alles im Papierdepot, was nicht im Zieldepot ist. Kaufe dort also nicht zusätzlich von Hand.
* GitHub pausiert Zeitpläne in Repositories, in denen 60 Tage lang nichts passiert. Da der Bot täglich speichert,
  sollte das nicht passieren. Falls doch: unter **Actions** wieder aktivieren.
* Falls das Speichern der Ergebnisse fehlschlägt: **Settings** → **Actions** → **General** →
  **Workflow permissions** auf **Read and write permissions** stellen.
* Je nach Alpaca Datenabo stehen nur Kurse der Börse IEX zur Verfügung. Der Bot weicht dann automatisch darauf aus.
