import pandas as pd
import numpy as np
import os
import json
import time
from concurrent.futures import ProcessPoolExecutor
import warnings
import glob
warnings.filterwarnings('ignore')

DATA_DIR = r"E:\data\ohlcv\NSE"
REGIME_MAP = r"E:\man-machine\datalist\regime_map.json"
FRICTION = 0.0045 # 0.45% round-trip friction (taxes + slippage)

def get_pivots(df, window=1):
    highs, lows = [], []
    for i in range(window, len(df) - window):
        curr = df.loc[i, 'Close']
        is_high, is_low = True, True
        for j in range(1, window + 1):
            if curr <= df.loc[i-j, 'Close'] or curr <= df.loc[i+j, 'Close']:
                is_high = False
            if curr >= df.loc[i-j, 'Close'] or curr >= df.loc[i+j, 'Close']:
                is_low = False
                
        if is_high:
            highs.append({'index': i, 'price': curr})
        if is_low:
            lows.append({'index': i, 'price': curr})
    return highs, lows

def calculate_rsi(series, period):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def test_block(block):
    symbol = block['symbol']
    start_date = block['start_date']
    end_date = block['end_date']
    regime = block['vol_quartile']
    
    file_path = os.path.join(DATA_DIR, f"{symbol}.csv")
    if not os.path.exists(file_path):
        return []
        
    try:
        df = pd.read_csv(file_path)
        df['Date'] = pd.to_datetime(df['Date'] if 'Date' in df.columns else df.columns[0])
        df = df.sort_values('Date').reset_index(drop=True)
        
        mask = (df['Date'] >= pd.to_datetime(start_date) - pd.Timedelta(days=45)) & (df['Date'] <= pd.to_datetime(end_date) + pd.Timedelta(days=45))
        df = df[mask].reset_index(drop=True)
        
        if len(df) < 30: return []
        
        close_col = 'Adj Close' if 'Adj Close' in df.columns else 'Close'
        if close_col == 'Adj Close' and 'Close' in df.columns:
            ratio = df['Adj Close'] / df['Close']
            df['High'] = df['High'] * ratio
            df['Low'] = df['Low'] * ratio
            df['Open'] = df['Open'] * ratio
        df['Close'] = df[close_col]
        
        df['daily_ret'] = df['Close'].pct_change()
        if df['daily_ret'].min() < -0.25: 
            return []
            
        df['rsi_3'] = calculate_rsi(df['Close'], 3)
        df['rsi_5'] = calculate_rsi(df['Close'], 5)
        df['rsi_8'] = calculate_rsi(df['Close'], 8)
        df['rsi_14'] = calculate_rsi(df['Close'], 14)
        
        df['prev_close'] = df['Close'].shift(1)
        df['tr1'] = df['High'] - df['Low']
        df['tr2'] = abs(df['High'] - df['prev_close'])
        df['tr3'] = abs(df['Low'] - df['prev_close'])
        df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        df['atr_14'] = df['tr'].rolling(14).mean()
        
        df['candle_size'] = (df['Close'] - df['prev_close']) / df['prev_close'] * 100
        
        highs, lows = get_pivots(df, window=3)
        df['pivot_h'] = np.nan
        df['pivot_l'] = np.nan
        for h in highs: df.loc[h['index'], 'pivot_h'] = h['price']
        for l in lows: df.loc[l['index'], 'pivot_l'] = l['price']
        
        df['confirmed_pivot_h'] = df['pivot_h'].shift(3)
        df['confirmed_pivot_l'] = df['pivot_l'].shift(3)
        
        df['last_h'] = df['confirmed_pivot_h'].ffill()
        df['last_l'] = df['confirmed_pivot_l'].ffill()
        
        valid_dates = df[(df['Date'] >= pd.to_datetime(start_date)) & (df['Date'] <= pd.to_datetime(end_date))]
        if len(valid_dates) == 0: return []
        block_start_idx = valid_dates.index[0]
        block_end_idx = valid_dates.index[-1]
        
        results = []
        trend_state = 0
        prev_h, prev_l = 0, 0
        next_valid_entry = 0
        
        for i in range(block_start_idx, block_end_idx + 1):
            if i < next_valid_entry:
                continue
                
            curr_close = df.loc[i, 'Close']
            
            if not np.isnan(df.loc[i-1, 'pivot_h']):
                current_h = df.loc[i-1, 'pivot_h']
                if current_h < prev_h and prev_h != 0: trend_state = -1
                prev_h = current_h
                
            if not np.isnan(df.loc[i-1, 'pivot_l']):
                current_l = df.loc[i-1, 'pivot_l']
                if current_l > prev_l and prev_l != 0:
                    if df['last_h'].iloc[i] > df['last_h'].iloc[i-5]: trend_state = 1
                elif current_l < prev_l and prev_l != 0:
                    trend_state = -1
                prev_l = current_l
                
            rsi_3 = df.loc[i, 'rsi_3']
            is_crossover = df.loc[i-1, 'Close'] <= df.loc[i, 'last_h']
            
            if trend_state == 1 and curr_close > df.loc[i, 'last_h'] and is_crossover and df.loc[i, 'candle_size'] < 2.5:
                if rsi_3 > 30 and rsi_3 < 80:
                    
                    entry_price = curr_close
                    entry_date = df.loc[i, 'Date']
                    atr = df.loc[i, 'atr_14']
                    stop_loss_price = entry_price - (2 * atr)
                    
                    variants = {
                        'tp_3_pct': {'tp': entry_price * 1.03, 'type': 'fixed'},
                        'tp_5_pct': {'tp': entry_price * 1.05, 'type': 'fixed'},
                        'tp_8_pct': {'tp': entry_price * 1.08, 'type': 'fixed'},
                        'rsi_5_exit': {'col': 'rsi_5', 'type': 'indicator', 'extreme_hit': False},
                        'rsi_8_exit': {'col': 'rsi_8', 'type': 'indicator', 'extreme_hit': False},
                        'rsi_14_exit': {'col': 'rsi_14', 'type': 'indicator', 'extreme_hit': False},
                        'structure_exit': {'type': 'structure'}
                    }
                    
                    for v_name, v_rules in variants.items():
                        trade_result = None
                        days_held = 0
                        
                        for j in range(i+1, len(df)):
                            days_held += 1
                            eval_low = df.loc[j, 'Low']
                            eval_high = df.loc[j, 'High']
                            eval_close = df.loc[j, 'Close']
                            
                            if eval_low <= stop_loss_price:
                                eval_open = df.loc[j, 'Open']
                                exit_price = min(stop_loss_price, eval_open)
                                profit = (exit_price / entry_price) - 1 - FRICTION
                                trade_result = {'variant': v_name, 'profit': profit, 'exit': 'stop_loss', 'days': days_held}
                                break
                                
                            if v_rules['type'] == 'fixed':
                                if eval_high >= v_rules['tp']:
                                    eval_open = df.loc[j, 'Open']
                                    exit_price = max(v_rules['tp'], eval_open)
                                    profit = (exit_price / entry_price) - 1 - FRICTION
                                    trade_result = {'variant': v_name, 'profit': profit, 'exit': 'take_profit', 'days': days_held}
                                    break
                            elif v_rules['type'] == 'indicator':
                                curr_rsi = df.loc[j, v_rules['col']]
                                if curr_rsi >= 80:
                                    v_rules['extreme_hit'] = True
                                if v_rules['extreme_hit'] and curr_rsi < 80:
                                    profit = (eval_close / entry_price) - 1 - FRICTION
                                    trade_result = {'variant': v_name, 'profit': profit, 'exit': 'rsi_exhaust', 'days': days_held}
                                    break
                            elif v_rules['type'] == 'structure':
                                if eval_close < df.loc[j, 'last_l']:
                                    profit = (eval_close / entry_price) - 1 - FRICTION
                                    trade_result = {'variant': v_name, 'profit': profit, 'exit': 'structure_violation', 'days': days_held}
                                    break
                        
                        if not trade_result:
                            profit = (df.loc[len(df)-1, 'Close'] / entry_price) - 1 - FRICTION
                            trade_result = {'variant': v_name, 'profit': profit, 'exit': 'end_of_block', 'days': days_held}
                            
                        results.append({
                            'symbol': symbol,
                            'entry_date': entry_date.strftime('%Y-%m-%d'),
                            'regime': regime,
                            'variant': v_name,
                            'profit': trade_result['profit'],
                            'exit_reason': trade_result['exit'],
                            'days_held': trade_result['days']
                        })
                    
                    max_exit_index = i + max([r['days_held'] for r in results[-len(variants):]])
                    next_valid_entry = max_exit_index
                
        return results
    except Exception as e:
        return []

