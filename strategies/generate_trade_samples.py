import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import os
import shutil

def calculate_rsi(series, period):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def get_pivots(df, window=2):
    highs, lows = [], []
    for i in range(window, len(df) - window):
        curr = df.loc[i, 'Close']
        if curr > df.loc[i-1, 'Close'] and curr > df.loc[i-2, 'Close'] and curr > df.loc[i+1, 'Close'] and curr > df.loc[i+2, 'Close']:
            highs.append({'index': i, 'price': curr, 'date': df.loc[i, 'Date']})
        if curr < df.loc[i-1, 'Close'] and curr < df.loc[i-2, 'Close'] and curr < df.loc[i+1, 'Close'] and curr < df.loc[i+2, 'Close']:
            lows.append({'index': i, 'price': curr, 'date': df.loc[i, 'Date']})
    return highs, lows

def calculate_atr(df, period=14):
    high_low = df['High'] - df['Low']
    high_close = (df['High'] - df['Close'].shift()).abs()
    low_close = (df['Low'] - df['Close'].shift()).abs()
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    return true_range.rolling(period).mean()

def plot_trade_to_file(sample, save_path, strategy):
    symbol = sample['symbol']
    entry_date = pd.to_datetime(sample['entry_date'])
    days_held = sample['days_held']
    profit = sample['profit']
    
    file_path = f"E:/data/ohlcv/NSE/{symbol}.csv"
    if not os.path.exists(file_path):
        return False
        
    price_df = pd.read_csv(file_path)
    price_df['Date'] = pd.to_datetime(price_df['Date'] if 'Date' in price_df.columns else price_df.columns[0])
    price_df = price_df.sort_values('Date').reset_index(drop=True)
    
    # Scale Data
    ratio = price_df['Adj Close'] / price_df['Close']
    price_df['High'] = price_df['High'] * ratio
    price_df['Low'] = price_df['Low'] * ratio
    price_df['Close'] = price_df['Adj Close']
    
    # Indicators
    price_df['EMA_8'] = price_df['Close'].ewm(span=8, adjust=False).mean()
    price_df['EMA_20'] = price_df['Close'].ewm(span=20, adjust=False).mean()
    price_df['RSI_3'] = calculate_rsi(price_df['Close'], 3)
    price_df['RSI_5'] = calculate_rsi(price_df['Close'], 5)
    price_df['RSI_8'] = calculate_rsi(price_df['Close'], 8)
    price_df['RSI_14'] = calculate_rsi(price_df['Close'], 14)
    price_df['ATR_14'] = calculate_atr(price_df, 14)
    
    highs, lows = get_pivots(price_df)
    
    try:
        entry_idx = price_df[price_df['Date'] >= entry_date].index[0]
    except IndexError:
        return False
        
    start_idx = max(0, entry_idx - 60)
    end_idx = min(len(price_df) - 1, entry_idx + days_held + 20)
    
    plot_df = price_df.iloc[start_idx:end_idx].copy()
    
    # Plotting layout with 6 subplots
    fig, axes = plt.subplots(6, 1, figsize=(14, 22), gridspec_kw={'height_ratios': [4, 1, 1, 1, 1, 1]})
    ax_price, ax_rsi3, ax_rsi5, ax_rsi8, ax_rsi14, ax_atr = axes
    
    # Price and EMAs
    ax_price.plot(plot_df['Date'], plot_df['Close'], label=f"{symbol} Close", color='blue', linewidth=2)
    ax_price.plot(plot_df['Date'], plot_df['EMA_8'], label="EMA 8", color='orange', linestyle='--')
    ax_price.plot(plot_df['Date'], plot_df['EMA_20'], label="EMA 20", color='purple', linestyle='--')
    
    # Market Structure Pivots
    for h in highs:
        if start_idx <= h['index'] <= end_idx:
            ax_price.scatter(h['date'], h['price'], marker='v', color='red', s=150, zorder=5)
    for l in lows:
        if start_idx <= l['index'] <= end_idx:
            ax_price.scatter(l['date'], l['price'], marker='^', color='green', s=150, zorder=5)
            
    # Trade execution highlighting
    exit_dt = price_df.iloc[min(len(price_df)-1, entry_idx + days_held)]['Date']
    ax_price.axvline(entry_date, color='lime', linestyle='-', linewidth=2.5, label='Entry Signal')
    ax_price.axvline(exit_dt, color='red', linestyle='-', linewidth=2.5, label=f'Exit ({profit*100:+.2f}%)')
    ax_price.axvspan(entry_date, exit_dt, color='lime' if profit > 0 else 'red', alpha=0.1, label='Trade Duration')
    
    ax_price.set_title(f"Strategy: [{strategy}] | {symbol} | Held {days_held}d | Profit: {profit*100:+.2f}%", fontsize=16, fontweight='bold')
    ax_price.legend(loc='upper left', fontsize=12)
    ax_price.grid(True, alpha=0.3)
    
    # Helper for indicator subplots
    def plot_indicator(ax, date_series, data_series, name, color, is_rsi=False):
        ax.plot(date_series, data_series, label=name, color=color, linewidth=1.5)
        ax.axvline(entry_date, color='lime', linestyle='-', linewidth=2)
        ax.axvline(exit_dt, color='red', linestyle='-', linewidth=2)
        ax.axvspan(entry_date, exit_dt, color='lime' if profit > 0 else 'red', alpha=0.1)
        if is_rsi:
            ax.axhline(30, color='lime', linestyle='--', alpha=0.5)
            ax.axhline(80, color='red', linestyle='--', alpha=0.5)
            ax.set_ylim(0, 100)
        ax.legend(loc='upper left')
        ax.grid(True, alpha=0.3)
        
    plot_indicator(ax_rsi3, plot_df['Date'], plot_df['RSI_3'], 'RSI 3', 'pink', True)
    plot_indicator(ax_rsi5, plot_df['Date'], plot_df['RSI_5'], 'RSI 5', 'red', True)
    plot_indicator(ax_rsi8, plot_df['Date'], plot_df['RSI_8'], 'RSI 8', 'orange', True)
    plot_indicator(ax_rsi14, plot_df['Date'], plot_df['RSI_14'], 'RSI 14', 'grey', True)
    plot_indicator(ax_atr, plot_df['Date'], plot_df['ATR_14'], 'ATR 14', 'brown', False)
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=90)
    plt.close('all')
    return True

