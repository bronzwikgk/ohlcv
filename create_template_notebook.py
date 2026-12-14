import nbformat as nbf
import os

nb = nbf.v4.new_notebook()

code_setup = '''
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import seaborn as sns
from sklearn.preprocessing import StandardScaler
from sklearn.metrics.pairwise import euclidean_distances

data_dir = 'E:/data/ohlcv/NSE'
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
    
    leg_start_px = np.full(len(close), np.nan)
    leg_end_px = np.full(len(close), np.nan)
    current_leg_start_px = np.nan
    current_leg_end_px = np.nan
    pos_osc = np.zeros(len(close))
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
                if not np.isnan(last_px) and last_dir == -1:
                    current_leg_start_px = last_px
                    current_leg_end_px = ph[i]
                if is_rep:
                    if zz_points and zz_points[-1]['dir'] == 1: zz_points.pop()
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
                if not np.isnan(last_px) and last_dir == 1:
                    current_leg_start_px = last_px
                    current_leg_end_px = pl[i]
                if is_rep:
                    if zz_points and zz_points[-1]['dir'] == -1: zz_points.pop()
                    last_px = pl[i]
                    last_idx = i
                else:
                    last_px = pl[i]
                    last_dir = -1
                    last_idx = i
                zz_points.append({'idx': last_idx, 'px': last_px, 'dir': -1})
                    
        leg_start_px[i] = current_leg_start_px
        leg_end_px[i] = current_leg_end_px
        
        if not np.isnan(current_leg_start_px) and not np.isnan(current_leg_end_px):
            leg_mid = (current_leg_start_px + current_leg_end_px) / 2.0
            if leg_mid != 0:
                pos_raw = ((close.iloc[i] - leg_mid) / leg_mid) * 100.0
                pos_osc[i] = max(-100.0, min(100.0, pos_raw))
            else:
                pos_osc[i] = 0.0
                
    return pos_osc, zz_points

def calculate_roc(close, period=3): return close.pct_change(periods=period) * 100.0
def calculate_atr_pct(high, low, close, period=14):
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    return (atr / close) * 100.0

def plot_block(block, zz_points, pos_osc, symbol, full_dates, distance=0):
    fig, (ax1, ax2, ax3, ax4) = plt.subplots(4, 1, figsize=(14, 14), gridspec_kw={'height_ratios': [3, 1, 1, 1]}, sharex=True)
    dates = block['date'].values
    
    ax1.plot(dates, block['close'], color='black', alpha=0.5, label='Close Price')
    zz_dates, zz_pxs = [], []
    peak_id, valley_id = 1, 1
    
    for pt in zz_points:
        idx, px, direction = pt['idx'], pt['px'], pt['dir']
        pt_date = full_dates[idx]
        zz_dates.append(pt_date)
        zz_pxs.append(px)
        
        is_visible = dates[0] <= pt_date <= dates[-1]
        if direction == 1 and is_visible:
            ax1.scatter(pt_date, px, color='red', marker='v', s=100, zorder=5)
            ax1.annotate(f"H{peak_id}", (pt_date, px), xytext=(0, 10), textcoords='offset points', ha='center', color='red', weight='bold')
            peak_id += 1
        elif direction == -1 and is_visible:
            ax1.scatter(pt_date, px, color='green', marker='^', s=100, zorder=5)
            ax1.annotate(f"L{valley_id}", (pt_date, px), xytext=(0, -15), textcoords='offset points', ha='center', color='green', weight='bold')
            valley_id += 1
            
    if len(zz_dates) > 1:
        ax1.plot(zz_dates, zz_pxs, color='blue', linestyle='--', alpha=0.8, linewidth=2, label='ZigZag Leg')
        
    ax1.set_title(f"{symbol} MATCH (Dist: {distance:.2f}) | {np.datetime_as_string(dates[0], unit='D')} to {np.datetime_as_string(dates[-1], unit='D')}")
    ax1.set_xlim(dates[0], dates[-1])
    ax1.grid(True, alpha=0.3)
    
    ax2.plot(dates, pos_osc, color='blue', linewidth=2, label='Position in Leg %')
    ax2.axhline(0, color='gray', linestyle=':', linewidth=1.5)
    y_min, y_max = ax2.get_ylim()
    y_abs_max = max(abs(y_min), abs(y_max))
    y_abs_max = y_abs_max * 1.1 if y_abs_max > 0 else 1.0
    ax2.set_ylim(-y_abs_max, y_abs_max)
    ax2.set_ylabel("Pivot Osc %")
    ax2.grid(True, alpha=0.3)
    
    ax3.plot(dates, block['roc_3'], color='purple', linewidth=2, label='3-Day ROC %')
    ax3.axhline(0, color='gray', linestyle=':', linewidth=1.5)
    ax3.set_ylabel("ROC %")
    ax3.grid(True, alpha=0.3)
    
    ax4.plot(dates, block['atr_pct_14'], color='darkorange', linewidth=2, label='14-Day ATR %')
    ax4.set_ylabel("ATR %")
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()
'''