if __name__ == "__main__":
    with open(REGIME_MAP, 'r') as f:
        regime_data = json.load(f)
        
    all_blocks = []
    for regime_name, blocks in regime_data.items():
        if regime_name == "thresholds": continue
        for b in blocks:
            b['vol_quartile'] = regime_name
            all_blocks.append(b)
            
    # Run on NBFC ONLY so it takes 15 seconds
    target_files = [r"E:\man-machine\shunya\ohlcv\ind_niftyNBFC_list.csv"]
    allowed_symbols = set()
    for idx_file in target_files:
        idx_df = pd.read_csv(idx_file)
        sym_col = [c for c in idx_df.columns if 'Symbol' in c or 'symbol' in c.lower()]
        if sym_col:
            allowed_symbols.update([str(s).strip() for s in idx_df[sym_col[0]].dropna().tolist()])
            
    test_blocks = [b for b in all_blocks if b['symbol'] in allowed_symbols]
    print(f"Running 3-Day Pivot Backtest on {len(test_blocks)} NBFC blocks...")
    
    final_trades = []
    start_time = time.time()
    
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        results = executor.map(test_block, test_blocks)
        for r in results:
            if r: final_trades.extend(r)
            
    df_results = pd.DataFrame(final_trades)
    
    if len(df_results) > 0:
        summary = df_results.groupby(['regime', 'variant']).agg(
            total_trades=('profit', 'count'),
            win_rate=('profit', lambda x: (x > 0).mean() * 100),
            avg_profit=('profit', lambda x: x.mean() * 100),
            avg_days=('days_held', 'mean')
        ).round(2)
        
        print("\n=== 3-DAY PIVOT PERFORMANCE (NBFC ONLY) ===")
        print(summary.to_string())
        
        q4_trades = df_results[df_results['regime'] == 'Q4_Extreme_Vol']
        if len(q4_trades) > 0:
            distinct_stocks = df_results['symbol'].nunique()
            print("\n=== METRICS ===")
            print(f"Distinct Stocks Traded: {distinct_stocks}")
            print(f"Q4 Extreme Vol Trades: {len(q4_trades)}")
            print(f"Overall Trades Per Stock Per Annum (assuming 10 yrs): {(len(df_results) / distinct_stocks) / 10:.2f}")
    else:
        print("No trades found.")
