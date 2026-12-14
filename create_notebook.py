import nbformat as nbf
import os

nb = nbf.v4.new_notebook()

code1 = '''
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

data_dir = 'E:/data/ohlcv/NSE'
basket = ['DIXON', 'KPITTECH', 'POLYCAB'] # example basket

BLOCK_SIZE = 63 # 3 months non-overlapping blocks
NUM_BLOCKS = 10  # Number of recent blocks to plot per symbol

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
    
    # Store clean zigzag sequence
    zz_points = [] # list of dicts: {'idx': i, 'px': px, 'dir': 1 or -1}
    
    for i in range(len(close)):
        is_ph = not np.isnan(ph[i])
        is_pl = not np.isnan(pl[i])
        
        # High Pivot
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
                    # Remove the previous high
                    if zz_points and zz_points[-1]['dir'] == 1:
                        zz_points.pop()
                    last_px = ph[i]
                    last_idx = i
                else:
                    last_px = ph[i]
                    last_dir = 1
                    last_idx = i
                zz_points.append({'idx': last_idx, 'px': last_px, 'dir': 1})
                    
        # Low Pivot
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
                    # Remove the previous low
                    if zz_points and zz_points[-1]['dir'] == -1:
                        zz_points.pop()
                    last_px = pl[i]
                    last_idx = i
                else:
                    last_px = pl[i]
                    last_dir = -1
                    last_idx = i
                zz_points.append({'idx': last_idx, 'px': last_px, 'dir': -1})
                    
        leg_start_px[i] = current_leg_start_px
        leg_end_px[i] = current_leg_end_px
        
        # Position-In-Leg Oscillator
        if not np.isnan(current_leg_start_px) and not np.isnan(current_leg_end_px):
            leg_mid = (current_leg_start_px + current_leg_end_px) / 2.0
            
            if leg_mid != 0:
                # REVERTED TO PINE SCRIPT MATH: Divide by leg_mid, NOT leg_size
                pos_raw = ((close.iloc[i] - leg_mid) / leg_mid) * 100.0
                pos_osc[i] = max(-100.0, min(100.0, pos_raw))
            else:
                pos_osc[i] = 0.0
                
    return pos_osc, zz_points
    
def calculate_roc(close, period=3):
    return close.pct_change(periods=period) * 100.0

def calculate_atr_pct(high, low, close, period=14):
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()
    return (atr / close) * 100.0
'''