code_extract = '''
# 1. Process dataset and build Block Feature Matrix
symbol_data = {}
all_blocks_features = []

for symbol in basket:
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    if not os.path.exists(file_path): continue
    
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    
    df['roc_3'] = calculate_roc(df['close'], period=3)
    df['atr_pct_14'] = calculate_atr_pct(df['high'], df['low'], df['close'], period=14)
    
    ph, pl = get_pivots(df['close'], pivot_len=1)
    pos_osc, all_zz_points = calculate_oscillator(df['close'], ph, pl)
    
    symbol_data[symbol] = {
        'df': df,
        'pos_osc': pos_osc,
        'all_zz_points': all_zz_points
    }
    
    for i in range(len(df) - BLOCK_SIZE, -1, -BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE]
        if len(block) < 50: continue
        
        block_start = block.index[0]
        block_end = block.index[-1]
        
        block_legs = []
        for j in range(len(all_zz_points) - 1):
            pt1 = all_zz_points[j]
            pt2 = all_zz_points[j+1]
            if (pt1['idx'] >= block_start and pt1['idx'] <= block_end) or (pt2['idx'] >= block_start and pt2['idx'] <= block_end):
                dur = pt2['idx'] - pt1['idx']
                amp = abs(pt2['px'] - pt1['px']) / pt1['px'] * 100.0
                block_legs.append((dur, amp))
                
        if len(block_legs) < 2: continue
            
        durations = [x[0] for x in block_legs]
        amplitudes = [x[1] for x in block_legs]
        
        all_blocks_features.append({
            'symbol': symbol,
            'i': i,
            'start_idx': block_start,
            'end_idx': block_end,
            'mean_duration': np.mean(durations),
            'mean_amplitude': np.mean(amplitudes),
            'leg_count': len(block_legs)
        })

df_features = pd.DataFrame(all_blocks_features)

scaler = StandardScaler()
X = df_features[['mean_duration', 'mean_amplitude', 'leg_count']].values
scaler.fit(X)
X_scaled = scaler.transform(X)

def match_and_plot(template_vec, name):
    print(f"==================================================")
    print(f"### TEMPLATE FILTER: {name}")
    print(f"Target -> Duration: {template_vec[0]:.1f} | Amplitude: {template_vec[1]:.1f} | Legs: {template_vec[2]}")
    print(f"==================================================\\n")
    
    X_target = scaler.transform([template_vec])
    distances = euclidean_distances(X_target, X_scaled)[0]
    
    top_indices = np.argsort(distances)[:3]
    
    for rank, idx in enumerate(top_indices):
        match = df_features.iloc[idx]
        sym = match['symbol']
        dist = distances[idx]
        
        print(f"\\n---> MATCH #{rank+1}: {sym} (Distance: {dist:.2f})")
        print(f"Profile -> Duration: {match['mean_duration']:.1f} | Amplitude: {match['mean_amplitude']:.1f} | Legs: {match['leg_count']}")
        
        # Plot it
        s_data = symbol_data[sym]
        df = s_data['df']
        all_zz = s_data['all_zz_points']
        pos_osc = s_data['pos_osc']
        
        block = df.iloc[match['i'] : match['i'] + BLOCK_SIZE]
        b_start = block.index[0]
        b_end = block.index[-1]
        
        past = [pt for pt in all_zz if pt['idx'] < b_start]
        block_zz = [past[-1]] if past else []
        block_zz.extend([pt for pt in all_zz if b_start <= pt['idx'] <= b_end])
        future = [pt for pt in all_zz if pt['idx'] > b_end]
        if future: block_zz.append(future[0])
            
        b_pos_osc = pos_osc[b_start : b_end + 1]
        
        plot_block(block, block_zz, b_pos_osc, sym, df['date'].values, distance=dist)
'''

# Template 1
t1 = "match_and_plot([2.0, 1.5, 30], 'Choppy Noise (Mean-Reverting)')"
# Template 2
t2 = "match_and_plot([10.0, 12.0, 6], 'Clean Trending (Smooth)')"
# Template 3
t3 = "match_and_plot([3.0, 6.0, 20], 'Violent Chop (High Volatility)')"

nb['cells'] = [
    nbf.v4.new_markdown_cell("# Volatility Template Matching"),
    nbf.v4.new_code_cell(code_setup),
    nbf.v4.new_code_cell(code_extract),
    nbf.v4.new_markdown_cell("## Template 1: Choppy Noise\\nThis filter searches for blocks with a massive number of tiny 1-2% swings over short durations."),
    nbf.v4.new_code_cell(t1),
    nbf.v4.new_markdown_cell("## Template 2: Clean Trending\\nThis filter searches for blocks with very few swings, but massive 12%+ amplitudes over sustained durations."),
    nbf.v4.new_code_cell(t2),
    nbf.v4.new_markdown_cell("## Template 3: Violent Chop\\nThis filter searches for tight duration but huge 6% volatile swings."),
    nbf.v4.new_code_cell(t3)
]

with open('E:/github/ohlcv/notebooks/template_matching.ipynb', 'w') as f:
    nbf.write(nb, f)
