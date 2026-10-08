import pandas as pd
import numpy as np
import os
import time

DATA_DIR = r"E:\data\ohlcv\NSE"
SYMBOLS = ['RELIANCE', 'MARUTI', 'HDFCBANK', 'TCS', 'INFY']
START_DATE = '2020-01-01'

def calculate_atr(df, period=14):
    high_low = df['High'] - df['Low']
    high_close = (df['High'] - df['Close'].shift()).abs()
    low_close = (df['Low'] - df['Close'].shift()).abs()
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    return np.max(ranges, axis=1).rolling(period).mean()

def get_pivots(df, window=5):
    highs, lows = [], []
    for i in range(window, len(df) - window):
        curr = df.loc[i, 'Close']
        is_high = True
        is_low = True
        for j in range(1, window + 1):
            if curr <= df.loc[i-j, 'Close'] or curr <= df.loc[i+j, 'Close']:
                is_high = False
            if curr >= df.loc[i-j, 'Close'] or curr >= df.loc[i+j, 'Close']:
                is_low = False
        
        if is_high:
            highs.append({'index': i, 'price': curr, 'type': 1})
        if is_low:
            lows.append({'index': i, 'price': curr, 'type': -1})
            
    pivots = highs + lows
    pivots.sort(key=lambda x: x['index'])
    return pivots

all_trades = []

for symbol in SYMBOLS:
    file_path = os.path.join(DATA_DIR, f"{symbol}.csv")
    if not os.path.exists(file_path): continue
        
    df = pd.read_csv(file_path)
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date').reset_index(drop=True)
    df['Close'] = df['Adj Close'] if 'Adj Close' in df.columns else df['Close']
    df['atr'] = calculate_atr(df, 14)
    
    # Filter by date
    df = df[df['Date'] >= START_DATE].reset_index(drop=True)
    
    pivots = get_pivots(df, window=5) # 5 bars left/right
    
    # Extract 1-2-3 Bullish Patterns
    for i in range(2, len(pivots)):
        A = pivots[i-2]
        B = pivots[i-1]
        C = pivots[i]
        
        # Bullish 1-2-3 sequence: Low -> High -> Low
        if A['type'] == -1 and B['type'] == 1 and C['type'] == -1:
            if C['price'] > A['price'] and B['price'] > A['price'] and B['price'] > C['price']:
                ab_size = B['price'] - A['price']
                bc_size = B['price'] - C['price']
                retracement = bc_size / ab_size
                
                # Rule: Retracement 50% to 80%
                if 0.50 <= retracement <= 0.80:
                    atr_val = df.loc[B['index'], 'atr']
                    # Rule: AB leg must be > 2.0 ATR
                    if ab_size >= (2.0 * atr_val):
                        
                        # Entry happens exactly 5 days after C (when C is confirmed)
                        entry_idx = C['index'] + 5
                        if entry_idx >= len(df): continue
                            
                        entry_price = df.loc[entry_idx, 'Close']
                        entry_date = df.loc[entry_idx, 'Date']
                        
                        # Stop Loss is point C
                        stop_loss = C['price']
                        
                        # Target is 1.618 Fib extension of AB
                        tp = B['price'] + (ab_size * 1.618)
                        
                        # Simulate trade
                        trade_result = None
                        for j in range(entry_idx + 1, min(entry_idx + 45, len(df))):
                            eval_close = df.loc[j, 'Close']
                            
                            if eval_close <= stop_loss:
                                profit = (eval_close / entry_price) - 1
                                trade_result = {'profit': profit, 'exit': 'stop_loss', 'days': j - entry_idx}
                                break
                            elif eval_close >= tp:
                                profit = (eval_close / entry_price) - 1
                                trade_result = {'profit': profit, 'exit': 'take_profit', 'days': j - entry_idx}
                                break
                                
                        if not trade_result:
                            eval_close = df.loc[min(entry_idx + 44, len(df)-1), 'Close']
                            profit = (eval_close / entry_price) - 1
                            trade_result = {'profit': profit, 'exit': 'time_limit', 'days': 45}
                            
                        all_trades.append({
                            'Symbol': symbol,
                            'Entry Date': entry_date.strftime("%Y-%m-%d"),
                            'Entry Price': round(entry_price, 2),
                            'Stop Loss': round(stop_loss, 2),
                            'Target': round(tp, 2),
                            'Exit Reason': trade_result['exit'],
                            'Profit %': round(trade_result['profit'] * 100, 2),
                            'Days Held': trade_result['days']
                        })

print("==================================================")
print("1-2-3 (ABC) PATTERN - QUICK BACKTEST (2020-2026)")
print("==================================================")
results_df = pd.DataFrame(all_trades)
if len(results_df) > 0:
    print(results_df.to_string())
    wins = len(results_df[results_df['Profit %'] > 0])
    win_rate = wins / len(results_df) * 100
    avg_profit = results_df['Profit %'].mean()
    print("==================================================")
    print(f"Total Trades: {len(results_df)}")
    print(f"Win Rate: {win_rate:.2f}%")
    print(f"Average Profit: {avg_profit:.2f}%")
else:
    print("No valid 1-2-3 patterns found for these stocks!")
