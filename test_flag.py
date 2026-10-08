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
    
    # 1. RSI for defining the Burst and Pullback
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['rsi_14'] = 100 - (100 / (1 + rs))
    
    # Check if there was a massive burst recently (RSI > 70 in the last 15 days)
    df['recent_burst'] = df['rsi_14'].rolling(15).max() > 70
    
    # Check if we are currently in a pullback/cooldown (RSI cooled off to between 45 and 60)
    df['is_pullback'] = (df['rsi_14'] < 60) & (df['rsi_14'] > 45)
    
    # Breakout Trigger: Today's close breaks above the highest close of the last 3 days
    df['recent_high'] = df['Close'].rolling(3).max().shift(1)
    df['breakout'] = df['Close'] > df['recent_high']
    
    # Entry Signal
    df['entry_signal'] = df['recent_burst'] & df['is_pullback'] & df['breakout']
    
    trade_returns = []
    trade_records = []
    in_trade = False
    entry_price = 0
    days_held = 0
    lowest_price = 0
    entry_time = None
    
    for i in range(20, len(df)):
        if in_trade:
            lowest_price = min(lowest_price, df.loc[i, 'Close'])
            days_held += 1
            exit_reason = None
            
            # Targeting exactly +3%
            if df.loc[i, 'High'] >= entry_price * 1.03:
                exit_reason = 'take_profit_3pct'
                exit_price = entry_price * 1.03 # We get filled exactly at our limit order
            # Stop loss at -2%
            elif df.loc[i, 'Low'] <= entry_price * 0.98:
                exit_reason = 'stop_loss_2pct'
                exit_price = entry_price * 0.98
            # Time out after 8 days
            elif days_held >= 8:
                exit_reason = 'time_out_8days'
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
                lowest_price = entry_price
                
    if len(trade_returns) == 0:
        return 0, 0, 0, 0, 0, []
        
    trades = np.array(trade_returns)
    wins = trades[trades > 0]
    win_rate = (len(wins) / len(trades)) * 100
    avg_return = np.mean(trades) * 100
    
    return len(trades), win_rate, avg_return, 0, 0, trade_records

if __name__ == '__main__':
    data_dir = r"E:\github\ohlcv\data\market\nse\mstock"
    # Testing exclusively on the highly-rhythmic elite watchlist
    stocks = ['GLENMARK.csv', 'KEC.csv', 'ABBOTINDIA.csv', 'BPCL.csv', 'SAIL.csv', 'SONATSOFTW.csv', 'MASTEK.csv']
    
    print("Testing Strategy: The Pullback Breakout (Flag Pattern)")
    print("Target: +3% Take Profit | -2% Stop Loss | 8-Day Timeout")
    print("-" * 75)
    
    total_trades = 0
    total_wins = 0
    sum_rets = 0
    all_trades = {}
    
    for s in stocks:
        fp = os.path.join(data_dir, s)
        stock_name = s.replace('.csv', '')
        trades, wr, ret, loss, dd, records = test_stock(fp)
        
        if trades > 0:
            all_trades[stock_name] = records
            print(f"{stock_name:<15} | Trades: {trades:<5} | Win Rate: {wr:>5.1f}% | Avg Ret: {ret:>5.2f}%")
            
            total_trades += trades
            total_wins += trades * (wr / 100)
            sum_rets += trades * ret
            
    if total_trades > 0:
        print("-" * 75)
        print(f"{'TOTAL PORTFOLIO':<15} | Trades: {total_trades:<5} | Win Rate: {(total_wins/total_trades)*100:>5.1f}% | Avg Ret: {sum_rets/total_trades:>5.2f}%")
        
    out_path = r"E:\github\ohlcv\ohlcv_app\strategy_burst_trades.json"
    with open(out_path, 'w') as f:
        json.dump(all_trades, f, indent=4)
