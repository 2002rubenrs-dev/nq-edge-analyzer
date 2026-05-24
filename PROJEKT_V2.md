# NQ Edge Analyzer – Projektdokumentation V2

## Konzept
Wir messen die rohe Edge: Wie oft grabbed die Folge-Candle das High/Low der Signal-Candle?
Kein Entry, kein Exit, kein RR. Nur die Wahrscheinlichkeit dass die Edge funktioniert.

---

## Datenbasis
- **Instrument:** NQ Futures (Nasdaq), CME Globex
- **Datenquelle:** Databento (GLBX.MDP3), CSV Export
- **Zeitzone:** Daten sind UTC, im Dashboard wird New York Time (UTC-4/UTC-5) angezeigt
- **Dateien im Ordner `data/`:**
  - `glbx-mdp3-20180101-20260522_ohlcv-1m.csv` → M1 Daten
  - `glbx-mdp3-20180101-20260522_ohlcv-1h.csv` → H1 Daten
- **CSV Spalten:** `ts_event, rtype, publisher_id, instrument_id, open, high, low, close, volume, symbol`
- **Frontmonat:** Pro Tag wird der Kontrakt mit dem höchsten Volumen verwendet
- **Zeitraum:** Januar 2018 – Mai 2026

---

## Signal-Candle Logik (H1)

### Schritt 1: Setup erkennen
**Bullish:** Close der aktuellen H1 Candle > High der vorherigen H1 Candle
**Bearish:** Close der aktuellen H1 Candle < Low der vorherigen H1 Candle
**Neutral:** Keines davon → kein Setup

### Schritt 2: Filter
**Filter 1 – Timing:**
- Bullish: Die M1-Candle mit dem höchsten High liegt zwischen Minute :42 und :59
- Bearish: Die M1-Candle mit dem tiefsten Low liegt zwischen Minute :42 und :59

**Filter 2 – Wick:**
- Range = High − Low der Signal-Candle
- Bullish: Upper Wick (High − Close) < 30% der Range
- Bearish: Lower Wick (Close − Low) < 30% der Range

**Filter 3 – Symmetrie:**
- Bullish: Wenn Lower Wick < 25% der Range → auch Upper Wick muss < 25% sein
- Bearish: Wenn Upper Wick < 25% der Range → auch Lower Wick muss < 25% sein

---

## Outcome (M1 der Folge-Candle)

Was passiert zuerst in der Folge-Candle – geprüft auf M1:

**Bullish:**
- SUCCESS → M1 High überschreitet das High der Signal-Candle
- FAILED → M1 Low unterschreitet das Low der Signal-Candle
- INSIDE → Bis Ende der Folge-Candle weder High noch Low gegrabbt

**Bearish (umgekehrt):**
- SUCCESS → M1 Low unterschreitet das Low der Signal-Candle
- FAILED → M1 High überschreitet das High der Signal-Candle
- INSIDE → Bis Ende der Folge-Candle weder High noch Low gegrabbt

Reihenfolge entscheidet – was auf M1 zuerst getroffen wird = Outcome.

---

## Drawdown-Berechnung

**Bullish:**
- Startpunkt: Close der Signal-Candle
- Tiefster M1-Punkt in der Folge-Candle BEVOR das High gegrabbt wird
- Bei FAILED/INSIDE: tiefster M1-Punkt der ganzen Folge-Candle
- Drawdown % = (Close der Signal-Candle − tiefstes Low) / Range der Signal-Candle × 100
- Range = High − Low der Signal-Candle

**Bearish (umgekehrt):**
- Höchster M1-Punkt bevor Low gegrabbt wird
- Drawdown % = (höchstes High − Close der Signal-Candle) / Range × 100

---

## Datenbank (SQLite: edge_analyzer.db)

Eine Tabelle `setups` mit folgenden Spalten pro Setup:

- signal_time (Timestamp UTC)
- signal_time_ny (Timestamp New York Time)
- direction (BULLISH / BEARISH)
- signal_open, signal_high, signal_low, signal_close
- signal_range (High − Low)
- extreme_minute (Minute :42-:59 wo High/Low geformt wurde)
- outcome (SUCCESS / FAILED / INSIDE)
- drawdown_pct (exakte % der Signal-Candle Range)

---

## Analytics

- Success Rate gesamt
- Success Rate pro Stunde (New York Time) → Balkendiagramm
- Average Drawdown pro Stunde (New York Time) → Balkendiagramm
- Aufgeteilt nach Bullish / Bearish / Beide

---

## Dashboard Layout

Eine einzige cleane Seite, keine Seitenleiste, keine Inputs ausser Stunden-Filter beim Kalender.

**1. Grosses Balkendiagramm – Success Rate pro Stunde**
- X-Achse: Stunden 0–23 (New York Time)
- Y-Achse: Success Rate %
- Balken: grün wenn über Durchschnitt, rot wenn darunter
- Horizontale Linie: Gesamt-Durchschnitt

**2. Grosses Balkendiagramm – Average Drawdown pro Stunde**
- X-Achse: Stunden 0–23 (New York Time)
- Y-Achse: Avg Drawdown %

**3. Kalender Heatmap**
- Y-Achse: Jahre (2018–2026)
- X-Achse: Monate (Jan–Dez)
- Farbe: grün = hohe Success Rate, rot = tiefe Success Rate
- Rechts: Jahres-Success Rate
- Unten: Monats-Success Rate
- Input über dem Kalender: Stunden-Filter (welche Stunden NY Time einbeziehen)

---

## Design
- Hintergrund: #000000
- Box-Hintergrund: #17171a
- Grün-Akzent: #2bd692
- Rot-Akzent: #e8394d
- Font: Segoe UI / Arial / sans-serif
- Eckig (border-radius: 0)
- Dark Mode, Terminal-Look

---

## Technischer Stack
- Python, SQLite, Streamlit, pandas, plotly, numpy

---

## Projektstruktur
```
nq-edge-analyzer/
├── data/
│   ├── glbx-mdp3-20180101-20260522_ohlcv-1m.csv
│   └── glbx-mdp3-20180101-20260522_ohlcv-1h.csv
├── engine/
│   ├── loader.py       # CSV laden, Frontmonat filtern, UTC→NY Time
│   ├── signals.py      # H1 Signal-Erkennung + 3 Filter
│   ├── execution.py    # M1 Outcome + Drawdown berechnen
│   └── database.py     # SQLite speichern/lesen
├── dashboard/
│   └── app.py          # Streamlit Dashboard
├── backtest.py         # Haupt-Script
├── PROJEKT_V2.md       # Diese Datei
└── requirements.txt
```

---

## Bauplan
1. loader.py – Daten laden, Frontmonat filtern, Zeiten umrechnen
2. signals.py – Signal-Erkennung + 3 Filter
3. execution.py – SUCCESS/FAILED/INSIDE + Drawdown %
4. database.py – Alles in SQLite speichern
5. backtest.py – Alles zusammenführen
6. dashboard/app.py – Streamlit Dashboard

---

## Wichtige Hinweise
- Schritt für Schritt – nach jedem Schritt prüft der Benutzer
- Kein Entry, kein Exit, kein RR, keine Dollar-Werte
- Nur % und Stunden (New York Time)
- Der Benutzer hat keine Coding-Kenntnisse
