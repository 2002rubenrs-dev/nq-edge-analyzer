"""
execution.py – Outcome (SUCCESS / FAILED / INSIDE) + Drawdown % berechnen
"""

import numpy as np
import pandas as pd


def compute_outcomes(signals: pd.DataFrame, m1: pd.DataFrame) -> pd.DataFrame:
    """
    Fuer jedes Setup in `signals` wird die Folge-Candle (naechste Stunde) auf M1 analysiert.
    Gibt den gleichen DataFrame zurueck, ergaenzt um 'outcome' und 'drawdown_pct'.
    """
    m1 = m1.copy().sort_values("ts_ny")
    m1["candle_hour"] = m1["ts_ny"].dt.floor("h")

    # M1-Daten pro Stunde als Dict fuer schnellen Zugriff
    m1_by_hour = {hour: grp for hour, grp in m1.groupby("candle_hour")}

    rows = []

    for _, sig in signals.iterrows():
        next_hour = sig["signal_time_ny"] + pd.Timedelta(hours=1)

        if next_hour not in m1_by_hour:
            continue  # keine M1-Daten fuer diese Stunde

        m1_next = m1_by_hour[next_hour].sort_values("ts_ny")
        highs = m1_next["high"].values
        lows  = m1_next["low"].values

        direction    = sig["direction"]
        signal_high  = sig["signal_high"]
        signal_low   = sig["signal_low"]
        signal_close = sig["signal_close"]
        signal_range = sig["signal_range"]

        if direction == "BULLISH":
            # Erste M1-Candle die das High grabbt
            success_hits = np.where(highs > signal_high)[0]
            # Erste M1-Candle die das Low unterschreitet
            failed_hits  = np.where(lows  < signal_low)[0]

            n = len(highs)
            first_success = success_hits[0] if len(success_hits) > 0 else n
            first_failed  = failed_hits[0]  if len(failed_hits)  > 0 else n

            if first_success == n and first_failed == n:
                outcome = "INSIDE"
            elif first_success <= first_failed:
                outcome = "SUCCESS"
            else:
                outcome = "FAILED"

            # Drawdown = tiefste Low VOR dem Treffer (oder ganzer Stunde bei FAILED/INSIDE)
            if outcome == "SUCCESS" and first_success > 0:
                min_low = lows[:first_success].min()
            elif outcome == "SUCCESS":
                min_low = signal_close  # sofort getroffen, kein Drawdown
            else:
                min_low = lows.min()

            drawdown_pct = max(0.0, (signal_close - min_low) / signal_range * 100)

        else:  # BEARISH
            # Erste M1-Candle die das Low grabbt
            success_hits = np.where(lows  < signal_low)[0]
            # Erste M1-Candle die das High ueberschreitet
            failed_hits  = np.where(highs > signal_high)[0]

            n = len(lows)
            first_success = success_hits[0] if len(success_hits) > 0 else n
            first_failed  = failed_hits[0]  if len(failed_hits)  > 0 else n

            if first_success == n and first_failed == n:
                outcome = "INSIDE"
            elif first_success <= first_failed:
                outcome = "SUCCESS"
            else:
                outcome = "FAILED"

            # Drawdown = hoechste High VOR dem Treffer (oder ganzer Stunde bei FAILED/INSIDE)
            if outcome == "SUCCESS" and first_success > 0:
                max_high = highs[:first_success].max()
            elif outcome == "SUCCESS":
                max_high = signal_close
            else:
                max_high = highs.max()

            drawdown_pct = max(0.0, (max_high - signal_close) / signal_range * 100)

        row = sig.to_dict()
        row["outcome"]      = outcome
        row["drawdown_pct"] = round(drawdown_pct, 2)
        rows.append(row)

    return pd.DataFrame(rows).reset_index(drop=True)


if __name__ == "__main__":
    import sys
    sys.path.insert(0, "engine")
    from loader  import load_h1, load_m1
    from signals import find_signals

    print("Lade Daten...")
    h1 = load_h1()
    m1 = load_m1()

    print("Suche Signale...")
    signals = find_signals(h1, m1)

    print(f"Berechne Outcomes fuer {len(signals):,} Setups...")
    results = compute_outcomes(signals, m1)

    total   = len(results)
    bull    = results[results["direction"] == "BULLISH"]
    bear    = results[results["direction"] == "BEARISH"]

    def stats(df, label):
        s = (df["outcome"] == "SUCCESS").sum()
        f = (df["outcome"] == "FAILED").sum()
        i = (df["outcome"] == "INSIDE").sum()
        n = len(df)
        avg_dd = df["drawdown_pct"].mean()
        print(f"\n{label} ({n:,} Setups)")
        print(f"  SUCCESS: {s:,}  ({s/n*100:.1f}%)")
        print(f"  FAILED:  {f:,}  ({f/n*100:.1f}%)")
        print(f"  INSIDE:  {i:,}  ({i/n*100:.1f}%)")
        print(f"  Avg Drawdown: {avg_dd:.2f}%")

    stats(results, "Gesamt")
    stats(bull,    "Bullish")
    stats(bear,    "Bearish")

    print("\nBeispiel-Setups:")
    print(results[[
        "signal_time_ny", "direction",
        "signal_range", "extreme_minute",
        "outcome", "drawdown_pct"
    ]].head(8).to_string(index=False))
