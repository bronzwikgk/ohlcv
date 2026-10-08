"""backtest_safety_scorecard.py -- rank every corpus symbol by backtest risk.

Backtests enter on the next bar and mine a 1-day forward return >= 3%, so what
actually breaks a backtest is:
  * a fake price jump/collapse that is not an adjusted corporate action
  * stale or absent bars that distort the 1-bar return
  * too little history to warm up the 21-day base condition

Writes data/backtest_safety_scorecard.csv and prints an ETF vs equity
comparison plus a concrete safe / marginal / reject partition.
"""
import csv
import datetime
import os

import pandas as pd

CORPUS = r"D:\0dot1_Aug_2016_master\data\mstock_mtf_daily_data"
MASTER = r"E:\github\ohlcv\data_list\nse_symbols.csv"
OUT = r"E:\github\ohlcv\data\backtest_safety_scorecard.csv"

JUMP = 25.0          # abs 1-bar adj log return (percent units) treated as a break
GAP_DAYS = 10
MIN_RECORDS = 500    # enough history for a 21-day warmup plus mining
MIN_CLEAN = 0.995    # fraction of bars that must be free of volume/staleness defects


def load_master():
    kind = {}
    if not os.path.isfile(MASTER):
        return kind
    with open(MASTER, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            kind[row["Symbol"]] = "ETF" if row.get("Source") == "ETF" else "EQUITY"
    return kind


def main():
    kind = load_master()
    rows = []

    for name in sorted(os.listdir(CORPUS)):
        if not name.lower().endswith(".csv"):
            continue
        symbol = name[:-4]
        frame = pd.read_csv(os.path.join(CORPUS, name), low_memory=False)
        frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
        frame = frame.dropna(subset=["Date"]).sort_values("Date").reset_index(drop=True)

        n = len(frame)
        if n == 0:
            continue

        close = pd.to_numeric(frame["Close"], errors="coerce")
        volume = pd.to_numeric(frame["Volume"], errors="coerce")
        adj = pd.to_numeric(frame["Adj Close"], errors="coerce")
        lr = pd.to_numeric(frame["adj_close_log_return"], errors="coerce")

        null_close = int(close.isna().sum())
        zero_vol = int((volume == 0).sum())
        missing_vol = int(volume.isna().sum())

        # stale bar: price identical to previous AND no volume traded
        prev_close = close.shift(1)
        frozen_mask = (close == prev_close) & ((volume == 0) | volume.isna())
        frozen = int(frozen_mask.sum())

        # unadjusted corporate action / data break: adj return cannot be trusted
        jumps = lr.abs() > JUMP
        n_jumps = int(jumps.sum())

        # calendar gaps
        deltas = frame["Date"].diff().dt.days
        gaps = int((deltas > GAP_DAYS).sum())
        max_gap = int(deltas.max()) if len(deltas.dropna()) else 0

        usable = int(lr.notna().sum())
        # a row can be both zero-volume and frozen; count the union once
        unclean_mask = (volume == 0) | volume.isna() | frozen_mask
        clean_frac = 1.0 - float(unclean_mask.sum()) / n if n else 0.0

        cls = kind.get(symbol, "UNKNOWN")
        rows.append({
            "Symbol": symbol,
            "Class": cls,
            "Records": n,
            "First": frame["Date"].min().date().isoformat(),
            "Last": frame["Date"].max().date().isoformat(),
            "NullClose": null_close,
            "ZeroVol": zero_vol,
            "MissingVol": missing_vol,
            "FrozenBars": frozen,
            "Jumps": n_jumps,
            "Gaps": gaps,
            "MaxGapDays": max_gap,
            "UsableRecords": usable,
            "CleanFraction": round(clean_frac, 5),
        })

    card = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    card.to_csv(OUT, index=False)

    print("wrote %s  (%d symbols)" % (OUT, len(card)))
    print()
    print("=" * 78)
    print("CORRUPTION BY CLASS")
    print("=" * 78)
    print(f"{'Class':10s} {'syms':>6s} {'records':>9s} {'ZeroVol':>9s} {'Frozen':>9s} "
          f"{'Jumps':>7s} {'Gaps':>6s} {'NullClose':>9s} {'medClean%':>9s}")
    for cls, grp in card.groupby("Class"):
        med = grp["CleanFraction"].median() * 100
        print(f"{cls:10s} {len(grp):>6,} {grp['Records'].sum():>9,} "
              f"{grp['ZeroVol'].sum():>9,} {grp['FrozenBars'].sum():>9,} "
              f"{int(grp['Jumps'].sum()):>7,} {int(grp['Gaps'].sum()):>6,} "
              f"{grp['NullClose'].sum():>9,} {med:>8.1f}%")

    print()
    print("=" * 78)
    print("SYMBOLS WITH UNADJUSTED PRICE BREAKS  (|adj log return| > %.0f%%)" % (JUMP * 100))
    print("=" * 78)
    jumped = card[card["Jumps"] > 0].sort_values("Jumps", ascending=False)
    print(f"{'Symbol':14s} {'Class':8s} {'Jumps':>6s} {'Records':>9s} {'ZeroVol':>8s} "
          f"{'Frozen':>7s} {'Clean%':>7s}")
    for _, r in jumped.head(25).iterrows():
        print(f"{r['Symbol']:14s} {r['Class']:8s} {r['Jumps']:>6,} {r['Records']:>9,} "
              f"{r['ZeroVol']:>8,} {r['FrozenBars']:>7,} {r['CleanFraction']*100:>6.1f}%")
    print(f"\ntotal symbols with breaks: {len(jumped)}  "
          f"(ETF {int((jumped['Class']=='ETF').sum())}, "
          f"EQUITY {int((jumped['Class']=='EQUITY').sum())})")

    print()
    print("=" * 78)
    print("WORST CLEAN FRACTION")
    print("=" * 78)
    worst = card.nsmallest(15, "CleanFraction")
    print(f"{'Symbol':14s} {'Class':8s} {'Clean%':>7s} {'ZeroVol':>8s} {'Frozen':>7s} "
          f"{'Records':>9s}")
    for _, r in worst.iterrows():
        print(f"{r['Symbol']:14s} {r['Class']:8s} {r['CleanFraction']*100:>6.1f}% "
              f"{r['ZeroVol']:>8,} {r['FrozenBars']:>7,} {r['Records']:>9,}")

    print()
    print("=" * 78)
    print("SHORT HISTORY")
    print("=" * 78)
    for threshold in (250, 500, 1000):
        short = card[card["Records"] < threshold]
        print(f"  records < {threshold:>5,}: {len(short):>4,} symbols"
              f"  (ETF {int((short['Class']=='ETF').sum())}, "
              f"EQUITY {int((short['Class']=='EQUITY').sum())})")

    print()
    print("=" * 78)
    print("BACKTEST GATE PROPOSAL")
    print("=" * 78)
    reject = card[(card["Jumps"] > 0) | (card["NullClose"] > 0)
                  | (card["Records"] < MIN_RECORDS)]
    after = card.drop(reject.index)
    marginal = after[after["CleanFraction"] < MIN_CLEAN]
    safe = after[after["CleanFraction"] >= MIN_CLEAN]

    def summarise(label, part):
        if part.empty:
            print(f"{label:9s} 0 symbols")
            return
        print(f"{label:9s} {len(part):>4,} symbols "
              f"(ETF {int((part['Class']=='ETF').sum()):>3,}, "
              f"EQUITY {int((part['Class']=='EQUITY').sum()):>4,})  "
              f"median records {int(part['Records'].median()):,}")

    print(f"  rule: reject if any price break, any null close, or < {MIN_RECORDS} records")
    print(f"  rule: after that, safe if clean fraction >= {MIN_CLEAN:.3f}")
    print()
    summarise("REJECT", reject)
    summarise("MARGINAL", marginal)
    summarise("SAFE", safe)

    safe.to_csv(os.path.join(os.path.dirname(OUT), "backtest_safe_universe.csv"), index=False)
    print(f"\n  wrote {os.path.join(os.path.dirname(OUT), 'backtest_safe_universe.csv')}")


if __name__ == "__main__":
    main()