import pandas as pd
import numpy as np
import os
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import euclidean_distances

data_dir = 'E:/data/ohlcv/NSE'
# Scan the basket we've been working with
basket = ['DIXON', 'KPITTECH', 'POLYCAB']
BLOCK_SIZE = 63

def get_pivots(close_series, pivot_len=1):
    ph = np.full(len(close_series), np.nan)
    pl = np.full(len(close_series), np.nan)
    for i in range(pivot_len, len(close_series) - pivot_len):
        if all(close_series.iloc[i] >= close_series.iloc[i-pivot_len:i]) and all(close_series.iloc[i] > close_series.iloc[i+1:i+pivot_len+1]):
            ph[i] = close_series.iloc[i]
        if all(close_series.iloc[i] <= close_series.iloc[i-pivot_len:i]) and all(close_series.iloc[i] < close_series.iloc[i+1:i+pivot_len+1]):
            pl[i] = close_series.iloc[i]
    return ph, pl

def calculate_oscillator(close, ph, pl):
    last_dir = 0
    last_px = np.nan
    last_idx = -1
    zz_points = []
    
    for i in range(len(close)):
        is_ph = not np.isnan(ph[i])
        is_pl = not np.isnan(pl[i])
        
        if is_ph:
            accepted = False
            is_rep = False
            if last_dir == 0 or 1 != last_dir:
                accepted = True
            elif ph[i] > last_px:
                is_rep = True
                accepted = True
                
            if accepted:
                if is_rep:
                    if zz_points and zz_points[-1]['dir'] == 1:
                        zz_points.pop()
                    last_px = ph[i]
                    last_idx = i
                else:
                    last_px = ph[i]
                    last_dir = 1
                    last_idx = i
                zz_points.append({'idx': last_idx, 'px': last_px, 'dir': 1})
                    
        if is_pl:
            accepted = False
            is_rep = False
            if last_dir == 0 or -1 != last_dir:
                accepted = True
            elif pl[i] < last_px:
                is_rep = True
                accepted = True
                
            if accepted:
                if is_rep:
                    if zz_points and zz_points[-1]['dir'] == -1:
                        zz_points.pop()
                    last_px = pl[i]
                    last_idx = i
                else:
                    last_px = pl[i]
                    last_dir = -1
                    last_idx = i
                zz_points.append({'idx': last_idx, 'px': last_px, 'dir': -1})
    return zz_points

all_blocks_features = []

for symbol in basket:
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    if not os.path.exists(file_path): continue
    
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    
    ph, pl = get_pivots(df['close'], pivot_len=1)
    all_zz_points = calculate_oscillator(df['close'], ph, pl)
    
    # Process blocks
    for i in range(len(df) - BLOCK_SIZE, -1, -BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE]
        if len(block) < 50: continue
        
        block_start = block.index[0]
        block_end = block.index[-1]
        
        # Legs inside this block
        block_legs = []
        for j in range(len(all_zz_points) - 1):
            pt1 = all_zz_points[j]
            pt2 = all_zz_points[j+1]
            
            # If the leg crosses into our block in any way
            if (pt1['idx'] >= block_start and pt1['idx'] <= block_end) or (pt2['idx'] >= block_start and pt2['idx'] <= block_end):
                dur = pt2['idx'] - pt1['idx']
                amp = abs(pt2['px'] - pt1['px']) / pt1['px'] * 100.0
                block_legs.append((dur, amp))
                
        if len(block_legs) < 2:
            continue
            
        durations = [x[0] for x in block_legs]
        amplitudes = [x[1] for x in block_legs]
        
        all_blocks_features.append({
            'symbol': symbol,
            'start_date': block['date'].iloc[0].strftime('%Y-%m-%d'),
            'end_date': block['date'].iloc[-1].strftime('%Y-%m-%d'),
            'mean_duration': np.mean(durations),
            'mean_amplitude': np.mean(amplitudes),
            'leg_count': len(block_legs)
        })

df_features = pd.DataFrame(all_blocks_features)

# Define 3 distinctly different Templates
templates = pd.DataFrame([
    # Template 1: Very choppy, lots of legs, tiny moves, very short duration
    {'name': 'Choppy Noise (Mean-Reverting)', 'mean_duration': 2.0, 'mean_amplitude': 1.5, 'leg_count': 30},
    
    # Template 2: Clean sweeping trends, fewer legs, massive moves, long duration
    {'name': 'Clean Trending (Smooth)', 'mean_duration': 10.0, 'mean_amplitude': 12.0, 'leg_count': 6},
    
    # Template 3: Violent expansion, tight choppy duration but huge amplitude swings
    {'name': 'Violent Chop (High Volatility)', 'mean_duration': 3.0, 'mean_amplitude': 6.0, 'leg_count': 20}
])

# Normalize features so duration (days) and amplitude (%) scale equally in distance calculations
scaler = StandardScaler()
X = df_features[['mean_duration', 'mean_amplitude', 'leg_count']].values
scaler.fit(X)
X_scaled = scaler.transform(X)

X_templates = scaler.transform(templates[['mean_duration', 'mean_amplitude', 'leg_count']].values)

# Calculate distance from every block to the 3 templates
distances = euclidean_distances(X_templates, X_scaled)

with open('E:/github/ohlcv/template_results.md', 'w') as f:
    f.write("# Volatility Template Matching Results\n\n")
    f.write("We scanned all historical 3-month blocks for DIXON, KPITTECH, and POLYCAB, extracting their Volatility Signatures (Mean Amplitude, Mean Duration, and Number of Legs). We then matched them against 3 idealized templates using Euclidean Distance.\n\n")
    
    for i, template in templates.iterrows():
        f.write(f"### Template: {template['name']}\n")
        f.write(f"**Target Profile** -> Duration: `{template['mean_duration']:.1f} days` | Amplitude: `{template['mean_amplitude']:.1f}%` | Total Legs: `{template['leg_count']}`\n\n")
        
        # Get top 3 closest blocks
        top_indices = np.argsort(distances[i])[:3]
        for rank, idx in enumerate(top_indices):
            match = df_features.iloc[idx]
            f.write(f"**Match #{rank+1}: {match['symbol']}** ({match['start_date']} to {match['end_date']})\n")
            f.write(f"* Actual Profile: Duration: {match['mean_duration']:.1f} days | Amplitude: {match['mean_amplitude']:.1f}% | Total Legs: {match['leg_count']}\n")
            f.write(f"* Distance Score: {distances[i][idx]:.2f} *(lower is better)*\n\n")
        f.write("---\n\n")

print("Templates matched and results saved!")
