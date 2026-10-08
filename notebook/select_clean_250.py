"""
select_clean_250.py -- pick a backtest-safe 250-symbol universe from the corpus.

Selection is deliberately gate-first, rank-second so the list is explainable:

  HARD GATES (any failure = excluded)
    no unadjusted price break        Jumps == 0
    no null close anywhere           NullClose == 0
    enough history                   Records >= MIN_RECORDS
    at least MIN_TRADEABLE share of bars with real volume
    no calendar gap wider than GAP_DAYS

  RANK (descending, applied in order)
    clean fraction, then history depth, then median traded volume

Outputs data/backtest_universe_250.csv and prints the full list with the
liquidity spread so the size-cap bias is visible rather than hidden.
"""
import os

import pandas as pd

SCORECARD = r"E:\github\ohlcv\data\backtest_safety_scorecard.csv"
CORPUS = r"D:\0dot1_Aug_2016_master\data\mstock_mtf_daily_data"
OUT = r"E:\github\ohlcv\data\backtest_universe_250.csv"

TARGET = 250
MIN_RECORDS = 1500
MIN_TRADEABLE = 0.97
GAP_DAYS = 10


def add_liquidity(card):
    """Median traded volume per symbol, straight from the corpus Volume column."""
    med = {}
    for symbol in card["Symbol"]:
        path = os.path.join(CORPUS, symbol + ".csv")
        try:
            volume = pd.read_csv(path, usecols=["Volume"], low_memory=False)["Volume"]
        except Exception:
            med[symbol] = 0.0
            continue
        volume = pd.to_numeric(volume, errors="coerce")
        positive = volume[volume > 0]
        med[symbol] = float(positive.median()) if len(positive) else 0.0
    card["MedVolume"] = card["Symbol"].map(med)
    return card


def main():
    card = pd.read_csv(SCORECARD)
    card = add_liquidity(card)
    total = len(card)

    gates = {
        "price_break":   card["Jumps"] > 0,
        "null_close":    card["NullClose"] > 0,
        "short_history": card["Records"] < MIN_RECORDS,
        "illiquid":      card["CleanFraction"] < MIN_TRADEABLE,
        "calendar_gap":  card["MaxGapDays"] > GAP_DAYS,
    }

    excluded = pd.Series(False, index=card.index)
    print("=" * 74)
    print("GATE 1  hard data gates")
    print("=" * 74)
    for name, mask in gates.items():
        excluded |= mask
        print(f"  {name:16s} excludes {int(mask.sum()):>4,}")
    pool = card[~excluded].copy()
    print(f"  {'-' * 16} {'-' * 13}")
    print(f"  pool            {len(pool):>4,} of {total:,}")

    if len(pool) < TARGET:
        print("\npool smaller than target, relaxing history gate")
        pool = card[card["Jumps"].eq(0) & card["NullClose"].eq(0)
                    & (card["CleanFraction"] >= MIN_TRADEABLE)
                    & (card["MaxGapDays"] <= GAP_DAYS)].copy()
        print(f"  pool            {len(pool):>4,}")

    print()
    print("=" * 74)
    print("GATE 2  rank and cut to %d" % TARGET)
    print("=" * 74)
    ranked = pool.sort_values(
        ["CleanFraction", "Records", "MedVolume"],
        ascending=[False, False, False],
    )
    picked = ranked.head(TARGET).copy()
    print(f"  picked {len(picked)}  "
          f"(ETF {int((picked['Class'] == 'ETF').sum())}, "
          f"EQUITY {int((picked['Class'] == 'EQUITY').sum())})")
    print(f"  clean fraction : min {picked['CleanFraction'].min():.4f}  "
          f"median {picked['CleanFraction'].median():.4f}")
    print(f"  records        : min {picked['Records'].min():,}  "
          f"median {int(picked['Records'].median()):,}")
    print(f"  median volume  : min {picked['MedVolume'].min():,.0f}  "
          f"median {picked['MedVolume'].median():,.0f}  "
          f"max {picked['MedVolume'].max():,.0f}")

    fields = ["Symbol", "Class", "Records", "First", "Last", "CleanFraction",
              "MedVolume", "ZeroVol", "Jumps", "MaxGapDays"]
    out = picked[fields].copy()
    out["YahooVerified"] = "no"
    out.to_csv(OUT, index=False)
    print(f"\n  wrote {OUT}")

    print()
    print("=" * 74)
    print("THE 250")
    print("=" * 74)
    for i in range(0, len(out), 5):
        chunk = out.iloc[i:i + 5]
        print("  " + "  ".join(
            f"{r.Symbol:<11s}{r.Records:>5,}" for r in chunk.itertuples()))

    print()
    print("  NOT YET VERIFIED against Yahoo Finance -- these are clean by corpus")
    print("  metrics only. Run nse_symbols_and_yahoo_check.py --symbols <list> to confirm.")


if __name__ == "__main__":
    main()