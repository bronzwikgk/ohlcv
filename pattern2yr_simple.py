import pandas as pd
import numpy as np
import os, glob
from collections import defaultdict, Counter

DATA_DIR = r'E:\data\ohlcv\NSE'
LOOKBACK = 1
TARGET = 'HHHLHLL'

# only first 30 stocks for speed
all_stocks = glob.glob(os.path.join(DATA_DIR, '*.csv'))[:30]
stock_counts = defaultdict(int)

for fp in all_stocks:
    try:
        df = pd.read_csv(fp)
        date_col = 'Date' if 'Date' in df.columns else ('time' if 'time' in df.columns else df.columns[0])
        df[date_col] = pd.to_datetime(df[date_col])
        df = df.sort_values(date_col).reset_index(drop=True)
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
        pivots = [(i,'H',df_recent.iloc[i]['Adj Close']) for i in highs] + [(i,'L',df_recent.iloc[i]['Adj Close']) for i in lows]
        pivots.sort(key=lambda x: x[0])
        labels = []
        last_high_idx = None
        last_low_idx = None
        for i, ptype, price in pivots:
            if ptype == 'H':
                if last_high_idx is None:
                    labels.append('HH')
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
        if len(labels) >= 6:
            for i in range(len(labels)-5):
                ws = ''.join(labels[i:i+6])
                if ws == TARGET:
                    stock_name = os.path.basename(fp)
                    stock_counts[stock_name] += 1
    except Exception as e:
        pass

print('Top stocks with', TARGET, 'pattern (last 2 years):')
for s, c in sorted(stock_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
    print(f'  {s}: {c}')
print('Total hits:', sum(stock_counts.values()))