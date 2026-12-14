import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os, glob
from datetime import datetime, timedelta

# === Settings ==========================================================
DATA_DIR = r'E:\data\ohlcv\NSE'
STOCK_FILE = 'TATASTEEL.csv'          # pick one stock
LOOKBACK = 1                          # pivot window (1 = most pivots)
YEARS_BACK = 1                        # look back 1 year from latest date
# ===================================================================

# 1. Load data
fp = os.path.join(DATA_DIR, STOCK_FILE)
if not os.path.exists(fp):
    raise FileNotFoundError(f"{fp} not found")
df = pd.read_csv(fp)
# assume columns: Date, Open, High, Low, Close, Volume, Adj Close (maybe)
# find date column
date_col = 'Date' if 'Date' in df.columns else ('time' if 'time' in df.columns else df.columns[0])
df[date_col] = pd.to_datetime(df[date_col])
df = df.sort_values(date_col).reset_index(drop=True)

# Keep only last YEARS_BACK years
latest_date = df[date_col].max()
start_date = latest_date - pd.DateOffset(years=YEARS_BACK)
df_recent = df[df[date_col] >= start_date].reset_index(drop=True)

# 2. Detect pivots (window=1)
highs = []
lows = []
for i in range(1, len(df_recent)-1):
    curr = df_recent.iloc[i]['Adj Close']
    if curr > df_recent.iloc[i-1]['Adj Close'] and curr > df_recent.iloc[i+1]['Adj Close']:
        highs.append(i)
    if curr < df_recent.iloc[i-1]['Adj Close'] and curr < df_recent.iloc[i+1]['Adj Close']:
        lows.append(i)

# 3. Build label list H/L in chronological order
pivots = [(i, 'H', df_recent.iloc[i]['Adj Close']) for i in highs] + \
         [(i, 'L', df_recent.iloc[i]['Adj Close']) for i in lows]
pivots.sort(key=lambda x: x[0])  # sort by index
labels = []
last_h_idx = None
last_l_idx = None
for i, ptype, price in pivots:
    if ptype == 'H':
        if last_h_idx is None:
            labels.append('H')  # first high just labelled H
        else:
            # compare to previous high price
            if price > df_recent.iloc[last_h_idx]['Adj Close']:
                labels.append('H')  # higher high -> we label H (still H)
            else:
                labels.append('L')  # lower high we label L (to allow H-L transitions)
        last_h_idx = i
    else:  # low
        if last_l_idx is None:
            labels.append('L')
        else:
            if price < df_recent.iloc[last_l_idx]['Adj Close']:
                labels.append('L')  # lower low
            else:
                labels.append('H')  # higher low we label H to allow H-L
        last_l_idx = i

# 4. Count HH-HL transitions (H followed by L)
transitions_HL = 0
for i in range(len(labels)-1):
    if labels[i] == 'H' and labels[i+1] == 'L':
        transitions_HL += 1

# 5. Plot
plt.figure(figsize=(12,6))
plt.plot(df_recent[date_col], df_recent['Adj Close'], label='Adj Close', color='k')
# mark pivots
for idx in highs:
    plt.plot(df_recent.iloc[idx][date_col], df_recent.iloc[idx]['Adj Close'], '^', color='red', markersize=6)
for idx in lows:
    plt.plot(df_recent.iloc[idx][date_col], df_recent.iloc[idx]['Adj Close'], 'v', color='green', markersize=6)

# highlight the H->L transitions
# find indices where labels[i]='H' and labels[i+1]='L'
# we need the pivot indices that correspond to those labels
# we can just mark all pivots, it's fine
plt.title(f'TATASTEEL - 1 Year Pivots (window={LOOKBACK})\nHH-HL transitions: {transitions_HL}')
plt.xlabel('Date')
plt.ylabel('Adj Close')
plt.legend()
plt.grid(True)
plt.tight_layout()
plot_path = os.path.join(os.getcwd(), 'tatasteel_pivots.png')
plt.savefig(plot_path)
plt.close()
print(f"Transitions H->L count: {transitions_HL}")
print(f"Plot saved to {plot_path}")