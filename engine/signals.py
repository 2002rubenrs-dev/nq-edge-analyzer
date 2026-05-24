"""
signals.py – H1 Signal-Erkennung + 3 Filter
"""

import pandas as pd


def find_signals(h1: pd.DataFrame, m1: pd.DataFrame) -> pd.DataFrame:
    """
    Gibt einen DataFrame zurueck mit allen gueltigen Setups nach allen 3 Filtern.
    Jede Zeile = eine Signal-Candle.
    """
    h1 = h1.sort_values("ts_event").reset_index(drop=True).copy()

    # ---- Schritt 1: Raw Signal erkennen ----
    h1["prev_high"] = h1["high"].shift(1)
    h1["prev_low"] = h1["low"].shift(1)

    bull_mask = h1["close"] > h1["prev_high"]
    bear_mask = h1["close"] < h1["prev_low"]

    raw = h1[bull_mask | bear_mask].copy()
    raw["direction"] = "BULLISH"
    raw.loc[bear_mask[raw.index], "direction"] = "BEARISH"

    # ---- Wick-Werte berechnen ----
    raw["signal_range"] = raw["high"] - raw["low"]
    # Bullish: Upper Wick = High - Close (Wick ueber dem Close)
    # Bearish: Lower Wick = Close - Low (Wick unter dem Close)
    raw["upper_wick"] = raw["high"] - raw["close"]
    raw["lower_wick"] = raw["close"] - raw["low"]

    raw = raw[raw["signal_range"] > 0].copy()  # Division durch 0 vermeiden
    raw["upper_wick_pct"] = raw["upper_wick"] / raw["signal_range"]
    raw["lower_wick_pct"] = raw["lower_wick"] / raw["signal_range"]

    # ---- Filter 2: Signal-Wick < 30% der Range ----
    bull_f2 = (raw["direction"] == "BULLISH") & (raw["upper_wick_pct"] < 0.30)
    bear_f2 = (raw["direction"] == "BEARISH") & (raw["lower_wick_pct"] < 0.30)
    raw = raw[bull_f2 | bear_f2].copy()

    # ---- Filter 3: Wick-Symmetrie ----
    # Bullish: wenn Lower Wick < 25% → Upper Wick muss auch < 25%
    bull_reject = (
        (raw["direction"] == "BULLISH") &
        (raw["lower_wick_pct"] < 0.25) &
        (raw["upper_wick_pct"] >= 0.25)
    )
    # Bearish: wenn Upper Wick < 25% → Lower Wick muss auch < 25%
    bear_reject = (
        (raw["direction"] == "BEARISH") &
        (raw["upper_wick_pct"] < 0.25) &
        (raw["lower_wick_pct"] >= 0.25)
    )
    raw = raw[~bull_reject & ~bear_reject].copy()

    # ---- Filter 1: Timing (braucht M1) ----
    # Pro Stunde: In welcher Minute liegt das hoechste High / tiefste Low?
    m1 = m1.copy()
    m1["candle_hour"] = m1["ts_ny"].dt.floor("h")
    m1["minute"] = m1["ts_ny"].dt.minute

    # Minute des M1 mit dem hoechsten High pro Stunde
    idx_high = m1.groupby("candle_hour")["high"].idxmax()
    bull_timing = (
        m1.loc[idx_high, ["candle_hour", "minute"]]
        .rename(columns={"minute": "bull_extreme_minute"})
        .set_index("candle_hour")
    )

    # Minute des M1 mit dem tiefsten Low pro Stunde
    idx_low = m1.groupby("candle_hour")["low"].idxmin()
    bear_timing = (
        m1.loc[idx_low, ["candle_hour", "minute"]]
        .rename(columns={"minute": "bear_extreme_minute"})
        .set_index("candle_hour")
    )

    raw = raw.join(bull_timing, on="ts_ny")
    raw = raw.join(bear_timing, on="ts_ny")

    # extreme_minute je nach Richtung
    raw["extreme_minute"] = raw["bull_extreme_minute"].where(
        raw["direction"] == "BULLISH", raw["bear_extreme_minute"]
    )

    # Zeilen ohne M1-Daten (kein Treffer) rauswerfen
    raw = raw.dropna(subset=["extreme_minute"]).copy()
    raw["extreme_minute"] = raw["extreme_minute"].astype(int)

    # Extreme muss zwischen :42 und :59 liegen
    raw = raw[raw["extreme_minute"] >= 42].copy()

    # ---- Ausgabe ----
    result = raw[[
        "ts_event", "ts_ny", "direction",
        "open", "high", "low", "close",
        "signal_range", "extreme_minute",
    ]].rename(columns={
        "ts_event": "signal_time",
        "ts_ny":    "signal_time_ny",
        "open":     "signal_open",
        "high":     "signal_high",
        "low":      "signal_low",
        "close":    "signal_close",
    }).reset_index(drop=True)

    return result


if __name__ == "__main__":
    from loader import load_h1, load_m1

    print("Lade Daten...")
    h1 = load_h1()
    m1 = load_m1()

    print("Suche Signale...")
    signals = find_signals(h1, m1)

    total      = len(signals)
    bullish    = (signals["direction"] == "BULLISH").sum()
    bearish    = (signals["direction"] == "BEARISH").sum()

    print(f"\nSetups gesamt:  {total:,}")
    print(f"  Bullish:      {bullish:,}")
    print(f"  Bearish:      {bearish:,}")
    print(f"\nErste 5 Signale:")
    print(signals[[
        "signal_time_ny", "direction",
        "signal_high", "signal_low", "signal_close",
        "signal_range", "extreme_minute"
    ]].head().to_string(index=False))
