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
            # INSTANT KILL LOGIC
            roc_negative = df.loc[i, 'roc_15'] < 0
            close_below_hl = curr_close < df.loc[i, 'last_l']
            time_stop = False # Disabled to test trades without time constraints
            
            # RSI EXIT LOGIC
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
            if trend_state == 1 and curr_close > df.loc[i, 'last_h']:
                # Momentum and Exhaustion Filters
                if df.loc[i, 'candle_size'] < 2.5:
                    in_trade = True
                    entry_price = curr_close
                    entry_roc = df.loc[i, 'roc_15']
                    entry_rsi = df.loc[i, 'rsi_14']
                    entry_candle = df.loc[i, 'candle_size']
                    entry_time = df.loc[i, date_col].strftime('%Y-%m-%d')
                    days_held = 0
                    rsi_extreme_hit = False
                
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
    
    # Pass the CSV list as a command line argument, or default to the Nifty 200 Momentum 30 list
    index_csv = sys.argv[1] if len(sys.argv) > 1 else r"E:\man-machine\datalist\ind_nifty200Momentum30_list.csv"
    
    try:
        index_df = pd.read_csv(index_csv)
        sym_col = [c for c in index_df.columns if 'Symbol' in c][0]
        selected_symbols = index_df[sym_col].dropna().tolist()
        selected_stocks = [str(s).strip() + ".csv" for s in selected_symbols]
    except Exception as e:
        print(f"Error loading {index_csv}: {e}")
        selected_stocks = []

    stocks = [s for s in selected_stocks if os.path.exists(os.path.join(data_dir, s))]
    list_name = os.path.basename(index_csv).replace('.csv', '')
    
    print(f"Testing Pure Market Structure Strategy across {len(stocks)} stocks from {list_name} for 2016-2020...")
    
    total_trades = 0
    total_wins = 0
    sum_rets = 0
    
    all_losses = []
    all_wins = []
    all_trades = {}
    
    for s in stocks:
        fp = os.path.join(data_dir, s)
        stock_name = s.replace('.csv', '')
        trades, wr, ret, dd, records = test_structure(fp)
        
        if trades > 0:
            total_trades += trades
            total_wins += trades * (wr / 100)
            sum_rets += trades * ret
            all_trades[stock_name] = records
            for r in records:
                if r['profit'] < 0:
                    all_losses.append(r)
                else:
                    all_wins.append(r)
            
    if total_trades > 0:
        print("\n" + "="*75)
        print(f"OVERALL PORTFOLIO PERFORMANCE ({len(stocks)} STOCKS, 2016-2020)")
        print("="*75)
        print(f"Total Trades : {total_trades}")
        print(f"Win Rate     : {(total_wins/total_trades)*100:.1f}%")
        print(f"Avg Return   : {sum_rets/total_trades:.2f}% per trade")
        
        # Diagnostics
        print("\n" + "="*75)
        print("DIAGNOSTICS: WHERE ARE WE LOSING?")
        print("="*75)
        
        sv_exits = [r for r in all_losses if r['exit_reason'] == 'structure_violation']
        ts_exits = [r for r in all_losses if r['exit_reason'] == 'time_stop']
        tb_exits = [r for r in all_losses if r['exit_reason'] == 'trend_break']
        
        avg_loss = np.mean([r['profit'] for r in all_losses]) * 100 if all_losses else 0
        avg_win = np.mean([r['profit'] for r in all_wins]) * 100 if all_wins else 0
        
        avg_days_losing = np.mean([r['days_held'] for r in all_losses]) if all_losses else 0
        avg_days_winning = np.mean([r['days_held'] for r in all_wins]) if all_wins else 0
        
        avg_roc_losing = np.mean([r['entry_roc'] for r in all_losses]) if all_losses else 0
        avg_roc_winning = np.mean([r['entry_roc'] for r in all_wins]) if all_wins else 0
        
        avg_rsi_losing = np.mean([r['entry_rsi'] for r in all_losses if not np.isnan(r['entry_rsi'])]) if all_losses else 0
        avg_rsi_winning = np.mean([r['entry_rsi'] for r in all_wins if not np.isnan(r['entry_rsi'])]) if all_wins else 0
        
        avg_candle_losing = np.mean([r['entry_candle'] for r in all_losses]) if all_losses else 0
        avg_candle_winning = np.mean([r['entry_candle'] for r in all_wins]) if all_wins else 0
        
        print(f"Total Losing Trades: {len(all_losses)}")
        if all_losses:
            print(f"  - Exited via Structure Violation (Instant Kill) : {len(sv_exits)} ({len(sv_exits)/len(all_losses)*100:.1f}%)")
            print(f"  - Exited via Time Stop (7-day rule)             : {len(ts_exits)} ({len(ts_exits)/len(all_losses)*100:.1f}%)")
            print(f"  - Exited via Trend Break (Normal Pivot Confirm) : {len(tb_exits)} ({len(tb_exits)/len(all_losses)*100:.1f}%)")
        print(f"\nAverage Loss Size: {avg_loss:.2f}%")
        if avg_loss != 0:
            print(f"Average Win Size : {avg_win:.2f}% (Reward/Risk Ratio: {abs(avg_win/avg_loss):.2f})")
        print(f"\nAverage Days Held (Losers) : {avg_days_losing:.1f} days")
        print(f"Average Days Held (Winners): {avg_days_winning:.1f} days")
        print(f"\nAverage ROC Momentum at Entry (Losers) : {avg_roc_losing:.2f}%")
        print(f"Average ROC Momentum at Entry (Winners): {avg_roc_winning:.2f}%")
        print(f"\nAverage RSI at Entry (Losers) : {avg_rsi_losing:.1f}")
        print(f"Average RSI at Entry (Winners): {avg_rsi_winning:.1f}")
        print(f"\nAverage Candle Size at Entry (Losers) : +{avg_candle_losing:.2f}%")
        print(f"Average Candle Size at Entry (Winners): +{avg_candle_winning:.2f}%")
        
        # Dump the new bundle
        with open(__file__, 'r') as f:
            strategy_code = f.read()
            
        bundle = {
            'strategy_name': f'Pure Market Structure (Adjusted {list_name} 2016-2020)',
            'strategy_code': strategy_code,
            'results_summary': {
                'total_trades': total_trades,
                'win_rate': round((total_wins/total_trades)*100, 2),
                'avg_return_percent': round(sum_rets/total_trades, 2)
            },
            'trade_log': all_trades
        }
        
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        out_path = fr"E:\github\ohlcv\strategies\reports\market_structure_adjusted_{list_name}_2016_2020_{timestamp}.json"
        with open(out_path, 'w') as f:
            json.dump(bundle, f, indent=4)
        print(f"\nSaved report to: {out_path}")
    else:
        print("No trades triggered.")
