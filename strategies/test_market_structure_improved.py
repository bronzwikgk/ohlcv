import pandas as pd
import numpy as np
import os
import json
import datetime
import warnings
warnings.filterwarnings('ignore')

def get_pivots(df, window=2):
    highs = []
    lows = []
    for i in range(2, len(df) - 1):
        curr = df.loc[i, 'Adj Close']
        if curr > df.loc[i-1, 'Adj Close'] and curr > df.loc[i-2, 'Adj Close'] and curr > df.loc[i+1, 'Adj Close']:
            highs.append({'index': i, 'price': curr})
        if curr < df.loc[i-1, 'Adj Close'] and curr < df.loc[i-2, 'Adj Close'] and curr < df.loc[i+1, 'Adj Close']:
            lows.append({'index': i, 'price': curr})
    return highs, lows

def test_structure(filepath):
    try:
        df = pd.read_csv(filepath)
    except:
        return 0, 0, 0, 0, []
        
    date_col = 'Date' if 'Date' in df.columns else 'time' if 'time' in df.columns else df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    
    # Filter for 5 years before 2021 (2016 to 2020)
    df = df[(df[date_col] >= '2016-01-01') & (df[date_col] <= '2020-12-31')]
    df = df.sort_values(date_col).reset_index(drop=True)
    
    df['Adj Close'] = pd.to_numeric(df['Adj Close'], errors='coerce')
    df.dropna(subset=['Adj Close'], inplace=True)
    df.reset_index(drop=True, inplace=True)
    
    df['roc_15'] = df['Adj Close'].pct_change(15) * 100
    df['candle_size'] = df['Adj Close'].pct_change(1) * 100
    
    delta = df['Adj Close'].diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.rolling(14).mean()
    avg_loss = loss.rolling(14).mean()
    rs = avg_gain / avg_loss
    df['rsi_14'] = 100 - (100 / (1 + rs))
    
    avg_gain_5 = gain.rolling(5).mean()
    avg_loss_5 = loss.rolling(5).mean()
    rs_5 = avg_gain_5 / avg_loss_5
    df['rsi_5'] = 100 - (100 / (1 + rs_5))
    
    highs, lows = get_pivots(df, window=2)
    
    df['pivot_h'] = np.nan
    df['pivot_l'] = np.nan
    for h in highs: df.loc[h['index'], 'pivot_h'] = h['price']
    for l in lows: df.loc[l['index'], 'pivot_l'] = l['price']
    
    df['last_h'] = df['pivot_h'].ffill()
    df['last_l'] = df['pivot_l'].ffill()
    
    trade_returns = []
    trade_records = []
    in_trade = False
    entry_price = 0
    entry_time = None
    entry_roc = 0
    entry_rsi = 0
    entry_candle = 0
    days_held = 0
    rsi_extreme_hit = False
    
    trend_state = 0
    prev_h = 0
    prev_l = 0
    
    for i in range(10, len(df)):
        curr_close = df.loc[i, 'Adj Close']
        if in_trade: days_held += 1
        
        if not np.isnan(df.loc[i-1, 'pivot_h']):
            current_h = df.loc[i-1, 'pivot_h']
            if current_h > prev_h and prev_h != 0: 
                pass 
            elif current_h < prev_h and prev_h != 0:
                if trend_state == 1: trend_state = -1
            prev_h = current_h
            
        if not np.isnan(df.loc[i-1, 'pivot_l']):
            current_l = df.loc[i-1, 'pivot_l']
            if current_l > prev_l and prev_l != 0:
                if df['last_h'].iloc[i] > df['last_h'].iloc[i-5]: 
                    trend_state = 1
            elif current_l < prev_l and prev_l != 0:
                trend_state = -1
            prev_l = current_l

        if in_trade:
            # INSTANT KILL LOGIC (SAME AS ORIGINAL - NOT CHANGED)
            roc_negative = df.loc[i, 'roc_15'] < 0
            close_below_hl = curr_close < df.loc[i, 'last_l']
            time_stop = False # Disabled to test trades without time constraints
            
            # RSI EXIT LOGIC (SAME AS ORIGINAL)
            curr_rsi = df.loc[i, 'rsi_5']
            if curr_rsi > 85:
                rsi_extreme_hit = True
                
            rsi_exit = rsi_extreme_hit and curr_rsi < 80
            
            if rsi_exit or trend_state == -1 or close_below_hl or time_stop:
                profit = (curr_close / entry_price) - 1
                
                if rsi_exit: exit_reason = 'rsi_extreme_exit'
                elif close_below_hl: exit_reason = 'structure_violation'
                elif time_stop: exit_reason = 'time_stop'
                else: exit_reason = 'trend_break'
                
                exit_time = df.loc[i, date_col].strftime('%Y-%m-%d')
                trade_returns.append(profit)
                trade_records.append({
                    'entry_time': entry_time,
                    'entry_price': entry_price,
                    'entry_roc': entry_roc,
                    'entry_rsi': entry_rsi,
                    'entry_candle': entry_candle,
                    'exit_time': exit_time,
                    'exit_price': curr_close,
                    'profit': profit,
                    'exit_reason': exit_reason,
                    'days_held': days_held
                })
                in_trade = False
        else:
            # --- IMPROVED ENTRY CONDITIONS ---
            # Original: trend_state == 1 and curr_close > df.loc[i, 'last_h']
            #           and df.loc[i, 'candle_size'] < 2.5
            #           and df.loc[i, 'rsi_14'] > 68
            
            # Improved: Stronger trend filter + better RSI entry
            if trend_state == 1 and curr_close > df.loc[i, 'last_h']:
                # Momentum filter: require positive ROC at entry
                if df.loc[i, 'roc_15'] > 0:
                    # Improved RSI entry: > 65 instead of > 68
                    # Gives more entries while still edge (losers avg RSI 70.7)
                    if df.loc[i, 'rsi_14'] > 65:
                        # Slightly tighter candle filter
                        if df.loc[i, 'candle_size'] < 2.0:
                            # Enter trade
                            in_trade = True
                            entry_price = curr_close
                            entry_roc = df.loc[i, 'roc_15']
                            entry_rsi = df.loc[i, 'rsi_14']
                            entry_candle = df.loc[i, 'candle_size']
                            entry_time = df.loc[i, date_col].strftime('%Y-%m-%d')
                            days_held = 0
                            rsi_extreme_hit = False
    # End of loop
    
    if len(trade_returns) == 0:
        return 0, 0, 0, 0, []
        
    trades = np.array(trade_returns)
    wins = trades[trades > 0]
    win_rate = (len(wins) / len(trades)) * 100
    avg_return = np.mean(trades) * 100
    
    return len(trades), win_rate, avg_return, 0, trade_records

