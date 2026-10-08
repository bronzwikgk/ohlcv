import pandas as pd
import numpy as np
import os
import json
import warnings
warnings.filterwarnings('ignore')

def test_stock(filepath):
    try:
        df = pd.read_csv(filepath)
    except:
        return 0, 0, 0, 0, 0, []
        
    date_col = 'Date' if 'Date' in df.columns else 'time' if 'time' in df.columns else df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values(date_col).reset_index(drop=True)
    df['time'] = df[date_col]
    
    # Calculate Indicators
    df['roc_8'] = df['Close'].pct_change(8) * 100
    
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=5).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=5).mean()
    rs = gain / loss
    df['rsi_5'] = 100 - (100 / (1 + rs))
    
    df['sma_50'] = df['Close'].rolling(50).mean()
    
    # DYNAMIC RSI ENTRY LOGIC
    # 1. Strong Uptrend (ROC > 5): Buy if RSI drops below 60
    cond_strong = (df['roc_8'] > 5) & (df['rsi_5'] < 60)
    
    # 2. Mild Uptrend (ROC 0 to 5): Buy if RSI drops below 40
    cond_mild = (df['roc_8'] > 0) & (df['roc_8'] <= 5) & (df['rsi_5'] < 40)
    
    # 3. Macro filter: Must be above 50 SMA (Long-term trend intact)
    macro_uptrend = df['Close'] > df['sma_50']
    
    df['entry_signal'] = (cond_strong | cond_mild) & macro_uptrend
    
    # To prevent back-to-back spam entries, we only take the first signal of a cluster
    df['entry_signal'] = df['entry_signal'] & ~df['entry_signal'].shift(1).fillna(False)
    
    trade_returns = []
    trade_records = []
    in_trade = False
    entry_price = 0
    days_held = 0
    
    for i in range(50, len(df)):
        if in_trade:
            days_held += 1
            exit_reason = None
            
            # To average > 3% across all trades (including losers), we must target at least 4.5% to 5% on winners.
            if df.loc[i, 'High'] >= entry_price * 1.05:
                exit_reason = 'take_profit'
                exit_price = entry_price * 1.05
            # Tight -2% stop to kill losers instantly
            elif df.loc[i, 'Low'] <= entry_price * 0.98:
                exit_reason = 'stop_loss'
                exit_price = entry_price * 0.98
            # Time out in 10 days if it goes nowhere
            elif days_held >= 10:
                exit_reason = 'time_out'
                exit_price = df.loc[i, 'Close']
                
            if exit_reason:
                exit_time = df.loc[i, 'time'].strftime('%Y-%m-%d')
                profit = (exit_price / entry_price) - 1
                trade_returns.append(profit)
                trade_records.append({
                    'entry_time': entry_time,
                    'entry_price': entry_price,
                    'exit_time': exit_time,
                    'exit_price': exit_price,
                    'profit': profit,
                    'exit_reason': exit_reason
                })
                in_trade = False

        else:
            if df.loc[i, 'entry_signal']:
                in_trade = True
                entry_price = df.loc[i, 'Close']
                entry_time = df.loc[i, 'time'].strftime('%Y-%m-%d')
                days_held = 0
                
    if len(trade_returns) == 0:
        return 0, 0, 0, 0, 0, []
        
    trades = np.array(trade_returns)
    wins = trades[trades > 0]
    win_rate = (len(wins) / len(trades)) * 100
    avg_return = np.mean(trades) * 100
    
    return len(trades), win_rate, avg_return, 0, 0, trade_records

if __name__ == '__main__':
    data_dir = r"E:\github\ohlcv\data\market\nse\mstock"
    stocks = ['GLENMARK.csv', 'KEC.csv', 'ABBOTINDIA.csv', 'BPCL.csv', 'SAIL.csv']
    
    print("Testing Strategy: Dynamic High-Frequency RSI Rotation")
    print("Goal: Force an Average Return > 3.0% per trade")
    print("-" * 75)
    
    total_trades = 0
    total_wins = 0
    sum_rets = 0
    
    for s in stocks:
        fp = os.path.join(data_dir, s)
        stock_name = s.replace('.csv', '')
        trades, wr, ret, loss, dd, records = test_stock(fp)
        
        if trades > 0:
            print(f"{stock_name:<15} | Trades: {trades:<5} | Win Rate: {wr:>5.1f}% | Avg Ret: {ret:>5.2f}%")
            total_trades += trades
            total_wins += trades * (wr / 100)
            sum_rets += trades * ret
            
    if total_trades > 0:
        print("-" * 75)
        print(f"{'TOTAL PORTFOLIO':<15} | Trades: {total_trades:<5} | Win Rate: {(total_wins/total_trades)*100:>5.1f}% | Avg Ret: {sum_rets/total_trades:>5.2f}%")