def generate_samples():
    print("Loading trades...", flush=True)
    df = pd.read_csv('E:/github/ohlcv/output/regime_raw_trades.csv')
    df['entry_date'] = pd.to_datetime(df['entry_date'])
    
    base_dir = "E:/github/ohlcv/output/trade_samples"
    
    # Wipe old dir to apply new structure
    if os.path.exists(base_dir):
        shutil.rmtree(base_dir)
    os.makedirs(base_dir, exist_ok=True)
    
    strategies = df['variant'].unique()
    
    for strategy in strategies:
        print(f"\\nProcessing Strategy: {strategy}", flush=True)
        strat_df = df[df['variant'] == strategy]
        
        categories = {
            'Fast_Win': strat_df[(strat_df['profit'] > 0) & (strat_df['days_held'] <= 3)],
            'Avg_Win': strat_df[(strat_df['profit'] > 0) & (strat_df['days_held'] > 3) & (strat_df['days_held'] <= 10)],
            'Slow_Win': strat_df[(strat_df['profit'] > 0) & (strat_df['days_held'] > 10)],
            'Loss_Stop': strat_df[(strat_df['profit'] <= 0) & (strat_df['exit_reason'] == 'stop_loss')],
            'Loss_Struct': strat_df[(strat_df['profit'] <= 0) & (strat_df['exit_reason'] == 'structure_violation')],
            'Loss_Timeout': strat_df[(strat_df['profit'] <= 0) & (strat_df['exit_reason'] == 'end_of_block')]
        }
        
        strat_dir = os.path.join(base_dir, strategy)
        os.makedirs(strat_dir, exist_ok=True)
        
        for cat_name, cat_df in categories.items():
            cat_dir = os.path.join(strat_dir, cat_name)
            os.makedirs(cat_dir, exist_ok=True)
            
            n_samples = min(50, len(cat_df))
            if n_samples == 0:
                continue
                
            sampled = cat_df.sample(n_samples)
            print(f"  -> Generating {n_samples} plots for {cat_name}...", flush=True)
            
            count = 1
            for _, row in sampled.iterrows():
                symbol = row['symbol']
                # Restored nested folder format: category/01_symbol.jpg
                save_path = os.path.join(cat_dir, f"{count:02d}_{symbol}.jpg")
                plot_trade_to_file(row, save_path, strategy)
                count += 1

if __name__ == '__main__':
    generate_samples()
    print("\\nDONE! All samples exported.", flush=True)
