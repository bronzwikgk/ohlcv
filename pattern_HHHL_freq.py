import pandas as pd
import numpy as np
import os, glob
from collections import defaultdict, Counter

DATA_DIR = r'E:\data\ohlcv\NSE'
# Use window=1 for more pivots
LOOKBACK = 1
TARGET_TRANSITION = "HH-HL"  # we look for HH followed by HL

all_stocks = glob.glob(os.path.join(DATA_DIR, '*.csv'))[:50]  # first 50 for speed
transition_counts = defaultdict(int)
total_pairs = 0

for fp in all_stocks:
    try:
        df = pd.read_csv(fp)
        date_col = 'Date' if 'Date' in df.columns else ('time' if 'time' in df.columns else df.columns[0])
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).reset_index(drop=True)
        # keep last 2 years
        latest_date = df[date_col].max()
        two_years_ago = latest_date - pd.DateOffset(years=2)
        df_recent = df[df[date_col] >= two_years_ago].reset_index(drop=True)
        if len(df_recent) < 50:
            continue
        # pivot detection window=1
        highs, lows = [], []
        for i in range(1, len(df_recent)-1):
            curr = df_recent.iloc[i]['Adj Close']
            if curr > df_recent.iloc[i-1]['Adj Close'] and curr > df_recent.iloc[i+1]['Adj Close']:
                highs.append(i)
            if curr < df_recent.iloc[i-1]['Adj Close'] and curr < df_recent.iloc[i+1]['Adj Close']:
                lows.append(i)
        # label pivots
        pivots = [(i,'H',df_recent.iloc[i]['Adj Close']) for i in highs] + \
                 [(i,'L',df_recent.iloc[i]['Adj Close']) for i in lows]
        pivots.sort(key=lambda x: x[0])
        labels = []
        last_high_idx = None
        last_low_idx = None
        for i, ptype, price in pivots:
            if ptype == 'H':
                if last_high_idx is None:
                    labels.append('HH')  # first high labeled HH
                else:
                    if price > df_recent.iloc[last_high_idx]['Adj Close']:
                        labels.append('HH')
                    else:
                        labels.append('LH')
                last_high_idx = i
            else:
                if last_low_idx is None:
                    labels.append('LL')
                else:
                    if price < df_recent.iloc[last_low_idx]['Adj Close']:
                        labels.append('LL')
                    else:
                        labels.append('LH')
                last_low_idx = i
        # count transitions between consecutive labels
        if len(labels) >= 2:
            for i in range(len(labels)-1):
                a = labels[i]
                b = labels[i+1]
                transition = f"{a}-{b}"
                transition_counts[transition] += 1
                total_pairs += 1
    except Exception as e:
        pass

# Output results
print("Transition counts (HH-HL, HH-LH, etc.):")
# We are interested in HH-HL
target = "HH-HL"
count_hl = transition_counts.get(target, 0)
print(f"  {target}: {count_hl}")
print(f"  Total transition pairs: {total_pairs}")
# Also show all transitions for context
print("\nAll transition counts:")
for t in sorted(transition_counts.keys()):
    print(f"  {t}: {transition_counts[t]}")
# Frequency per stock (approx)
num_stocks_with_data = len([f for f in all_stocks if os.path.getsize(f) > 0])
print(f"\nFrequency: {count_hl} HH-HL transitions across {num_stocks_with_data} stocks")
print(f"  average per stock: {count_hl/num_stocks_with_data:.2f}")