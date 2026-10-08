import nbformat as nbf

nb = nbf.v4.new_notebook()

md_intro = """# Trade Classification and Analysis
This notebook loads the raw trade log and classifies wins and losses into distinct categories, then plots sample OHLCV charts for each case."""

code_setup = """import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import random

# Load trades
df = pd.read_csv('E:/github/ohlcv/output/regime_raw_trades.csv')
df = df[df['variant'] == 'tp_3_pct'].copy()
df['entry_date'] = pd.to_datetime(df['entry_date'])

print(f"Total trades for tp_3_pct: {len(df)}")
"""

md_classify = """## Classification of Wins and Losses
We will classify wins as 'Quick Wins' (< 5 days) and 'Slow Wins'.
Losses will be classified by their exit reason."""

code_classify = """# Classify Wins
wins = df[df['profit'] > 0]
quick_wins = wins[wins['days_held'] < 5]
slow_wins = wins[wins['days_held'] >= 5]

# Classify Losses
losses = df[df['profit'] <= 0]
stop_losses = losses[losses['exit_reason'] == 'stop_loss']
structure_breaks = losses[losses['exit_reason'] == 'structure_violation']
end_of_block = losses[losses['exit_reason'] == 'end_of_block']

print(f"Quick Wins (<5 days): {len(quick_wins)}")
print(f"Slow Wins (>=5 days): {len(slow_wins)}")
print(f"Stop Loss Hits: {len(stop_losses)}")
print(f"Structure Breaks (Losses): {len(structure_breaks)}")
print(f"Timeouts (End of Block): {len(end_of_block)}")
"""

md_plot = """## Plotting Function
A helper to load OHLCV data and plot the trade execution."""

code_plot = """def calculate_rsi(series, period):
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

def plot_trade_sample(category_df, title):
    if len(category_df) == 0:
        return
    
    # Pick a random trade
    sample = category_df.sample(1).iloc[0]
    symbol = sample['symbol']
    entry_date = pd.to_datetime(sample['entry_date'])
    days_held = sample['days_held']
    profit = sample['profit']
    
    file_path = f"E:/data/ohlcv/NSE/{symbol}.csv"
    if not os.path.exists(file_path):
        print(f"Data missing for {symbol}")
        return
        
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
        return
        
    start_idx = max(0, entry_idx - 60)
    end_idx = min(len(price_df) - 1, entry_idx + days_held + 20)
    
    plot_df = price_df.iloc[start_idx:end_idx].copy()
    
    # Plotting
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 12), gridspec_kw={'height_ratios': [3, 1, 1]})
    
    # Price and EMAs
    ax1.plot(plot_df['Date'], plot_df['Close'], label=f"{symbol} Close", color='blue')
    ax1.plot(plot_df['Date'], plot_df['EMA_8'], label="EMA 8", color='orange', linestyle='--')
    ax1.plot(plot_df['Date'], plot_df['EMA_20'], label="EMA 20", color='purple', linestyle='--')
    
    # Market Structure
    for h in highs:
        if start_idx <= h['index'] <= end_idx:
            ax1.scatter(h['date'], h['price'], marker='v', color='red', s=100)
    for l in lows:
        if start_idx <= l['index'] <= end_idx:
            ax1.scatter(l['date'], l['price'], marker='^', color='green', s=100)
            
    # Trade execution
    ax1.axvline(entry_date, color='lime', linestyle='-', linewidth=2, label='Entry')
    exit_dt = price_df.iloc[min(len(price_df)-1, entry_idx + days_held)]['Date']
    ax1.axvline(exit_dt, color='red', linestyle='-', linewidth=2, label=f'Exit ({profit*100:+.2f}%)')
    
    ax1.set_title(f"{title}: {symbol} (+{profit*100:.2f}%)")
    ax1.legend(loc='upper left')
    ax1.grid(True)
    
    # RSI Subplot
    ax2.plot(plot_df['Date'], plot_df['RSI_3'], label='RSI 3', color='pink')
    ax2.plot(plot_df['Date'], plot_df['RSI_5'], label='RSI 5', color='red')
    ax2.plot(plot_df['Date'], plot_df['RSI_8'], label='RSI 8', color='orange')
    ax2.plot(plot_df['Date'], plot_df['RSI_14'], label='RSI 14', color='grey')
    
    ax2.axhline(30, color='lime', linestyle='--', alpha=0.5)
    ax2.axhline(80, color='red', linestyle='--', alpha=0.5)
    ax2.axvline(entry_date, color='lime', linestyle='-', linewidth=2)
    ax2.axvline(exit_dt, color='red', linestyle='-', linewidth=2)
    
    ax2.legend(loc='upper left')
    ax2.grid(True)
    
    # ATR Subplot
    ax3.plot(plot_df['Date'], plot_df['ATR_14'], label='ATR 14', color='brown')
    ax3.axvline(entry_date, color='lime', linestyle='-', linewidth=2)
    ax3.axvline(exit_dt, color='red', linestyle='-', linewidth=2)
    ax3.legend(loc='upper left')
    ax3.grid(True)
    
    plt.tight_layout()
    plt.show()
"""

code_execute = """# Plot one from each category
plot_trade_sample(quick_wins, "Quick Win Sample")
plot_trade_sample(slow_wins, "Slow Win Sample")
plot_trade_sample(stop_losses, "Stop Loss Sample")
plot_trade_sample(structure_breaks, "Structure Break Sample")
"""

nb['cells'] = [
    nbf.v4.new_markdown_cell(md_intro),
    nbf.v4.new_code_cell(code_setup),
    nbf.v4.new_markdown_cell(md_classify),
    nbf.v4.new_code_cell(code_classify),
    nbf.v4.new_markdown_cell(md_plot),
    nbf.v4.new_code_cell(code_plot),
    nbf.v4.new_code_cell(code_execute)
]

with open('E:/github/ohlcv/trade_analysis.ipynb', 'w') as f:
    nbf.write(nb, f)
print("Notebook generated successfully at E:/github/ohlcv/trade_analysis.ipynb")
