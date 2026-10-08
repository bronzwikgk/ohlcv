import pandas as pd
import numpy as np
import os
import json
import warnings
warnings.filterwarnings('ignore')

def get_pivots(df, window=2):
    highs = []
    lows = []
    for i in range(2, len(df) - 1):
        curr = df.loc[i, 'Close']
        if curr > df.loc[i-1, 'Close'] and curr > df.loc[i-2, 'Close'] and curr > df.loc[i+1, 'Close']:
            highs.append({'index': i, 'price': curr})
        if curr < df.loc[i-1, 'Close'] and curr < df.loc[i-2, 'Close'] and curr < df.loc[i+1, 'Close']:
            lows.append({'index': i, 'price': curr})
    return highs, lows

def test_structure(filepath):
    try:
        df = pd.read_csv(filepath)
    except:
        return 0, 0, 0, 0, []
        
    date_col = 'Date' if 'Date' in df.columns else 'time' if 'time' in df.columns else df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values(date_col).reset_index(drop=True)
    
    df['roc_15'] = df['Close'].pct_change(15) * 100
    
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
    days_held = 0
    
    trend_state = 0
    prev_h = 0
    prev_l = 0
    
    for i in range(10, len(df)):
        curr_close = df.loc[i, 'Close']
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
            # INSTANT KILL LOGIC to prevent slow bleeds
            roc_negative = df.loc[i, 'roc_15'] < 0
            close_below_hl = curr_close < df.loc[i, 'last_l']
            time_stop = days_held >= 7 and curr_close < entry_price
            
            if trend_state == -1 or close_below_hl or time_stop:
                profit = (curr_close / entry_price) - 1
                
                if close_below_hl: exit_reason = 'structure_violation'
                elif time_stop: exit_reason = 'time_stop'
                else: exit_reason = 'trend_break'
                
                exit_time = df.loc[i, date_col].strftime('%Y-%m-%d')
                trade_returns.append(profit)
                trade_records.append({
                    'entry_time': entry_time,
                    'entry_price': entry_price,
                    'exit_time': exit_time,
                    'exit_price': curr_close,
                    'profit': profit,
                    'exit_reason': exit_reason,
                    'days_held': days_held
                })
                in_trade = False
        else:
            if trend_state == 1 and curr_close > df.loc[i, 'last_h']:
                in_trade = True
                entry_price = curr_close
                entry_time = df.loc[i, date_col].strftime('%Y-%m-%d')
                days_held = 0
                
    if len(trade_returns) == 0:
        return 0, 0, 0, 0, []
        
    trades = np.array(trade_returns)
    wins = trades[trades > 0]
    win_rate = (len(wins) / len(trades)) * 100
    avg_return = np.mean(trades) * 100
    
    return len(trades), win_rate, avg_return, 0, trade_records

if __name__ == '__main__':
    data_dir = r"E:\github\ohlcv\data\market\nse\mstock"
    stocks = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
    
    print(f"Testing Pure Market Structure Strategy across {len(stocks)} stocks...")
    print("This may take 1-2 minutes...")
    
    total_trades = 0
    total_wins = 0
    sum_rets = 0
    
    all_losses = []
    all_wins = []
    
    for s in stocks:
        fp = os.path.join(data_dir, s)
        trades, wr, ret, dd, records = test_structure(fp)
        if trades > 0:
            total_trades += trades
            total_wins += trades * (wr / 100)
            sum_rets += trades * ret
            for r in records:
                if r['profit'] < 0:
                    all_losses.append(r)
                else:
                    all_wins.append(r)
            
    if total_trades > 0:
        print("\n" + "="*75)
        print("OVERALL PORTFOLIO PERFORMANCE (ALL STOCKS)")
        print("="*75)
        print(f"Total Trades : {total_trades}")
        print(f"Win Rate     : {(total_wins/total_trades)*100:.1f}%")
        print(f"Avg Return   : {sum_rets/total_trades:.2f}% per trade")
        
        # Diagnostics
        print("\n" + "="*75)
        print("DIAGNOSTICS: WHERE ARE WE LOSING?")
        print("="*75)
        
        sl_exits = [r for r in all_losses if r['exit_reason'] == 'stop_loss']
        tb_exits = [r for r in all_losses if r['exit_reason'] == 'trend_break']
        
        avg_loss = np.mean([r['profit'] for r in all_losses]) * 100
        avg_win = np.mean([r['profit'] for r in all_wins]) * 100
        
        avg_days_losing = np.mean([r['days_held'] for r in all_losses])
        avg_days_winning = np.mean([r['days_held'] for r in all_wins])
        
        print(f"Total Losing Trades: {len(all_losses)}")
        print(f"  - Exited via Stop Loss   (Hard Hit)   : {len(sl_exits)} ({len(sl_exits)/len(all_losses)*100:.1f}%)")
        print(f"  - Exited via Trend Break (Slow Bleed) : {len(tb_exits)} ({len(tb_exits)/len(all_losses)*100:.1f}%)")
        print(f"\nAverage Loss Size: {avg_loss:.2f}%")
        print(f"Average Win Size : {avg_win:.2f}% (Reward/Risk Ratio: {abs(avg_win/avg_loss):.2f})")
        print(f"\nAverage Days Held (Losers) : {avg_days_losing:.1f} days")
        print(f"Average Days Held (Winners): {avg_days_winning:.1f} days")
