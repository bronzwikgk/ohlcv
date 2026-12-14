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
basket = [f.replace('.csv', '') for f in os.listdir(data_dir) if f.endswith('.csv')][:20] # Take up to 20 stocks for variety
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

def calculate_roc(close, period=3): return close.pct_change(periods=period) * 100.0
def calculate_atr_pct(high, low, close, period=14):
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    return (atr / close) * 100.0

def plot_block(block, zz_points, pos_osc, symbol, full_dates, regime_name, description):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 8), gridspec_kw={'height_ratios': [3, 1]}, sharex=True)
    dates = block['date'].values
    
    ax1.plot(dates, block['close'], color='black', alpha=0.5, label='Close Price')
    zz_dates, zz_pxs = [], []
    
    for pt in zz_points:
        idx, px, direction = pt['idx'], pt['px'], pt['dir']
        pt_date = full_dates[idx]
        zz_dates.append(pt_date)
        zz_pxs.append(px)
        
        is_visible = dates[0] <= pt_date <= dates[-1]
        if direction == 1 and is_visible:
            ax1.scatter(pt_date, px, color='red', marker='v', s=100, zorder=5)
        elif direction == -1 and is_visible:
            ax1.scatter(pt_date, px, color='green', marker='^', s=100, zorder=5)
            
    if len(zz_dates) > 1:
        ax1.plot(zz_dates, zz_pxs, color='blue', linestyle='--', alpha=0.8, linewidth=2, label='ZigZag Leg')
        
    ax1.set_title(f"{regime_name} | {symbol} | {np.datetime_as_string(dates[0], unit='D')} to {np.datetime_as_string(dates[-1], unit='D')}\\n{description}", fontsize=14, weight='bold')
    ax1.set_xlim(dates[0], dates[-1])
    ax1.grid(True, alpha=0.3)
    
    ax2.plot(dates, pos_osc, color='blue', linewidth=2, label='Position in Leg %')
    ax2.axhline(0, color='gray', linestyle=':', linewidth=1.5)
    y_min, y_max = ax2.get_ylim()
    y_abs_max = max(abs(y_min), abs(y_max)) * 1.1
    if y_abs_max > 0: ax2.set_ylim(-y_abs_max, y_abs_max)
    ax2.set_ylabel("Pivot Osc %")
    ax2.grid(True, alpha=0.3)
    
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
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    
    ph, pl = get_pivots(df['close'], pivot_len=1)
    pos_osc, all_zz_points = calculate_oscillator(df['close'], ph, pl)
    
    symbol_data[symbol] = {'df': df, 'pos_osc': pos_osc, 'all_zz_points': all_zz_points}
    
    for i in range(len(df) - BLOCK_SIZE, -1, -BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE]
        if len(block) < 50: continue
        
        block_start = block.index[0]
        block_end = block.index[-1]
        
        # 1. Direction (Net Change)
        first_close = block['close'].iloc[0]
        last_close = block['close'].iloc[-1]
        net_change_pct = ((last_close - first_close) / first_close) * 100.0
        
        # 2. Quality (Efficiency Ratio)
        abs_price_diffs = block['close'].diff().abs().sum()
        er = abs(last_close - first_close) / abs_price_diffs if abs_price_diffs != 0 else 0
        
        # 3. Dynamics (Leg Amplitudes)
        amplitudes = []
        for j in range(len(all_zz_points) - 1):
            pt1 = all_zz_points[j]
            pt2 = all_zz_points[j+1]
            if (pt1['idx'] >= block_start and pt1['idx'] <= block_end):
                amp = abs(pt2['px'] - pt1['px']) / pt1['px'] * 100.0
                amplitudes.append(amp)
                
        amp_slope = 0
        if len(amplitudes) >= 3:
            amp_slope = np.polyfit(range(len(amplitudes)), amplitudes, 1)[0]
            
        all_blocks_features.append({
            'symbol': symbol,
            'i': i,
            'start_idx': block_start,
            'end_idx': block_end,
            'net_change_pct': net_change_pct,
            'er': er,
            'amp_slope': amp_slope,
            'leg_count': len(amplitudes)
        })

