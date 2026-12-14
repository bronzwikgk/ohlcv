import pandas as pd
import numpy as np
import os
import glob

# Settings
data_dir = r'E:\data\ohlcv\NSE'
lookback = 2
forward = 2
window = 1  # CHANGED from 2 to 1

# Get first 10 CSV files (same stocks as before for comparison)
all_csv = glob.glob(os.path.join(data_dir, '*.csv'))
selected_stocks = [os.path.basename(f) for f in all_csv[:10]]

print(f"Testing {len(selected_stocks)} stocks with lookback={lookback}, forward={forward}, pivot window={window}")
print("="*80)

results = []

for stock_file in selected_stocks:
    fp = os.path.join(data_dir, stock_file)
    if not os.path.exists(fp):
        print(f"Skipping {stock_file}: not found")
        continue
    
    try:
        df = pd.read_csv(fp)
        # Take last 90 rows (approx 3 months recent data, same as before)
        df_take = df.tail(90)
        
        if len(df_take) < 30:
            print(f"  {stock_file}: insufficient data ({len(df_take)} rows)")
            continue
        
        # PIVOT DETECTION with window=1
        highs = []
        lows = []
        for i in range(1, len(df_take) - 1):  # window=1: start at 1, not 2
            curr = df_take.iloc[i]['Adj Close']
            # window=1: only check 1 bar before and 1 bar after
            if curr > df_take.iloc[i-1]['Adj Close'] and curr > df_take.iloc[i+1]['Adj Close']:
                highs.append(i)
            if curr < df_take.iloc[i-1]['Adj Close'] and curr < df_take.iloc[i+1]['Adj Close']:
                lows.append(i)
        
        # Detect basic patterns HH/HL/LH/LL
        pattern_counts = {'HH': 0, 'HL': 0, 'LH': 0, 'LL': 0}
        
        # Check for HH: two consecutive higher highs
        for i in range(len(highs) - 1):
            h1 = highs[i]
            h2 = highs[i+1]
            if df_take.iloc[h2]['Adj Close'] > df_take.iloc[h1]['Adj Close']:
                pattern_counts['HH'] += 1
        
        # Check for LL: two consecutive lower lows
        for i in range(len(lows) - 1):
            l1 = lows[i]
            l2 = lows[i+1]
            if df_take.iloc[l2]['Adj Close'] < df_take.iloc[l1]['Adj Close']:
                pattern_counts['LL'] += 1
        
        # Check for HL and LH using all pivots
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
                    # High to high
                    if p2_price > p1_price:
                        pattern_counts['HH'] += 1
                    else:
                        pattern_counts['LH'] += 1
                elif not is_p1_high and not is_p2_high:
                    # Low to low
                    if p2_price < p1_price:
                        pattern_counts['LL'] += 1
                    else:
                        pattern_counts['LH'] += 1
                elif is_p1_high and not is_p2_high:
                    # High to low
                    if p2_price > p1_price:
                        pattern_counts['HL'] += 1
                    else:
                        pattern_counts['LL'] += 1
                elif not is_p1_high and is_p2_high:
                    # Low to high
                    if p2_price > p1_price:
                        pattern_counts['HL'] += 1
                    else:
                        pattern_counts['LH'] += 1
        
        # Determine chaotic patterns: count < 15% of total pivots (adjusted for window=1 having more pivots)
        total_pivots = len(highs) + len(lows)
        total_patterns = sum(pattern_counts.values())
        chaotic = {}
        for ptype, count in pattern_counts.items():
            # Adjusted threshold: window=1 has more pivots, so use 12% instead of 10%
            if total_pivots > 0 and count < max(1, total_pivots * 0.12):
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
            print(f"  Patterns stable")
        
    except Exception as e:
        print(f"Error with {stock_file}: {e}")

print("\n" + "="*80)
print("COMPARISON: window=2 vs window=1")
print("="*80)

# Original window=2 results (from earlier analysis)
window2_patterns = {
    'HH': 58, 'HL': 86, 'LH': 11, 'LL': 139, 'total': 294
}

# New window=1 results
window1_total = sum(r['total_patterns'] for r in results)
window1_counts = {'HH': 0, 'HL': 0, 'LH': 0, 'LL': 0}
for r in results:
    for ptype, count in r['pattern_counts'].items():
        window1_counts[ptype] += count

print(f"\nPattern counts:")
print(f"  window=2: HH={window2_patterns['HH']}, HL={window2_patterns['HL']}, LH={window2_patterns['LH']}, LL={window2_patterns['LL']} (total: {window2_patterns['total']})")
print(f"  window=1: HH={window1_counts['HH']}, HL={window1_counts['HL']}, LH={window1_counts['LH']}, LL={window1_counts['LL']} (total: {window1_total})")
print(f"\nIncrease factors:")
for ptype in ['HH', 'HL', 'LH', 'LL']:
    w2 = window2_patterns[ptype]
    w1 = window1_counts[ptype]
    factor = (w1 / w2 * 100) if w2 > 0 else 0
    print(f"  {ptype}: {factor:.1f}% increase")

# Summary
print(f"\nChaotic stocks:")
chaotic_storms = sum(1 for r in results if r['chaotic'])
print(f"  window=1: {chaotic_storms}/{len(results)} stocks have chaotic patterns")

print(f"\nAverage pivots per stock:")
avg_pivots_w1 = sum(r['total_pivots'] for r in results) / len(results) if results else 0
print(f"  window=1: {avg_pivots_w1:.1f} average pivots per stock")
print(f"  Estimate window=2: ~22 pivots per stock (from earlier analysis)")
print(f"  Increase: {((avg_pivots_w1 - 22)/22*100):.1f}% more pivots")