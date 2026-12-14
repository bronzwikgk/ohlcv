import nbformat as nbf
import os

nb = nbf.v4.new_notebook()

code_setup = '''
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import seaborn as sns

data_dir = 'E:/data/ohlcv/NSE'
basket = [f.replace('.csv', '') for f in os.listdir(data_dir) if f.endswith('.csv')][:20]
BLOCK_SIZE = 42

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
    pos_osc = np.zeros(len(close))
    zz_points = []
    
    current_leg_start_px = np.nan
    current_leg_end_px = np.nan
    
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
                    
        if not np.isnan(current_leg_start_px) and not np.isnan(current_leg_end_px):
            leg_mid = (current_leg_start_px + current_leg_end_px) / 2.0
            if leg_mid != 0:
                pos_raw = ((close.iloc[i] - leg_mid) / leg_mid) * 100.0
                pos_osc[i] = max(-100.0, min(100.0, pos_raw))
            else:
                pos_osc[i] = 0.0
                
    return pos_osc, zz_points

def calculate_atr_pct(high, low, close, period=14):
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    return (atr / close) * 100.0

def plot_block(block, zz_points, pos_osc, symbol, full_dates, regime_name, description):
    fig = plt.figure(figsize=(16, 13))
    gs = fig.add_gridspec(3, 3, height_ratios=[3, 1, 1.5])
    
    ax1 = fig.add_subplot(gs[0, :])
    ax2 = fig.add_subplot(gs[1, :], sharex=ax1)
    ax3 = fig.add_subplot(gs[2, 0])
    ax4 = fig.add_subplot(gs[2, 1])
    ax5 = fig.add_subplot(gs[2, 2])
    
    dates = block['date'].values
    
    # Ax1: Price and ZigZag
    ax1.plot(dates, block['close'], color='black', alpha=0.5, label='Close Price')
    zz_dates, zz_pxs, leg_lengths = [], [], []
    
    for i, pt in enumerate(zz_points):
        idx, px, direction = pt['idx'], pt['px'], pt['dir']
        pt_date = full_dates[idx]
        zz_dates.append(pt_date)
        zz_pxs.append(px)
        
        # Calculate leg length (duration in days)
        if i > 0:
            prev_idx = zz_points[i-1]['idx']
            leg_lengths.append(idx - prev_idx)
        
        is_visible = dates[0] <= pt_date <= dates[-1]
        if direction == 1 and is_visible:
            ax1.scatter(pt_date, px, color='red', marker='v', s=100, zorder=5)
        elif direction == -1 and is_visible:
            ax1.scatter(pt_date, px, color='green', marker='^', s=100, zorder=5)
            
    if len(zz_dates) > 1:
        ax1.plot(zz_dates, zz_pxs, color='blue', linestyle='--', alpha=0.8, linewidth=2, label='ZigZag Leg')
        
    ax1.set_title(f"{regime_name} | {symbol} | {np.datetime_as_string(dates[0], unit='D')} to {np.datetime_as_string(dates[-1], unit='D')}\\n{description}", fontsize=14, weight='bold')
    ax1.grid(True, alpha=0.3)
    
    # Ax2: Pivot Oscillator
    ax2.plot(dates, pos_osc, color='blue', linewidth=2, label='Position in Leg %')
    ax2.axhline(0, color='gray', linestyle=':', linewidth=1.5)
    y_min, y_max = ax2.get_ylim()
    y_abs_max = max(abs(y_min), abs(y_max)) * 1.1
    if y_abs_max > 0: ax2.set_ylim(-y_abs_max, y_abs_max)
    ax2.set_ylabel("Pivot Osc %")
    ax2.grid(True, alpha=0.3)
    
    # Ax3: Distribution of Leg Lengths
    if len(leg_lengths) > 1:
        sns.histplot(leg_lengths, kde=True, ax=ax3, color='purple', bins=max(3, len(set(leg_lengths))))
        ax3.set_xlabel("Leg Length (Days)")
        ax3.set_ylabel("Frequency")
        ax3.set_title("Leg Length Distribution")
    else:
        ax3.text(0.5, 0.5, 'Not enough legs', ha='center', va='center')
        ax3.set_axis_off()
        
    # Ax4: 1-Day ROC Distribution
    roc_1 = (block['close'].pct_change() * 100.0).dropna()
    if len(roc_1) > 1:
        sns.histplot(roc_1, kde=True, ax=ax4, color='orange')
        ax4.set_xlabel("1-Day ROC %")
        ax4.set_ylabel("Frequency")
        ax4.set_title("1-Day ROC")
    
    # Ax5: 3-Day ROC Distribution
    roc_3 = (block['close'].pct_change(3) * 100.0).dropna()
    if len(roc_3) > 1:
        sns.histplot(roc_3, kde=True, ax=ax5, color='teal')
        ax5.set_xlabel("3-Day ROC %")
        ax5.set_ylabel("Frequency")
        ax5.set_title("3-Day ROC")
    
    plt.tight_layout()
    plt.show()
'''