df_features = pd.DataFrame(all_blocks_features)

# Apply Rules to Classify
def classify_regime(row):
    # Direction
    if row['net_change_pct'] > 10: dir_tag = "UP"
    elif row['net_change_pct'] < -10: dir_tag = "DN"
    else: dir_tag = "NEU"
    
    # Dynamics
    if row['amp_slope'] > 0.5: dyn_tag = "EXP"
    elif row['amp_slope'] < -0.5: dyn_tag = "CON"
    else: dyn_tag = "STB"
    
    # Quality
    if row['er'] > 0.15: qual_tag = "H"
    elif row['er'] > 0.05: qual_tag = "M"
    else: qual_tag = "L"
    
    # Shape
    if dir_tag == "NEU" and dyn_tag == "CON": shape_tag = "COMP-COIL"
    elif dir_tag != "NEU" and qual_tag == "H": shape_tag = "TND-CONT"
    elif dyn_tag == "EXP" and dir_tag != "NEU": shape_tag = "EXP-CLIMAX"
    elif dir_tag == "NEU" and dyn_tag == "STB": shape_tag = "SYM-OSC"
    else: shape_tag = "ERRATIC"
    
    # Construct Tag
    if shape_tag == "ERRATIC": return "ERRATIC"
    return f"{shape_tag}-{qual_tag}-{dyn_tag}-{dir_tag}"

df_features['regime'] = df_features.apply(classify_regime, axis=1)

# Group by Regime and pick the best representative block to plot
regime_definitions = {
    "SYM-OSC-H-STB-NEU": ("Clean range — fade extremes", "Dir: NEU (Net Change between -10% and 10%), Dyn: STB (Amplitude slope flat), Qual: H (Efficiency > 0.15)"),
    "TND-CONT-H-STB-UP": ("Steady uptrend — hold", "Dir: UP (Net Change > 10%), Dyn: STB (Amplitude slope flat), Qual: H (Efficiency > 0.15)"),
    "COMP-COIL-H-CON-NEU": ("Classic coil — pre-breakout", "Dir: NEU (Net Change between -10% and 10%), Dyn: CON (Amplitude slope < -0.5), Qual: H (Efficiency > 0.15)"),
    "EXP-CLIMAX-H-EXP-UP": ("Blow-off top — fade", "Dir: UP (Net Change > 10%), Dyn: EXP (Amplitude slope > 0.5), Qual: H (Efficiency > 0.15)"),
    "TND-CONT-H-STB-DN": ("Steady downtrend - wait", "Dir: DN (Net Change < -10%), Dyn: STB (Amplitude slope flat), Qual: H (Efficiency > 0.15)"),
    "ERRATIC": ("Skip - noisy erratic block", "Fails to meet structured shape definitions (e.g. low quality noise)")
}

# Plot up to 5 examples of each known regime
for tag, (desc, filter_logic) in regime_definitions.items():
    matches = df_features[df_features['regime'] == tag]
    if len(matches) > 0:
        print("=" * 80)
        print(f"PROFILE: {tag} | {desc}")
        print(f"FILTER LOGIC: {filter_logic}")
        print(f"TOTAL MATCHES FOUND: {len(matches)}")
        print("=" * 80)
        
        # Take up to 5 matches, prioritizing distinct stocks
        unique_syms = matches.drop_duplicates(subset=['symbol'])
        if len(unique_syms) >= 5:
            sample_matches = unique_syms.sample(n=5)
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
            
            plot_block(block, block_zz, b_pos_osc, sym, df['date'].values, tag, desc)
'''

nb['cells'] = [
    nbf.v4.new_markdown_cell("# Regime Classification Pipeline\\nAutomatically classifies 3-month blocks into specific market profiles based on Shape, Quality, Dynamics, and Direction."),
    nbf.v4.new_code_cell(code_setup),
    nbf.v4.new_markdown_cell("## Extract Features & Classify"),
    nbf.v4.new_code_cell(code_extract)
]

with open('E:/github/ohlcv/notebooks/regime_classification.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
