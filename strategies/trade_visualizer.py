import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import json
import random

# Define paths
DATA_DIR = r"E:\data\ohlcv\NSE"

# Replace with the exact JSON report filenames from your recent runs
REPORT_1 = r"E:\github\ohlcv\strategies\reports\market_structure_adjusted_ind_nifty200Momentum30_list_2016_2020_20261007_102759.json"
REPORT_2 = r"E:\github\ohlcv\strategies\reports\market_structure_adjusted_ind_niftyMidSmallcap400MomentumQuality100_list_2016_2020_20261007_102841.json"

def calculate_indicators(df):
    """Calculates EMA 20, EMA 50, and ATR% 34"""
    df['EMA_20'] = df['Adj Close'].ewm(span=20, adjust=False).mean()
    df['EMA_50'] = df['Adj Close'].ewm(span=50, adjust=False).mean()
    
    # TR calculation
    df['Prev_Close'] = df['Adj Close'].shift(1)
    
    # Check if High/Low exist in data, if not use Adj Close
    if 'High' not in df.columns or 'Low' not in df.columns:
        df['High'] = df['Adj Close']
        df['Low'] = df['Adj Close']

    df['H-L'] = df['High'] - df['Low']
    df['H-PC'] = abs(df['High'] - df['Prev_Close'])
    df['L-PC'] = abs(df['Low'] - df['Prev_Close'])
    df['TR'] = df[['H-L', 'H-PC', 'L-PC']].max(axis=1)
    
    # ATR 34 and ATR%
    df['ATR_34'] = df['TR'].rolling(window=34).mean()
    df['ATR_pct_34'] = (df['ATR_34'] / df['Adj Close']) * 100
    return df

def get_trades_from_report(report_path):
    if not os.path.exists(report_path):
        return []
    with open(report_path, 'r') as f:
        data = json.load(f)
    trades = []
    for stock, stock_trades in data.get('trade_log', {}).items():
        for t in stock_trades:
            t['stock'] = stock
            trades.append(t)
    return trades

def plot_trade(stock, trade, data_dir):
    file_path = os.path.join(data_dir, f"{stock}.csv")
    if not os.path.exists(file_path):
        return False
        
    try:
        df = pd.read_csv(file_path)
    except:
        return False
        
    date_col = 'Date' if 'Date' in df.columns else 'time' if 'time' in df.columns else df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df.sort_values(date_col, inplace=True)
    df.reset_index(drop=True, inplace=True)
            
    df = calculate_indicators(df)
    
    # Buffer dates (approx 10 trading days for 2 weeks)
    entry_date = pd.to_datetime(trade['entry_time'])
    exit_date = pd.to_datetime(trade['exit_time'])
    
    try:
        entry_idx = df[df[date_col] == entry_date].index[0]
        exit_idx = df[df[date_col] == exit_date].index[0]
    except IndexError:
        return False # Date missing
        
    start_idx = max(0, entry_idx - 14)
    end_idx = min(len(df) - 1, exit_idx + 14)
    
    plot_df = df.iloc[start_idx:end_idx+1].copy()
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), gridspec_kw={'height_ratios': [3, 1]})
    
    # Price and EMAs
    ax1.plot(plot_df[date_col], plot_df['Adj Close'], label='Adj Close', color='black', linewidth=1.5)
    ax1.plot(plot_df[date_col], plot_df['EMA_20'], label='EMA 20', color='blue', linestyle='--')
    ax1.plot(plot_df[date_col], plot_df['EMA_50'], label='EMA 50', color='red', linestyle='--')
    
    # Markers
    ax1.scatter(entry_date, trade['entry_price'], color='green', marker='^', s=150, zorder=5, label='Entry')
    ax1.scatter(exit_date, trade['exit_price'], color='red' if trade['profit'] < 0 else 'green', marker='v', s=150, zorder=5, label=f"Exit ({trade['exit_reason']})")
    
    # Text Annotations
    title = f"{stock} | Profit: {trade['profit']*100:.2f}% | Entry ROC: {trade.get('entry_roc', 0):.2f}%"
    ax1.set_title(title, fontsize=14, fontweight='bold')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    # ATR% Subplot
    ax2.plot(plot_df[date_col], plot_df['ATR_pct_34'], label='ATR% 34', color='purple')
    ax2.set_title("34-Period ATR %")
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    plt.show()
    return True

if __name__ == '__main__':
    trades_nifty200 = get_trades_from_report(REPORT_1)
    trades_midsmall = get_trades_from_report(REPORT_2)
    all_trades = trades_nifty200 + trades_midsmall
    
    if not all_trades:
        print("No trades loaded. Check report paths.")
    else:
        # Filter Wins and Losses
        wins = [t for t in all_trades if t['profit'] > 0]
        losses = [t for t in all_trades if t['profit'] < 0]
        
        # Shuffle to get random samples from different stocks
        random.seed(42)
        random.shuffle(wins)
        random.shuffle(losses)
        
        print("Plotting 20 Random Winning Trades...")
        plotted = 0
        for t in wins:
            if plot_trade(t['stock'], t, DATA_DIR):
                plotted += 1
            if plotted >= 20: break
        
        print("Plotting 20 Random Losing Trades...")
        plotted = 0
        for t in losses:
            if plot_trade(t['stock'], t, DATA_DIR):
                plotted += 1
            if plotted >= 20: break
