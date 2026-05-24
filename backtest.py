"""
backtest.py – Alle Schritte zusammenfuehren und Datenbank befuellen
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from engine.loader    import load_h1, load_m1
from engine.signals   import find_signals
from engine.execution import compute_outcomes
from engine.database  import init_db, save_setups


def run():
    t0 = time.time()

    print("=" * 50)
    print("NQ Edge Analyzer – Backtest")
    print("=" * 50)

    print("\n[1/4] Lade CSV-Daten...")
    h1 = load_h1()
    m1 = load_m1()
    print(f"      H1: {len(h1):,} Candles")
    print(f"      M1: {len(m1):,} Candles")

    print("\n[2/4] Suche Signale (3 Filter)...")
    signals = find_signals(h1, m1)
    bull = (signals["direction"] == "BULLISH").sum()
    bear = (signals["direction"] == "BEARISH").sum()
    print(f"      {len(signals):,} Setups gefunden  (Bullish: {bull:,} / Bearish: {bear:,})")

    print("\n[3/4] Berechne Outcomes + Drawdown...")
    results = compute_outcomes(signals, m1)
    success = (results["outcome"] == "SUCCESS").sum()
    failed  = (results["outcome"] == "FAILED").sum()
    inside  = (results["outcome"] == "INSIDE").sum()
    n       = len(results)
    print(f"      SUCCESS: {success:,} ({success/n*100:.1f}%)")
    print(f"      FAILED:  {failed:,}  ({failed/n*100:.1f}%)")
    print(f"      INSIDE:  {inside:,}  ({inside/n*100:.1f}%)")
    print(f"      Avg Drawdown: {results['drawdown_pct'].mean():.2f}%")

    print("\n[4/4] Speichere in Datenbank...")
    init_db()
    save_setups(results)

    elapsed = time.time() - t0
    print(f"\nFertig in {elapsed:.1f} Sekunden.")
    print("=" * 50)


if __name__ == "__main__":
    run()
