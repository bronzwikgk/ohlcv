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

def test_structure_original(filepath):
    """Original strategy entry: rsi_14 > 68 AND candle_size < 2.5%"""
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
            # ORIGINAL EXIT LOGIC (SAME AS IMPROVED)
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
            # ORIGINAL ENTRY CONDITION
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
                        rsi_extreme_hit = False
    # End of loop
    
    if len(trade_returns) == 0:
        return 0, 0, 0, 0, []
        
    trades = np.array(trade_returns)
    wins = trades[trades > 0]
    win_rate = (len(wins) / len(trades)) * 100
    avg_return = np.mean(trades) * 100
    
    return len(trades), win_rate, avg_return, 0, trade_records

# Improved strategy (copy the function from above, simplified)
def test_structure_improved(filepath):
    """Improved strategy entry: rsi_14 > 65 AND candle_size < 2.0% AND roc_15 > 0"""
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
            # SAME EXIT LOGIC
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
            # IMPROVED ENTRY CONDITION
            if trend_state == 1 and curr_close > df.loc[i, 'last_h']:
                if df.loc[i, 'roc_15'] > 0:
                    if df.loc[i, 'rsi_14'] > 65:
                        if df.loc[i, 'candle_size'] < 2.0:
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

# Test on selected stocks
selected_stocks = ["AUROPHARMA.csv", "TATASTEEL.csv", "LTF.csv", "LUPIN.csv", "HEROMOTOCO.csv"]
data_dir = r"E:\data\ohlcv\NSE"

print("="*80)
print("STRATEGY COMPARISON: ORIGINAL vs IMPROVED ENTRY CONDITIONS")
print("="*80)
print()
print("Original entry: trend_state==1 AND close>last_h AND candle<2.5% AND rsi_14>68")
print("Improved entry: trend_state==1 AND close>last_h AND roc_15>0 AND rsi_14>65 AND candle<2.0%")
print("Exits: IDENTICAL in both strategies")
print("Period: 2016-2020 (5 years)")
print()
print("-"*80)

results_original = []
results_improved = []

for s in selected_stocks:
    fp = os.path.join(data_dir, s)
    if not os.path.exists(fp):
        print(f"Skipping {s}: file not found")
        continue
        
    symbol = s.replace('.csv', '')
    print(f"{symbol}:")
    print("-"*60)
    
    # Original strategy
    trades_orig, wr_orig, ret_orig, dd_orig, records_orig = test_structure_original(fp)
    results_original.append({
        'symbol': symbol,
        'trades': trades_orig,
        'win_rate': wr_orig,
        'avg_return': ret_orig
    })
    
    # Improved strategy
    trades_imp, wr_imp, ret_imp, dd_imp, records_imp = test_structure_improved(fp)
    results_improved.append({
        'symbol': symbol,
        'trades': trades_imp,
        'win_rate': wr_imp,
        'avg_return': ret_imp
    })
    
    print(f"  Original: {trades_orig} trades, {wr_orig:.1f}% win rate, {ret_orig:.2f}% avg return")
    print(f"  Improved: {trades_imp} trades, {wr_imp:.1f}% win rate, {ret_imp:.2f}% avg return")
    print()

# Summary comparison
print("="*80)
print("SUMMARY COMPARISON")
print("="*80)
print(f"{'Symbol':<15} {'Original Trades':>14} {'Imp Trades':>13} {'Orig WR':>8} {'Imp WR':>8} {'Orig Ret':>10} {'Imp Ret':>10}")
print("-"*80)

orig_total = sum(r['trades'] for r in results_original)
imp_total = sum(r['trades'] for r in results_improved)
orig_wr_avg = sum(r['trades']*r['win_rate'] for r in results_original) / orig_total if orig_total > 0 else 0
imp_wr_avg = sum(r['trades']*r['win_rate'] for r in results_improved) / imp_total if imp_total > 0 else 0
orig_ret_avg = sum(r['trades']*r['avg_return'] for r in results_original) / orig_total if orig_total > 0 else 0
imp_ret_avg = sum(r['trades']*r['avg_return'] for r in results_improved) / imp_total if imp_total > 0 else 0

for o, i in zip(results_original, results_improved):
    print(f"{o['symbol']:<15} {o['trades']:>14} {i['trades']:>13} {o['win_rate']:>8.1f} {i['win_rate']:>8.1f} {o['avg_return']:>10.2f} {i['avg_return']:>10.2f}")

print("-"*80)
print(f"{'TOTAL':<15} {orig_total:>14} {imp_total:>13} {'':>8} {'':>8} {orig_ret_avg:>10.2f} {imp_ret_avg:>10.2f}")
print(f"{'AVG WIN RATE':<15} {'':>14} {'':>13} {orig_wr_avg:>8.1f} {imp_wr_avg:>8.1f} {'':>10} {'':>10}")
print("="*80)

# Key insights
print()
print("KEY INSIGHTS:")
print(f"  - Original avg win rate: {orig_wr_avg:.1f}%")
print(f"  - Improved avg win rate: {imp_wr_avg:.1f}%")
print(f"  - Win rate change: {imp_wr_avg - orig_wr_avg:+.1f} percentage points")
print(f"  - Original avg return: {orig_ret_avg:.2f}% per trade")
print(f"  - Improved avg return: {imp_ret_avg:.2f}% per trade")
print(f"  - Return change: {imp_ret_avg - orig_ret_avg:+.2f} percentage points")
print()
if imp_wr_avg > orig_wr_avg:
    print("  -> IMPROVED strategy has HIGHER win rate!")
else:
    print("  -> Original strategy has HIGHER win rate")
    
if imp_ret_avg > orig_ret_avg:
    print("  -> IMPROVED strategy has HIGHER avg return!")
else:
    print("  -> Original strategy has HIGHER avg return")