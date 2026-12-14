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
    """Improved strategy: ADD trend stability filter + original entry"""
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
    bars_in_current_trend = 0  # NEW: count bars in current trend
    
    for i in range(10, len(df)):
        curr_close = df.loc[i, 'Adj Close']
        if in_trade: days_held += 1
        
        if not np.isnan(df.loc[i-1, 'pivot_h']):
            current_h = df.loc[i-1, 'pivot_h']
            if current_h > prev_h and prev_h != 0: 
                pass 
            elif current_h < prev_h and prev_h != 0:
                if trend_state == 1: trend_state = -1
                bars_in_current_trend = 0  # trend changed
            prev_h = current_h
            
        if not np.isnan(df.loc[i-1, 'pivot_l']):
            current_l = df.loc[i-1, 'pivot_l']
            if current_l > prev_l and prev_l != 0:
                if df['last_h'].iloc[i] > df['last_h'].iloc[i-5]: 
                    trend_state = 1
            elif current_l < prev_l and prev_l != 0:
                trend_state = -1
            prev_l = current_l
        
        # NEW: count bars in current trend state
        if i > 10:
            if trend_state == 1:
                # Check if previous bar also had uptrend structure
                bars_in_current_trend += 1
            else:
                bars_in_current_trend = 0
        
        if in_trade:
            # ORIGINAL EXIT LOGIC (UNCHANGED)
            roc_negative = df.loc[i, 'roc_15'] < 0
            close_below_hl = curr_close < df.loc[i, 'last_l']
            time_stop = False
            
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
            # --- ENTRY WITH TREND STABILITY FILTER ---
            if trend_state == 1 and curr_close > df.loc[i, 'last_h']:
                # Original entry filters
                candle_ok = df.loc[i, 'candle_size'] < 2.5
                rsi_ok = df.loc[i, 'rsi_14'] > 68
                
                # NEW: Trend stability filter
                # Only enter if uptrend has been established for at least 3 bars
                # This avoids entering at the very start of a trend
                trend_stable = bars_in_current_trend >= 3
                
                if candle_ok and rsi_ok and trend_stable:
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
    
    print("="*80)
    print("MARKET STRUCTURE STRATEGY - TREND STABILITY FILTER")
    print("="*80)
    print("Added filter: only enter if uptrend has been ongoing for >= 3 bars")
    print("Exits: EXACTLY same as original strategy (unchanged)")
    print("Volume: IGNORED as requested")
    print()
    
    print("-"*80)
    for s in selected_stocks:
        fp = os.path.join(data_dir, s)
        if not os.path.exists(fp):
            print(f"Skipping {s}: file not found")
            continue
            
        symbol = s.replace('.csv', '')
        print(f"\n{s}:")
        print("-"*50)
        
        trades, wr, ret, dd, records = test_structure(fp)
        
        if trades > 0:
            print(f"  Total Trades: {trades}")
            print(f"  Win Rate: {wr:.1f}%")
            print(f"  Avg Return: {ret:.2f}% per trade")
            
            # Exit reasons
            exit_reasons = {}
            for r in records:
                reason = r['exit_reason']
                exit_reasons[reason] = exit_reasons.get(reason, 0) + 1
            
            print(f"  Exit Distribution:")
            for reason, count in sorted(exit_reasons.items(), key=lambda x: x[1], reverse=True):
                pct = count / len(records) * 100
                print(f"    {reason}: {count} ({pct:.1f}%)")
            
            # Sample
            wins_list = [r for r in records if r['profit'] > 0]
            losses_list = [r for r in records if r['profit'] <= 0]
            
            print(f"  Sample Wins (top 2):")
            for w in sorted(wins_list, key=lambda x: x['profit'], reverse=True)[:2]:
                print(f"    {w['exit_reason']}: {w['profit']*100:.2f}% | {w['days_held']}d")
            
            print(f"  Sample Losses (top 2 worst):")
            for l in sorted(losses_list, key=lambda x: x['profit'])[:2]:
                print(f"    {l['exit_reason']}: {l['profit']*100:.2f}% | {l['days_held']}d")
        else:
            print("  No trades triggered.")
    
    print()
    print("="*80)
    print("COMPARISON SUMMARY")
    print("="*80)
    print(f"{'Symbol':<15} {'Trades':>8} {'WR':>7} {'Ret':>9} {'vs Original'}")
    print("-"*80)
    
    # Also run original on same stocks for comparison
    def test_original(filepath):
        try:
            df = pd.read_csv(filepath)
        except:
            return 0, 0, 0, 0, []
        date_col = 'Date' if 'Date' in df.columns else 'time' if 'time' in df.columns else df.columns[0]
        df[date_col] = pd.to_datetime(df[date_col])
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
                if current_h > prev_h and prev_h != 0: pass
                elif current_h < prev_h and prev_h != 0:
                    if trend_state == 1: trend_state = -1
                prev_h = current_h
            if not np.isnan(df.loc[i-1, 'pivot_l']):
                current_l = df.loc[i-1, 'pivot_l']
                if current_l > prev_l and prev_l != 0:
                    if df['last_h'].iloc[i] > df['last_h'].iloc[i-5]: trend_state = 1
                elif current_l < prev_l and prev_l != 0:
                    trend_state = -1
                prev_l = current_l
            if in_trade:
                curr_rsi = df.loc[i, 'rsi_5']
                if curr_rsi > 85: rsi_extreme_hit = True
                rsi_exit = rsi_extreme_hit and curr_rsi < 80
                if rsi_exit or trend_state == -1 or (curr_close < df.loc[i, 'last_l']) or False:
                    profit = (curr_close / entry_price) - 1
                    if rsi_exit: exit_reason = 'rsi_extreme_exit'
                    elif curr_close < df.loc[i, 'last_l']: exit_reason = 'structure_violation'
                    elif False: exit_reason = 'time_stop'
                    else: exit_reason = 'trend_break'
                    exit_time = df.loc[i, date_col].strftime('%Y-%m-%d')
                    trade_returns.append(profit)
                    trade_records.append({'profit': profit, 'exit_reason': exit_reason, 'days_held': days_held})
                    in_trade = False
            else:
                if trend_state == 1 and curr_close > df.loc[i, 'last_h']:
                    if df.loc[i, 'candle_size'] < 2.5:
                        if df.loc[i, 'rsi_14'] > 68:
                            in_trade = True
                            entry_price = curr_close
                            entry_roc = df.loc[i, 'roc_15']
                            entry_rsi = df.loc[i, 'rsi_14']
                            entry_candle = df.loc[i, 'candle_size']
                            entry_time = df.loc[i, date_col].strftime('%Y-%m-%d')
                            days_held = 0
        if len(trade_returns) == 0: return 0, 0, 0, 0, []
        trades = np.array(trade_returns)
        wins = trades[trades > 0]
        win_rate = (len(wins) / len(trades)) * 100
        avg_return = np.mean(trades) * 100
        return len(trades), win_rate, avg_return, 0, trade_records
    
    for s in selected_stocks:
        fp = os.path.join(data_dir, s)
        if not os.path.exists(fp): continue
        symbol = s.replace('.csv', '')
        orig = test_original(fp)
        imp = test_structure(fp)
        change_wr = imp[1] - orig[1]
        change_ret = imp[2] - orig[2]
        arrow = "↑" if change_wr > 0 or change_ret > 0 else "↓"
        print(f"{symbol:<15} {imp[0]:>8} {imp[1]:>7.1f}% {imp[2]:>9.2f}% {arrow} WR:{change_wr:+.1f}% Ret:{change_ret:+.2f}%")