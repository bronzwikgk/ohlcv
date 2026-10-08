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
    
    # 1. The Impulse: Did the stock surge >10% over any 15-day window recently?
    df['15d_return'] = df['Close'].pct_change(15)
    df['recent_impulse'] = df['15d_return'].rolling(10).max() > 0.10
    
    # 2. The Pullback: Is it currently down 3% to 8% from its 15-day high?
    df['15d_high'] = df['Close'].rolling(15).max()
    df['drawdown_from_peak'] = (df['Close'] / df['15d_high']) - 1
    df['is_pullback'] = (df['drawdown_from_peak'] < -0.03) & (df['drawdown_from_peak'] > -0.08)
    
    # 3. The Trigger: Breaking above the 2-day high to prove the pullback is over
    df['2d_high'] = df['Close'].rolling(2).max().shift(1)
    df['breakout'] = df['Close'] > df['2d_high']
    
    # Entry Signal
    df['entry_signal'] = df['recent_impulse'] & df['is_pullback'] & df['breakout']
    
    trade_returns = []
    trade_records = []
    in_trade = False
    entry_price = 0
    days_held = 0
    lowest_price = 0
    entry_time = None
    
    for i in range(25, len(df)):
        if in_trade:
            lowest_price = min(lowest_price, df.loc[i, 'Close'])
            days_held += 1
            exit_reason = None
            
            # Target +3% exactly
            if df.loc[i, 'High'] >= entry_price * 1.03:
                exit_reason = 'take_profit'
                exit_price = entry_price * 1.03 
            # Stop loss at -3%
            elif df.loc[i, 'Low'] <= entry_price * 0.97:
                exit_reason = 'stop_loss'
                exit_price = entry_price * 0.97
            # Time out after 8 days
            elif days_held >= 8:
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
    stocks = ['GLENMARK.csv', 'KEC.csv', 'ABBOTINDIA.csv', 'BPCL.csv', 'SAIL.csv']
    
    print("Testing Strategy: 10% Impulse Pullback Breakout")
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
        
    out_path = r"E:\github\ohlcv\ohlcv_app\strategy_trades.json"
    with open(out_path, 'w') as f:
        json.dump(all_trades, f, indent=4)
