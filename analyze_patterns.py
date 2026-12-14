import pandas as pd
import numpy as np
import os
import glob

# Settings
data_dir = r'E:\data\ohlcv\NSE'
lookback = 2
forward = 2

# Get first 10 CSV files
all_csv = glob.glob(os.path.join(data_dir, '*.csv'))
selected_stocks = [os.path.basename(f) for f in all_csv[:10]]

print(f"Testing {len(selected_stocks)} stocks with lookback={lookback}, forward={forward}")
print("="*80)

results = []

for stock_file in selected_stocks:
    fp = os.path.join(data_dir, stock_file)
    if not os.path.exists(fp):
        print(f"Skipping {stock_file}: not found")
        continue
    
    try:
        df = pd.read_csv(fp)
        # Take last portion of data (most recent - approx 3 months)
        df_take = df.tail(90)
        
        if len(df_take) < 30:
            print(f"  {stock_file}: insufficient data ({len(df_take)} rows)")
            continue
        
        # Simple pivot detection
        highs = []
        lows = []
        for i in range(2, len(df_take) - 2):
            curr = df_take.iloc[i]['Adj Close']
            if curr > df_take.iloc[i-1]['Adj Close'] and curr > df_take.iloc[i-2]['Adj Close'] and curr > df_take.iloc[i+1]['Adj Close'] and curr > df_take.iloc[i+2]['Adj Close']:
                highs.append(i)
            if curr < df_take.iloc[i-1]['Adj Close'] and curr < df_take.iloc[i-2]['Adj Close'] and curr < df_take.iloc[i+1]['Adj Close'] and curr < df_take.iloc[i+2]['Adj Close']:
                lows.append(i)
        
        # Detect basic patterns
        pattern_counts = {'HH': 0, 'HL': 0, 'LH': 0, 'LL': 0}
        
        # Check for HH pattern: two consecutive higher highs
        for i in range(len(highs) - 1):
            h1 = highs[i]
            h2 = highs[i+1]
            if df_take.iloc[h2]['Adj Close'] > df_take.iloc[h1]['Adj Close']:
                pattern_counts['HH'] += 1
        
        # Check for LL pattern: two consecutive lower lows
        for i in range(len(lows) - 1):
            l1 = lows[i]
            l2 = lows[i+1]
            if df_take.iloc[l2]['Adj Close'] < df_take.iloc[l1]['Adj Close']:
                pattern_counts['LL'] += 1
        
        # Check for HL: high followed by higher low
        all_pivots = sorted(highs + lows)
        if len(all_pivots) > 1:
            for i in range(len(all_pivots) - 1):
                p1_idx = all_pivots[i]
                p2_idx = all_pivots[i+1]
                p1_price = df_take.iloc[p1_idx]['Adj Close']
                p2_price = df_take.iloc[p2_idx]['Adj Close']
                
                is_p1_high = p1_idx in highs
                is_p2_high = p2_idx in highs
                
                if is_p1_high and is_p2_high:
                    if p2_price > p1_price:
                        pattern_counts['HH'] += 1
                    else:
                        pattern_counts['LH'] += 1
                elif not is_p1_high and not is_p2_high:
                    if p2_price < p1_price:
                        pattern_counts['LL'] += 1
                    else:
                        pattern_counts['LH'] += 1
                elif is_p1_high and not is_p2_high:
                    if p2_price > p1_price:
                        pattern_counts['HL'] += 1
                    else:
                        pattern_counts['LL'] += 1
                elif not is_p1_high and is_p2_high:
                    if p2_price > p1_price:
                        pattern_counts['HL'] += 1
                    else:
                        pattern_counts['LH'] += 1
        
        # Determine chaotic patterns: count < 10% of total pivots
        total_pivots = len(highs) + len(lows)
        total_patterns = sum(pattern_counts.values())
        chaotic = {}
        for ptype, count in pattern_counts.items():
            if total_pivots > 0 and count < max(1, total_pivots * 0.1):
                chaotic[ptype] = count
        
        results.append({
            'stock': stock_file,
            'total_pivots': total_pivots,
            'pattern_counts': pattern_counts,
            'total_patterns': total_patterns,
            'chaotic': list(chaotic.keys()) if chaotic else [],
            'data_points': len(df_take)
        })
        
        print(f"\n{stock_file}:")
        print(f"  Data: {len(df_take)} rows | Pivots: {total_pivots}")
        print(f"  HH={pattern_counts['HH']}, HL={pattern_counts['HL']}, LH={pattern_counts['LH']}, LL={pattern_counts['LL']}")
        if chaotic:
            print(f"  Chaotic: {chaotic}")
        else:
            print(f"  Patterns relatively stable")
        
    except Exception as e:
        print(f"Error with {stock_file}: {e}")

print("\n" + "="*80)
print("SUMMARY ACROSS STOCKS")
print("="*80)

total_counts = {'HH': 0, 'HL': 0, 'LH': 0, 'LL': 0}
chaotic_stocks = 0
for r in results:
    for ptype, count in r['pattern_counts'].items():
        total_counts[ptype] += count
    if r['chaotic']:
        chaotic_stocks += 1

print(f"\nTotal patterns across {len(results)} stocks:")
print(f"  HH (Higher High): {total_counts['HH']}")
print(f"  HL (Higher Low): {total_counts['HL']}")
print(f"  LH (Lower High): {total_counts['LH']}")
print(f"  LL (Lower Low): {total_counts['LL']}")
print(f"\nStocks with chaotic (random) patterns: {chaotic_stocks}/{len(results)}")

# Statistical notes
print("\nStatistical techniques:")
print("  1. Normal distribution test: Shapiro-Wilk on pattern sequences")
print("  2. Autocorrelation: Durbin-Watson test for randomness")
print("  3. Chi-square test: pattern frequency vs expected random")
print("  4. Hurst exponent: determine if time series is persistent, random, or mean-reverting")
print("  4. Hidden Markov Models: identify hidden states in pattern sequences")