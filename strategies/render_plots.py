import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import json
import random

# Define paths
DATA_DIR = r"E:\data\ohlcv\NSE"
REPORT_1 = r"E:\github\ohlcv\strategies\reports\market_structure_adjusted_ind_nifty200Momentum30_list_2016_2020_20261007_103816.json"
REPORT_2 = r"E:\github\ohlcv\strategies\reports\market_structure_adjusted_ind_niftyMidSmallcap400MomentumQuality100_list_2016_2020_20261007_103858.json"
OUT_DIR = r"E:\github\ohlcv\strategies\reports"

def calculate_indicators(df):
    df['EMA_20'] = df['Adj Close'].ewm(span=20, adjust=False).mean()
    df['EMA_50'] = df['Adj Close'].ewm(span=50, adjust=False).mean()
    df['Prev_Close'] = df['Adj Close'].shift(1)
    if 'High' not in df.columns or 'Low' not in df.columns:
        df['High'] = df['Adj Close']
        df['Low'] = df['Adj Close']
    df['H-L'] = df['High'] - df['Low']
    df['H-PC'] = abs(df['High'] - df['Prev_Close'])
    df['L-PC'] = abs(df['Low'] - df['Prev_Close'])
    df['TR'] = df[['H-L', 'H-PC', 'L-PC']].max(axis=1)
    df['ATR_34'] = df['TR'].rolling(window=34).mean()
    df['ATR_pct_34'] = (df['ATR_34'] / df['Adj Close']) * 100
    return df

def get_trades_from_report(report_path):
    if not os.path.exists(report_path): return []
    with open(report_path, 'r') as f:
        data = json.load(f)
    trades = []
    for stock, stock_trades in data.get('trade_log', {}).items():
        for t in stock_trades:
            t['stock'] = stock
            trades.append(t)
    return trades

def prepare_plot_data(stock, trade, data_dir):
    file_path = os.path.join(data_dir, f"{stock}.csv")
    if not os.path.exists(file_path): return None
    try:
        df = pd.read_csv(file_path)
    except:
        return None
    date_col = 'Date' if 'Date' in df.columns else 'time' if 'time' in df.columns else df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df.sort_values(date_col, inplace=True)
    df.reset_index(drop=True, inplace=True)
    df = calculate_indicators(df)
    entry_date = pd.to_datetime(trade['entry_time'])
    exit_date = pd.to_datetime(trade['exit_time'])
    try:
        entry_idx = df[df[date_col] == entry_date].index[0]
        exit_idx = df[df[date_col] == exit_date].index[0]
    except IndexError:
        return None
    start_idx = max(0, entry_idx - 14)
    end_idx = min(len(df) - 1, exit_idx + 14)
    return df.iloc[start_idx:end_idx+1].copy(), date_col, entry_date, exit_date

def plot_trade_grid(trades_list, title_prefix, filename, num_trades=10):
    valid_trades = []
    plot_data = []
    for t in trades_list:
        p_data = prepare_plot_data(t['stock'], t, DATA_DIR)
        if p_data is not None:
            valid_trades.append(t)
            plot_data.append(p_data)
        if len(valid_trades) == num_trades: break
            
    rows = (len(valid_trades) + 1) // 2
    fig = plt.figure(figsize=(24, rows * 8))
    
    for idx, (t, (df, date_col, entry_date, exit_date)) in enumerate(zip(valid_trades, plot_data)):
        row = idx // 2
        col = idx % 2
        ax1 = plt.subplot2grid((rows * 4, 2), (row * 4, col), rowspan=3)
        ax2 = plt.subplot2grid((rows * 4, 2), (row * 4 + 3, col), rowspan=1, sharex=ax1)
        
        ax1.plot(df[date_col], df['Adj Close'], label='Adj Close', color='black', linewidth=1.5)
        ax1.plot(df[date_col], df['EMA_20'], label='EMA 20', color='blue', linestyle='--')
        ax1.plot(df[date_col], df['EMA_50'], label='EMA 50', color='red', linestyle='--')
        
        ax1.scatter(entry_date, t['entry_price'], color='green', marker='^', s=150, zorder=5, label='Entry')
        ax1.scatter(exit_date, t['exit_price'], color='red' if t['profit'] < 0 else 'green', marker='v', s=150, zorder=5, label=f"Exit: {t['exit_reason']}")
        
        title = f"{t['stock']} | Profit: {t['profit']*100:.2f}%"
        ax1.set_title(title, fontsize=14, fontweight='bold')
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)
        
        ax2.plot(df[date_col], df['ATR_pct_34'], label='ATR% 34', color='purple')
        ax2.legend(loc='upper left')
        ax2.grid(True, alpha=0.3)
        
    plt.tight_layout()
    plt.savefig(os.path.join(OUT_DIR, filename))
    plt.close()
    print(f"Saved {filename}")

trades_nifty200 = get_trades_from_report(REPORT_1)
trades_midsmall = get_trades_from_report(REPORT_2)
all_trades = trades_nifty200 + trades_midsmall

if all_trades:
    wins = [t for t in all_trades if t['profit'] > 0]
    losses = [t for t in all_trades if t['profit'] < 0]
    random.seed(42)
    random.shuffle(wins)
    random.shuffle(losses)
    
    # Render 10 of each to not make the image astronomically large for chat
    plot_trade_grid(wins, "Winning Trades", "winning_trades.png", num_trades=10)
    plot_trade_grid(losses, "Losing Trades", "losing_trades.png", num_trades=10)