code_extract = '''
symbol_data = {}
all_blocks_features = []

for symbol in basket:
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    if not os.path.exists(file_path): continue
    
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    if 'time' in df.columns: df.rename(columns={'time': 'date'}, inplace=True)
    df['date'] = pd.to_datetime(df['date'])
    
    df['atr_pct'] = calculate_atr_pct(df['high'], df['low'], df['close'])
    
    ph, pl = get_pivots(df['close'], pivot_len=1)
    pos_osc, all_zz_points = calculate_oscillator(df['close'], ph, pl)
    
    symbol_data[symbol] = {'df': df, 'pos_osc': pos_osc, 'all_zz_points': all_zz_points}
    
    for i in range(len(df) - BLOCK_SIZE, -1, -BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE]
        if len(block) < int(BLOCK_SIZE * 0.8): continue
        
        block_start = block.index[0]
        block_end = block.index[-1]
        
        # Block average ATR
        avg_atr = block['atr_pct'].mean()
        if pd.isna(avg_atr) or avg_atr <= 0: continue
        
        # 1. Net Direction in ATR multiples
        first_close = block['close'].iloc[0]
        last_close = block['close'].iloc[-1]
        net_change_pct = ((last_close - first_close) / first_close) * 100.0
        net_change_atr = net_change_pct / avg_atr
        
        # 2. Leg Magnitude & Velocity
        leg_atr_mults = []
        leg_velocities = []
        
        for j in range(len(all_zz_points) - 1):
            pt1 = all_zz_points[j]
            pt2 = all_zz_points[j+1]
            if (pt1['idx'] >= block_start and pt1['idx'] <= block_end):
                amp_pct = abs(pt2['px'] - pt1['px']) / pt1['px'] * 100.0
                dur_days = pt2['idx'] - pt1['idx']
                
                atr_mult = amp_pct / avg_atr
                vel = atr_mult / dur_days if dur_days > 0 else atr_mult
                
                leg_atr_mults.append(atr_mult)
                leg_velocities.append(vel)
                
        if len(leg_atr_mults) == 0: continue
            
        def iqr_mean(data):
            if len(data) < 4: return np.mean(data)
            q25, q75 = np.percentile(data, [25, 75])
            filtered = [x for x in data if q25 <= x <= q75]
            return np.mean(filtered) if len(filtered) > 0 else np.mean(data)
            
        mean_atr_mult = iqr_mean(leg_atr_mults)
        mean_vel = iqr_mean(leg_velocities)
            
        all_blocks_features.append({
            'symbol': symbol,
            'i': i,
            'start_idx': block_start,
            'end_idx': block_end,
            'net_change_atr': net_change_atr,
            'mean_atr_mult': mean_atr_mult,
            'mean_vel': mean_vel,
            'avg_atr_pct': avg_atr,
            'leg_count': len(leg_atr_mults)
        })

df_features = pd.DataFrame(all_blocks_features)

# Apply ATR-Based Rules
def classify_atr_regime(row):
    # Magnitude
    if row['mean_atr_mult'] > 4.0: mag_tag = "MEGA"
    elif row['mean_atr_mult'] > 2.5: mag_tag = "LARGE"
    elif row['mean_atr_mult'] > 1.5: mag_tag = "MID"
    else: mag_tag = "MICRO"
    
    # Velocity
    if row['mean_vel'] > 1.0: vel_tag = "FAST"
    elif row['mean_vel'] > 0.5: vel_tag = "AVG"
    else: vel_tag = "SLOW"
    
    # Direction
    if row['net_change_atr'] > 2.0: dir_tag = "UP"
    elif row['net_change_atr'] < -2.0: dir_tag = "DN"
    else: dir_tag = "NEU"
    
    return f"{mag_tag}-{vel_tag}-{dir_tag}"

df_features['profile'] = df_features.apply(classify_atr_regime, axis=1)

# Definitions for output
profile_definitions = {
    "LARGE-FAST-UP": "Violent, explosive uptrend. Swings cover huge ground quickly.",
    "LARGE-FAST-DN": "Violent, explosive downtrend. Heavy selling pressure.",
    "LARGE-FAST-NEU": "Wild, whippy range. Huge, fast swings in both directions.",
    "MEGA-SLOW-UP": "Massive structural uptrend. Deep, long, grinding swings.",
    "MID-AVG-UP": "Normal, healthy swing-tradable uptrend.",
    "MID-AVG-NEU": "Normal, healthy consolidation / trading range.",
    "MICRO-SLOW-NEU": "Total chop. Barely moving past a single day's range.",
    "MICRO-SLOW-UP": "Slow, bleeding grind higher with no real swing depth."
}

# Plot up to 5 examples of key profiles
for tag, desc in profile_definitions.items():
    matches = df_features[df_features['profile'] == tag]
    if len(matches) > 0:
        print("=" * 80)
        print(f"PROFILE: {tag}")
        print(f"DESC: {desc}")
        print(f"TOTAL MATCHES FOUND: {len(matches)}")
        print("=" * 80)
        
        unique_syms = matches.drop_duplicates(subset=['symbol'])
        if len(unique_syms) >= 3:
            sample_matches = unique_syms.sample(n=min(5, len(unique_syms)))
        else:
            sample_matches = matches.sample(n=min(5, len(matches)))
        
        for idx, match in sample_matches.iterrows():
            sym = match['symbol']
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
            
            stats_desc = f"Avg ATR: {match['avg_atr_pct']:.2f}% | Leg Size: {match['mean_atr_mult']:.2f}x ATR | Speed: {match['mean_vel']:.2f} ATR/day"
            plot_block(block, block_zz, b_pos_osc, sym, df['date'].values, tag, stats_desc)
'''

nb['cells'] = [
    nbf.v4.new_markdown_cell("# ATR-Normalized Regime Classification\\nClassifies 3-month blocks based on Universal Volatility metrics: Magnitude (xATR) and Velocity (ATR/day)."),
    nbf.v4.new_code_cell(code_setup),
    nbf.v4.new_markdown_cell("## Extract ATR Multiples & Classify"),
    nbf.v4.new_code_cell(code_extract)
]

with open('E:/github/ohlcv/notebooks/atr_profile.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
