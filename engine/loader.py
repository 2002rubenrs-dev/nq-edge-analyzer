"""
loader.py – Daten laden, Frontmonat filtern, UTC → New York Time
"""

import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
H1_FILE = DATA_DIR / "glbx-mdp3-20180101-20260522.ohlcv-1h.csv"
M1_FILE = DATA_DIR / "glbx-mdp3-20180101-20260522.ohlcv-1m.csv"

NY_TZ = "America/New_York"


def _load_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        usecols=["ts_event", "open", "high", "low", "close", "volume", "symbol"],
        dtype={"symbol": str},
    )
    # Timestamp parsen (UTC, Nanosekunden)
    df["ts_event"] = pd.to_datetime(df["ts_event"], utc=True)
    return df


def _filter_frontmonth(df: pd.DataFrame) -> pd.DataFrame:
    """Pro Tag den Kontrakt mit dem höchsten Volumen behalten."""
    df = df.copy()
    df["_date"] = df["ts_event"].dt.date

    # Tages-Volumen pro Symbol summieren
    daily_vol = df.groupby(["_date", "symbol"])["volume"].sum().reset_index()
    daily_vol = daily_vol.rename(columns={"volume": "_day_vol"})

    # Pro Tag das Symbol mit dem höchsten Volumen wählen
    front = (
        daily_vol.sort_values("_day_vol", ascending=False)
        .drop_duplicates(subset="_date")
        [["_date", "symbol"]]
        .rename(columns={"symbol": "_front_symbol"})
    )

    df = df.merge(front, on="_date")
    df = df[df["symbol"] == df["_front_symbol"]].copy()
    df.drop(columns=["_date", "_front_symbol"], inplace=True)
    return df.reset_index(drop=True)


def _add_ny_time(df: pd.DataFrame) -> pd.DataFrame:
    """UTC-Timestamp in New York Time umrechnen."""
    df = df.copy()
    df["ts_ny"] = df["ts_event"].dt.tz_convert(NY_TZ)
    return df


def load_h1() -> pd.DataFrame:
    df = _load_csv(H1_FILE)
    df = _filter_frontmonth(df)
    df = _add_ny_time(df)
    df.sort_values("ts_event", inplace=True)
    return df.reset_index(drop=True)


def load_m1() -> pd.DataFrame:
    df = _load_csv(M1_FILE)
    df = _filter_frontmonth(df)
    df = _add_ny_time(df)
    df.sort_values("ts_event", inplace=True)
    return df.reset_index(drop=True)


if __name__ == "__main__":
    print("Lade H1 Daten...")
    h1 = load_h1()
    print(f"  H1: {len(h1):,} Candles  |  {h1['ts_ny'].min()} bis {h1['ts_ny'].max()}")
    print(f"  Symbole: {sorted(h1['symbol'].unique())[:5]} ...")

    print("Lade M1 Daten...")
    m1 = load_m1()
    print(f"  M1: {len(m1):,} Candles  |  {m1['ts_ny'].min()} bis {m1['ts_ny'].max()}")
    print(f"  Symbole: {sorted(m1['symbol'].unique())[:5]} ...")

    print("\nErste H1-Zeilen:")
    print(h1[["ts_ny", "symbol", "open", "high", "low", "close", "volume"]].head())
