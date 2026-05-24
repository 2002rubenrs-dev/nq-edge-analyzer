"""
database.py – SQLite speichern und lesen
"""

import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent.parent / "edge_analyzer.db"

# Exakte Spalten die in der Tabelle landen
COLUMNS = [
    "signal_time",
    "signal_time_ny",
    "direction",
    "signal_open",
    "signal_high",
    "signal_low",
    "signal_close",
    "signal_range",
    "extreme_minute",
    "outcome",
    "drawdown_pct",
]


def init_db() -> None:
    """Erstellt die Datenbank und die Tabelle (falls nicht vorhanden)."""
    with sqlite3.connect(DB_PATH) as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS setups (
                signal_time      TEXT,
                signal_time_ny   TEXT,
                direction        TEXT,
                signal_open      REAL,
                signal_high      REAL,
                signal_low       REAL,
                signal_close     REAL,
                signal_range     REAL,
                extreme_minute   INTEGER,
                outcome          TEXT,
                drawdown_pct     REAL
            )
        """)
        con.execute("CREATE INDEX IF NOT EXISTS idx_direction ON setups (direction)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_outcome   ON setups (outcome)")


def save_setups(df: pd.DataFrame) -> None:
    """
    Speichert alle Setups in die Datenbank.
    Bestehende Daten werden vorher geloescht (sauberer Neustart).
    """
    out = df[COLUMNS].copy()

    # Timestamps als ISO-String speichern
    out["signal_time"]    = out["signal_time"].astype(str)
    out["signal_time_ny"] = out["signal_time_ny"].astype(str)

    with sqlite3.connect(DB_PATH) as con:
        con.execute("DELETE FROM setups")
        out.to_sql("setups", con, if_exists="append", index=False)

    print(f"  {len(out):,} Setups gespeichert in: {DB_PATH}")


def load_setups() -> pd.DataFrame:
    """Laedt alle Setups aus der Datenbank als DataFrame."""
    with sqlite3.connect(DB_PATH) as con:
        df = pd.read_sql("SELECT * FROM setups", con)

    # Timestamps zurueck in datetime konvertieren
    df["signal_time"]    = pd.to_datetime(df["signal_time"],    utc=True)
    df["signal_time_ny"] = pd.to_datetime(df["signal_time_ny"], utc=True).dt.tz_convert("America/New_York")

    return df


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "engine")
    from loader    import load_h1, load_m1
    from signals   import find_signals
    from execution import compute_outcomes

    print("Lade Daten...")
    h1 = load_h1()
    m1 = load_m1()

    print("Suche Signale...")
    signals = find_signals(h1, m1)

    print(f"Berechne Outcomes fuer {len(signals):,} Setups...")
    results = compute_outcomes(signals, m1)

    print("Speichere in Datenbank...")
    init_db()
    save_setups(results)

    print("\nLese aus Datenbank und pruefe...")
    df = load_setups()
    print(f"  Zeilen eingelesen: {len(df):,}")
    print(f"  Spalten: {list(df.columns)}")
    print(f"\n  Erster Eintrag:")
    print(df.iloc[0].to_string())