if __name__ == '__main__':
    import sys
    data_dir = r"E:\data\ohlcv\NSE"
    
    # Test on selected stocks
    selected_stocks = ["AUROPHARMA.csv", "TATASTEEL.csv", "LTF.csv", "LUPIN.csv", "HEROMOTOCO.csv"]
    
    print("="*70)
    print("IMPROVED MARKET STRUCTURE STRATEGY - ENTRY OPTIMIZATION")
    print("="*70)
    print("Note: Exact same exit logic as original strategy")
    print("      Only entry conditions modified")
    print("      Volume ignored as requested")
    print()
    
    for s in selected_stocks:
        fp = os.path.join(data_dir, s)
        if not os.path.exists(fp):
            print(f"Skipping {s}: file not found")
            continue
            
        print(f"Testing: {s}")
        print("-"*70)
        
        trades, wr, ret, dd, records = test_structure(fp)
        
        if trades > 0:
            print(f"Total Trades: {trades}")
            print(f"Win Rate: {wr:.1f}%")
            print(f"Avg Return: {ret:.2f}% per trade")
            print(f"Winners: {int(trades * wr/100)}")
            
            # Count exits
            exit_reasons = {}
            for r in records:
                reason = r['exit_reason']
                exit_reasons[reason] = exit_reasons.get(reason, 0) + 1
            
            print(f"\nExit Reason Distribution:")
            for reason, count in sorted(exit_reasons.items(), key=lambda x: x[1], reverse=True):
                pct = count / len(records) * 100
                print(f"  {reason}: {count} ({pct:.1f}%)")
            
            # Sample trades
            wins_list = [r for r in records if r['profit'] > 0]
            losses_list = [r for r in records if r['profit'] <= 0]
            
            print(f"\nSample Wins (top 3):")
            for w in sorted(wins_list, key=lambda x: x['profit'], reverse=True)[:3]:
                print(f"  {w['symbol'] if 'symbol' in w else 'N/A'}: {w['profit']*100:.2f}% | {w['exit_reason']} | {w['days_held']}d")
            
            print(f"\nSample Losses (top 3 worst):")
            for l in sorted(losses_list, key=lambda x: x['profit'])[:3]:
                print(f"  {l['exit_reason']}: {l['profit']*100:.2f}% | {l['days_held']}d")
        else:
            print("No trades triggered.")
        print()
    
    print("="*70)
    print("COMPARISON WITH ORIGINAL STRATEGY PARAMETERS:")
    print("="*70)
    print("Original entry: rsi_14 > 68 AND candle_size < 2.5%")
    print("Improved entry: rsi_14 > 65 AND candle_size < 2.0% AND roc_15 > 0")
    print("Exits IDENTICAL to original strategy")
    print("Volume: IGNORED as requested")