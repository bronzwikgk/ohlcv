import pandas as pd
import numpy as np
import os, glob
from collections import defaultdict

# ------------------------------------------------------------------
# 1.  Settings
# ------------------------------------------------------------------
DATA_DIR = r'E:\data\ohlcv\NSE'          # your NSE OHLCV folder
LOOKBACK = 2                           # pivot window (2 = smoother)
FORWARD  = 2                           # not used in count but kept for consistency
TARGET   = "HHHLHLL"                     # the 6‑letter pattern you are after
# Two‑year window: we will look at the most recent 2 years from the latest date in each file.
# ------------------------------------------------------------------

def get_pivots(df, window):
    """Return lists of indices where a pivot high or low forms."""
    highs, lows = [], []
    for i in range(window, len(df) - window):
        curr = df.iloc[i]['Adj Close']
        # pivot high
        if all(curr > df.iloc[i-j]['Adj Close'] for j in range(1, window+1)) and \
           all(curr > df.iloc[i+j]['Adj Close'] for j in range(1, window+1)):
            highs.append(i)
        # pivot low
        if all(curr < df.iloc[i-j]['Adj Close'] for j in range(1, window+1)) and \
           all(curr < df.iloc[i+j]['Adj Close'] for j in range(1, window+1)):
            lows.append(i)
    return highs, lows


def classify_pivot(prices, idx, prev_idx, is_high):
    """Return 'HH','HL','LH','LL' for a pivot given the previous pivot of the same kind."""
    if is_high:
        if prices[idx] > prices[prev_idx]:
            return 'HH'
        else:
            return 'LH'
    else:   # low
        if prices[idx] < prices[prev_idx]:
            return 'LL'
        else:
            return 'LH'      # a higher low after a low is technically an LH (rare)


def detect_pattern(prices, pivots_high, pivots_low, window):
    """Build a single list of labels ('HH','HL','LH','LL') in chronological order."""
    # Merge all pivots sorted by index
    pivots = [(i, 'H', df.iloc[i]['Adj Close']) for i in pivots_high] + \
             [(i, 'L', df.iloc[i]['Adj Close']) for i in pivots_low]
    pivots.sort(key=lambda x: x[0])          # sort by time

    labels = []
    last_high_idx = None
    last_low_idx  = None

    for i, ptype, price in pivots:
        if ptype == 'H':                      # pivot high
            if last_high_idx is None:
                labels.append('HH')           # first high – label it HH for convenience
            else:
                labels.append(classify_pivot('H', i, last_high_idx, True))
            last_high_idx = i
        else:                                 # pivot low
            if last_low_idx is None:
                labels.append('LL')           # first low – label LL for convenience
            else:
                labels.append(classify_pivot('L', i, last_low_idx, False))
            last_low_idx = i

    return labels


# ------------------------------------------------------------------
# 2.  Scan every stock and count the target sequence over the last 2 years
# ------------------------------------------------------------------
stock_counts = defaultdict(int)          # stock -> how many times pattern found
all_stocks   = glob.glob(os.path.join(DATA_DIR, '*.csv'))

# Determine the overall latest date across all files to compute “last 2 years” cutoff
# We'll compute per‑file latest date instead, to keep it simple.
for fp in all_stocks:
    try:
        df = pd.read_csv(fp)
        # Assume date column named 'Date'; if not, try 'time' or first column
        date_col = 'Date' if 'Date' in df.columns else ('time' if 'time' in df.columns else df.columns[0])
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).reset_index(drop=True)

        # Keep only the last 2 years of data
        latest_date = df[date_col].max()
        two_years_ago = latest_date - pd.DateOffset(years=2)
        df_recent = df[df[date_col] >= two_years_ago].reset_index(drop=True)

        if len(df_recent) < 50:          # skip if too little data
            continue

        # ------- pivot detection -------
        highs, lows = get_pivots(df_recent, LOOKBACK)

        # ------- label each pivot -------
        labels = detect_pattern(df_recent['Adj Close'].values, highs, lows, LOOKBACK)

        # ------- slide a 6‑window and look for TARGET -------
        if len(labels) >= 6:
            for i in range(len(labels) - 5):
                window_seq = ''.join(labels[i:i+6])
                if window_seq == TARGET:
                    stock_name = os.path.basename(fp)
                    stock_counts[stock_name] += 1
    except Exception as e:
        # ignore files that can’t be processed
        pass

# ------------------------------------------------------------------
# 3.  Summarise results
# ------------------------------------------------------------------
# 3a – stocks with the highest frequency
top_stocks = sorted(stock_counts.items(), key=lambda x: x[1], reverse=True)[:10]

print(f"\nTop 10 stocks with '{TARGET}' pattern occurrences (last 2 years):")
for s, c in top_stocks:
    print(f"  {s:<20} : {c} occurrence(s)")

# 3b – overall frequency
total_trades = sum(stock_counts.values())
total_stocks_analyzed = len([f for f in all_stocks if os.path.getsize(f) > 0])
print(f"\nOverall frequency (last 2 years):")
print(f"  Total stocks scanned : {total_stocks_analyzed}")
print(f"  Total pattern hits   : {total_trades}")
print(f"  Frequency (hits / stock) : {total_trades/total_stocks_analyzed:.4f}")

# 3c – simple breakdown by pattern type (how many HH, HL, etc. were seen overall)
# We'll just re‑run a quick count on the first stock to illustrate
# (optional)
print("\n(Optional) Pattern type counts on a sample stock (first file):")
# re‑process first file for type counts
if all_stocks:
    fp = all_stocks[0]
    df = pd.read_csv(fp)
    date_col = 'Date' if 'Date' in df.columns else ('time' if 'time' in df.columns else df.columns[0])
    df[date_col] = pd.to_datetime(df[date_col])
    latest_date = df[date_col].max()
    two_years_ago = latest_date - pd.DateOffset(years=2)
    df_recent = df[df[date_col] >= two_years_ago].reset_index(drop=True)
    highs, lows = get_pivots(df_recent, LOOKBACK)
    labels = detect_pattern(df_recent['Adj Close'].values, highs, lows, LOOKBACK)
    # count each label
    from collections import Counter
    lbl_counts = Counter(labels)
    for k in ['HH','HL','LH','LL']:
        print(f"  {k}: {lbl_counts.get(k, 0)}")