code2 = '''
def process_symbol(symbol):
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    if not os.path.exists(file_path): 
        print(f"Skipping {symbol}, file not found.")
        return
    
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    
    # Pre-calculate ALL indicators on the entire continuous dataset to prevent cold starts!
    df['roc_3'] = calculate_roc(df['close'], period=3)
    df['atr_pct_14'] = calculate_atr_pct(df['high'], df['low'], df['close'], period=14)
    
    ph, pl = get_pivots(df['close'], pivot_len=1)
    pos_osc, all_zz_points = calculate_oscillator(df['close'], ph, pl)
    
    blocks_plotted = 0
    for i in range(len(df) - BLOCK_SIZE, -1, -BLOCK_SIZE): 
        block = df.iloc[i : i + BLOCK_SIZE].copy()
        if len(block) < 50: continue 
        
        # We don't reset index here because we need the absolute indices to match all_zz_points
        block_start_idx = block.index[0]
        block_end_idx = block.index[-1]
        
        # Find the last point before the block
        past_points = [pt for pt in all_zz_points if pt['idx'] < block_start_idx]
        block_zz_points = [past_points[-1]] if past_points else []
        
        # Add points inside the block
        block_zz_points.extend([pt for pt in all_zz_points if block_start_idx <= pt['idx'] <= block_end_idx])
        
        # Find the first point after the block
        future_points = [pt for pt in all_zz_points if pt['idx'] > block_end_idx]
        if future_points:
            block_zz_points.append(future_points[0])
        
        # Slice the pos_osc
        block_pos_osc = pos_osc[block_start_idx : block_end_idx + 1]
        
        full_dates = df['date'].values
        plot_block(block, block_zz_points, block_pos_osc, symbol, full_dates)
        
        blocks_plotted += 1
        if blocks_plotted >= NUM_BLOCKS:
            break 

    # After plotting all blocks, plot the overall Volatility Signature for the entire history!
    plot_volatility_signature(all_zz_points, symbol)

def plot_block(block, zz_points, pos_osc, symbol, full_dates):
    fig, (ax1, ax2, ax3, ax4) = plt.subplots(4, 1, figsize=(14, 14), gridspec_kw={'height_ratios': [3, 1, 1, 1]}, sharex=True)
    
    dates = block['date'].values
    
    # ==========================
    # 1. Price Plot + ZigZag
    # ==========================
    ax1.plot(dates, block['close'], color='black', alpha=0.5, label='Close Price')
    
    zz_dates = []
    zz_pxs = []
    
    peak_id = 1
    valley_id = 1
    
    for pt in zz_points:
        idx = pt['idx']
        px = pt['px']
        direction = pt['dir']
        
        # Use absolute date from the full dataset so boundary points work
        pt_date = full_dates[idx]
        
        zz_dates.append(pt_date)
        zz_pxs.append(px)
        
        # Only annotate points that are actually visible in the block to avoid cluttering edges
        is_visible = dates[0] <= pt_date <= dates[-1]
        
        if direction == 1:
            if is_visible:
                ax1.scatter(pt_date, px, color='red', marker='v', s=100, zorder=5)
                ax1.annotate(f"H{peak_id}", (pt_date, px), xytext=(0, 10), textcoords='offset points', ha='center', color='red', weight='bold')
                peak_id += 1
        else:
            if is_visible:
                ax1.scatter(pt_date, px, color='green', marker='^', s=100, zorder=5)
                ax1.annotate(f"L{valley_id}", (pt_date, px), xytext=(0, -15), textcoords='offset points', ha='center', color='green', weight='bold')
                valley_id += 1
            
    if len(zz_dates) > 1:
        ax1.plot(zz_dates, zz_pxs, color='blue', linestyle='--', alpha=0.8, linewidth=2, label='ZigZag Leg')
        
    ax1.set_title(f"{symbol} - Price & ZigZag (3 Month Block)")
    
    # Force X-axis to only show the block's date range, hiding the extra leg segments outside
    ax1.set_xlim(dates[0], dates[-1])
    
    handles, labels = ax1.get_legend_handles_labels()
    by_label = dict(zip(labels, handles))
    ax1.legend(by_label.values(), by_label.keys(), loc='upper left')
    ax1.grid(True, alpha=0.3)
    
    # ==========================
    # 2. Pivot Oscillator Plot
    # ==========================
    ax2.plot(dates, pos_osc, color='blue', linewidth=2, label='Position in Leg %')
    ax2.axhline(0, color='gray', linestyle=':', linewidth=1.5)
    
    # Force symmetric Y-axis so 0 is exactly in the middle
    y_min, y_max = ax2.get_ylim()
    y_abs_max = max(abs(y_min), abs(y_max))
    # Add a tiny buffer so it doesn't touch the edges exactly
    y_abs_max = y_abs_max * 1.1 if y_abs_max > 0 else 1.0
    ax2.set_ylim(-y_abs_max, y_abs_max)
    
    ax2.set_ylabel("Pivot Osc %")
    ax2.grid(True, alpha=0.3)
    
    # ==========================
    # 3. ROC Plot
    # ==========================
    ax3.plot(dates, block['roc_3'], color='purple', linewidth=2, label='3-Day ROC %')
    ax3.axhline(0, color='gray', linestyle=':', linewidth=1.5)
    ax3.set_ylabel("ROC %")
    ax3.legend(loc='upper left')
    ax3.grid(True, alpha=0.3)
    
    # ==========================
    # 4. ATR% Plot
    # ==========================
    ax4.plot(dates, block['atr_pct_14'], color='darkorange', linewidth=2, label='14-Day ATR %')
    ax4.set_ylabel("ATR %")
    ax4.legend(loc='upper left')
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()

def plot_volatility_signature(zz_points, symbol):
    if len(zz_points) < 2: return
    
    import seaborn as sns
    
    durations = []
    amplitudes = []
    
    for i in range(len(zz_points) - 1):
        pt1 = zz_points[i]
        pt2 = zz_points[i+1]
        
        dur = pt2['idx'] - pt1['idx']
        amp = abs(pt2['px'] - pt1['px']) / pt1['px'] * 100.0
        
        durations.append(dur)
        amplitudes.append(amp)
        
    df_sig = pd.DataFrame({'Duration (Days)': durations, 'Amplitude (%)': amplitudes})
    
    # 1. Volatility Signature Blob (2D KDE + Scatter)
    g = sns.jointplot(data=df_sig, x='Duration (Days)', y='Amplitude (%)', kind='kde', fill=True, cmap='mako', height=8)
    g.plot_joint(sns.scatterplot, s=30, color='orange', alpha=0.6)
    g.fig.suptitle(f"{symbol} - Volatility Signature Blob (All History)", y=1.02, fontsize=16, weight='bold')
    plt.show()
    
    # 2. 1D Normal Distributions (Histograms with KDE)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 5))
    sns.histplot(df_sig['Duration (Days)'], kde=True, ax=ax1, color='blue', bins=max(10, len(df_sig)//10))
    ax1.set_title("Normal Distribution of Leg Length (Duration)")
    
    sns.histplot(df_sig['Amplitude (%)'], kde=True, ax=ax2, color='red', bins=max(10, len(df_sig)//10))
    ax2.set_title("Normal Distribution of Leg Amplitude (%)")
    
    plt.tight_layout()
    plt.show()

for sym in basket:
    process_symbol(sym)
'''

nb['cells'] = [
    nbf.v4.new_markdown_cell("# Block-Based Multi-Profile Analysis\\n\\nThis notebook analyzes 3-month strictly non-overlapping blocks. It enforces strict High/Low pivot alternation so ZigZag logic is clean."),
    nbf.v4.new_code_cell(code1),
    nbf.v4.new_markdown_cell("### Generating The Profile Stack"),
    nbf.v4.new_code_cell(code2)
]

with open('E:/github/ohlcv/notebooks/profile_prototype.ipynb', 'w', encoding='utf-8') as f:
    nbf.write(nb, f)
