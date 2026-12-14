import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os

data_dir = 'E:/data/ohlcv/NSE'
basket = ['DIXON', 'KPITTECH']

BLOCK_SIZE = 252

def get_pivots(highs, lows, pivot_len=3):
    ph = np.full(len(highs), np.nan)
    pl = np.full(len(lows), np.nan)
    
    for i in range(pivot_len, len(highs) - pivot_len):
        if all(highs[i] >= highs[i-pivot_len:i]) and all(highs[i] > highs[i+1:i+pivot_len+1]):
            ph[i] = highs.iloc[i]
            
        if all(lows[i] <= lows[i-pivot_len:i]) and all(lows[i] < lows[i+1:i+pivot_len+1]):
            pl[i] = lows.iloc[i]
            
    return ph, pl

def calculate_oscillator(close, ph, pl, norm_len=50):
    last_dir = 0
    last_px = np.nan
    
    leg_start_px = np.full(len(close), np.nan)
    leg_end_px = np.full(len(close), np.nan)
    
    current_leg_start_px = np.nan
    current_leg_end_px = np.nan
    
    pos_osc = np.zeros(len(close))
    leg_size_pct = np.zeros(len(close))
    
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
                    last_px = ph[i]
                else:
                    last_px = ph[i]
                    last_dir = 1
                    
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
                    last_px = pl[i]
                else:
                    last_px = pl[i]
                    last_dir = -1
                    
        leg_start_px[i] = current_leg_start_px
        leg_end_px[i] = current_leg_end_px
        
        if not np.isnan(current_leg_start_px) and not np.isnan(current_leg_end_px):
            leg_mid = (current_leg_start_px + current_leg_end_px) / 2.0
            leg_size = abs(current_leg_end_px - current_leg_start_px)
            if leg_mid != 0:
                leg_size_pct[i] = (leg_size / leg_mid) * 100.0
                pos_raw = ((close.iloc[i] - leg_mid) / leg_mid) * 100.0
                pos_osc[i] = max(-100.0, min(100.0, pos_raw))
                
    osc_z = np.zeros(len(close))
    pos_buf = []
    
    for i in range(len(pos_osc)):
        pos_buf.append(pos_osc[i])
        if len(pos_buf) > norm_len:
            pos_buf.pop(0)
            
        n = len(pos_buf)
        if n > 1:
            mean_osc = np.mean(pos_buf)
            std_osc = np.std(pos_buf)
            if std_osc > 0:
                osc_z[i] = (pos_osc[i] - mean_osc) / std_osc
                
    return pos_osc, leg_size_pct, osc_z

def process_symbol(symbol):
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    if not os.path.exists(file_path): return
    
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    
    for i in range(0, len(df), BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE].copy()
        if len(block) < 50: continue
        
        ph, pl = get_pivots(block['high'].reset_index(drop=True), block['low'].reset_index(drop=True), pivot_len=3)
        pos_osc, leg_size_pct, osc_z = calculate_oscillator(block['close'].reset_index(drop=True), ph, pl, norm_len=50)
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), gridspec_kw={'height_ratios': [2, 1]}, sharex=True)
        dates = block['date'].values
        
        ax1.plot(dates, block['close'], color='black', alpha=0.5, label='Close Price')
        
        zigzag_dates = []
        zigzag_prices = []
        for j in range(len(block)):
            if not np.isnan(ph[j]):
                zigzag_dates.append(dates[j])
                zigzag_prices.append(ph[j])
                ax1.scatter(dates[j], ph[j], color='red', marker='v', s=100, zorder=5)
            if not np.isnan(pl[j]):
                zigzag_dates.append(dates[j])
                zigzag_prices.append(pl[j])
                ax1.scatter(dates[j], pl[j], color='green', marker='^', s=100, zorder=5)
                
        if len(zigzag_dates) > 1:
            zz_df = pd.DataFrame({'d': zigzag_dates, 'p': zigzag_prices}).sort_values('d')
            ax1.plot(zz_df['d'], zz_df['p'], color='blue', linestyle='--', alpha=0.8, linewidth=2, label='ZigZag Leg')
            
        ax1.set_title(f"{symbol} - Price & ZigZag")
        ax1.grid(True, alpha=0.3)
        
        ax2.plot(dates, pos_osc, color='blue', linewidth=2, label='Position in Leg %')
        ax2.plot(dates, leg_size_pct, color='purple', linewidth=1, alpha=0.7, label='Leg Size %')
        ax2.plot(dates, osc_z, color='darkorange', linewidth=1, alpha=0.7, label='Position Z-Score')
        
        ax2.axhline(0, color='gray', linestyle=':', linewidth=1.5)
        ax2.axhline(100, color='red', linestyle='--', alpha=0.5)
        ax2.axhline(-100, color='green', linestyle='--', alpha=0.5)
        
        ax2.set_title("Pivot Oscillator %")
        ax2.legend(loc='upper left', fontsize='small')
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        out_path = f'C:/Users/0dot1/.gemini/antigravity-ide/brain/11064f31-fdba-4339-8ef9-b254d83fc2c4/oscillator_demo_{symbol}.png'
        plt.savefig(out_path)
        print(f'Saved {out_path}')
        plt.close()
        break # Just one block per ticker

for sym in basket:
    process_symbol(sym)
