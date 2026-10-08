import pandas as pd
import numpy as np
import os
import json
import time
from concurrent.futures import ProcessPoolExecutor
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = r"E:\data\ohlcv\NSE"
REGIME_MAP = r"E:\man-machine\datalist\regime_map.json"
FRICTION = 0.0045 # 0.45% round-trip friction (taxes + slippage)

def get_pivots(df, window=2):
    highs, lows = [], []
    for i in range(window, len(df) - window):
        curr = df.loc[i, 'Close']
        if curr > df.loc[i-1, 'Close'] and curr > df.loc[i-2, 'Close'] and curr > df.loc[i+1, 'Close'] and curr > df.loc[i+2, 'Close']:
            highs.append({'index': i, 'price': curr})
        if curr < df.loc[i-1, 'Close'] and curr < df.loc[i-2, 'Close'] and curr < df.loc[i+1, 'Close'] and curr < df.loc[i+2, 'Close']:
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
    
    # THE REGIME FILTER RULE: Do not trade Market Structure Breakouts in Q1 Low Volatility!
    if regime == 'Q1_Low_Vol':
        return []
    
    file_path = os.path.join(DATA_DIR, f"{symbol}.csv")
    if not os.path.exists(file_path):
        return []
        
    try:
        # Load slightly before the block to get indicator context
        df = pd.read_csv(file_path)
        df['Date'] = pd.to_datetime(df['Date'] if 'Date' in df.columns else df.columns[0])
        df = df.sort_values('Date').reset_index(drop=True)
        
        # We need ~45 days of context before the block starts for RSI and SMA
        # We also need ~45 days of context AFTER the block ends so trades don't artificially timeout!
        mask = (df['Date'] >= pd.to_datetime(start_date) - pd.Timedelta(days=45)) & (df['Date'] <= pd.to_datetime(end_date) + pd.Timedelta(days=45))
        df = df[mask].reset_index(drop=True)
        
        if len(df) < 30: return []
        
        close_col = 'Adj Close' if 'Adj Close' in df.columns else 'Close'
        
        # CRITICAL FIX: Scale High/Low to match Adjusted Close to prevent instant 95% win rates
        if close_col == 'Adj Close' and 'Close' in df.columns:
            ratio = df['Adj Close'] / df['Close']
            df['High'] = df['High'] * ratio
            df['Low'] = df['Low'] * ratio
            df['Open'] = df['Open'] * ratio
            
        df['Close'] = df[close_col]
        
        # 1. ANOMALY FILTER
        df['daily_ret'] = df['Close'].pct_change()
        if df['daily_ret'].min() < -0.25: # Drop blocks with >25% single day crashes (splits/data errors)
            return []
            
        # 2. INDICATORS
        df['rsi_3'] = calculate_rsi(df['Close'], 3)
        df['rsi_5'] = calculate_rsi(df['Close'], 5)
        df['rsi_8'] = calculate_rsi(df['Close'], 8)
        df['rsi_14'] = calculate_rsi(df['Close'], 14)
        
        # ATR Calculation
        df['prev_close'] = df['Close'].shift(1)
        df['tr1'] = df['High'] - df['Low']
        df['tr2'] = abs(df['High'] - df['prev_close'])
        df['tr3'] = abs(df['Low'] - df['prev_close'])
        df['tr'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        df['atr_14'] = df['tr'].rolling(14).mean()
        
        df['candle_size'] = (df['Close'] - df['prev_close']) / df['prev_close'] * 100
        
        highs, lows = get_pivots(df, window=2)
        df['pivot_h'] = np.nan
        df['pivot_l'] = np.nan
        for h in highs: df.loc[h['index'], 'pivot_h'] = h['price']
        for l in lows: df.loc[l['index'], 'pivot_l'] = l['price']
        
        # CRITICAL FIX: Lookahead Bias Removal
        # A pivot at day T is not confirmed until the close of day T+2. 
        # We must shift the pivots by 2 before forward filling so the engine doesn't cheat.
        df['confirmed_pivot_h'] = df['pivot_h'].shift(2)
        df['confirmed_pivot_l'] = df['pivot_l'].shift(2)
        
        df['last_h'] = df['confirmed_pivot_h'].ffill()
        df['last_l'] = df['confirmed_pivot_l'].ffill()
        
        # Find the start and end index of the actual block for entries
        valid_dates = df[(df['Date'] >= pd.to_datetime(start_date)) & (df['Date'] <= pd.to_datetime(end_date))]
        if len(valid_dates) == 0: return []
        block_start_idx = valid_dates.index[0]
        block_end_idx = valid_dates.index[-1]
        
        results = []
        trend_state = 0
        prev_h, prev_l = 0, 0
        next_valid_entry = 0
        
        # We can now take multiple trades per block, but we ONLY enter during the official block dates!
        for i in range(block_start_idx, block_end_idx + 1):
            if i < next_valid_entry:
                continue
                
            curr_close = df.loc[i, 'Close']
            
            # Track Trend State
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
                
            # ENTRY TRIGGER
            # Must be in uptrend, break above last high, anti-climax candle
            # Also must be a TRUE crossover today (yesterday was below or equal to pivot)
            rsi_3 = df.loc[i, 'rsi_3']
            is_crossover = df.loc[i-1, 'Close'] <= df.loc[i, 'last_h']
            
            if trend_state == 1 and curr_close > df.loc[i, 'last_h'] and is_crossover and df.loc[i, 'candle_size'] < 2.5:
                if rsi_3 > 30 and rsi_3 < 80: # Loosened RSI(3) filter
                    
                    entry_price = curr_close
                    entry_date = df.loc[i, 'Date']
                    atr = df.loc[i, 'atr_14']
                    
                    # Dynamic ATR Stop Loss (2x ATR)
                    stop_loss_price = entry_price - (2 * atr)
                    
                    # Optimized Macro-Exits Only
                    variants = {
                        'tp_8_pct': {'tp': entry_price * 1.08, 'type': 'fixed'},
                        'rsi_14_exit': {'col': 'rsi_14', 'type': 'indicator', 'extreme_hit': False}
                    }
                    
                    for v_name, v_rules in variants.items():
                        trade_result = None
                        days_held = 0
                        
                        # Walk forward to find exit for this variant
                        for j in range(i+1, len(df)):
                            days_held += 1
                            eval_low = df.loc[j, 'Low']
                            eval_high = df.loc[j, 'High']
                            eval_close = df.loc[j, 'Close']
                            
                            # Universal ATR Stop Loss Check
                            if eval_low <= stop_loss_price:
                                # Brutal Reality: If it gapped down below our stop, we get filled at the open.
                                eval_open = df.loc[j, 'Open']
                                exit_price = min(stop_loss_price, eval_open)
                                profit = (exit_price / entry_price) - 1 - FRICTION
                                trade_result = {'variant': v_name, 'profit': profit, 'exit': 'stop_loss', 'days': days_held}
                                break
                                
                            # Variant Specific Exits
                            if v_rules['type'] == 'fixed':
                                if eval_high >= v_rules['tp']:
                                    # Gap Up Bonus: If it gapped up above our TP, we get filled at the open.
                                    eval_open = df.loc[j, 'Open']
                                    exit_price = max(v_rules['tp'], eval_open)
                                    profit = (exit_price / entry_price) - 1 - FRICTION
                                    trade_result = {'variant': v_name, 'profit': profit, 'exit': 'take_profit', 'days': days_held}
                                    break
                            
                            elif v_rules['type'] == 'indicator':
                                curr_rsi = df.loc[j, v_rules['col']]
                                
                                # Check if it crossed 80
                                if curr_rsi >= 80:
                                    v_rules['extreme_hit'] = True
                                    
                                # Exit when it drops back below 80
                                if v_rules['extreme_hit'] and curr_rsi < 80:
                                    profit = (eval_close / entry_price) - 1 - FRICTION
                                    trade_result = {'variant': v_name, 'profit': profit, 'exit': 'rsi_exhaust', 'days': days_held}
                                    break
                                    
                            elif v_rules['type'] == 'structure':
                                if eval_close < df.loc[j, 'last_l']:
                                    profit = (eval_close / entry_price) - 1 - FRICTION
                                    trade_result = {'variant': v_name, 'profit': profit, 'exit': 'structure_violation', 'days': days_held}
                                    break
                        
                        # If trade never closed by end of block, close it at market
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
                    
                    # To allow multiple trades per block but prevent overlapping chaos,
                    # we wait until the longest variant closes before looking for a new setup.
                    max_exit_index = i + max([r['days_held'] for r in results[-len(variants):]])
                    next_valid_entry = max_exit_index
                
        return results
    except Exception as e:
        return []

if __name__ == "__main__":
    print("Loading Regime Map...")
    with open(REGIME_MAP, 'r') as f:
        regime_data = json.load(f)
        
    all_blocks = []
    for regime_name, blocks in regime_data.items():
        if regime_name == "thresholds": continue
        # Inject quartile name into the block dict
        for b in blocks:
            b['vol_quartile'] = regime_name
            all_blocks.append(b)
            
    print(f"Loaded {len(all_blocks)} historical regime blocks.")
    
    # Filter for the highest-frequency, cleanest-structure indices
    import glob
    index_files = glob.glob(r"E:\man-machine\datalist\*.csv") + glob.glob(r"E:\man-machine\shunya\ohlcv\*.csv")
    target_files = [f for f in index_files if 'niftypharmalist' in f or 'niftyIndiaFPI150' in f or 'niftylargemidcap250' in f]
    
    allowed_symbols = set()
    for idx_file in target_files:
        try:
            idx_df = pd.read_csv(idx_file)
            sym_col = [c for c in idx_df.columns if 'Symbol' in c or 'symbol' in c.lower()]
            if sym_col:
                allowed_symbols.update([str(s).strip() for s in idx_df[sym_col[0]].dropna().tolist()])
        except Exception as e:
            pass
            
    test_blocks = [b for b in all_blocks if b['symbol'] in allowed_symbols]
    print(f"Filtered down to {len(test_blocks)} blocks belonging to Pharma, FPI 150, and LargeMidcap 250.")
    print(f"Running Optimized Backtest (No Q1) on {len(test_blocks)} blocks...")
    
    final_trades = []
    start_time = time.time()
    
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        results = executor.map(test_block, test_blocks)
        for r in results:
            if r: final_trades.extend(r)
            
    print(f"Backtest completed in {time.time() - start_time:.2f} seconds.")
    
    df_results = pd.DataFrame(final_trades)
    
    if len(df_results) > 0:
        print("\n=== MULTI-VARIANT REGIME PERFORMANCE MATRIX ===")
        # Group by Regime and then by Variant
        summary = df_results.groupby(['regime', 'variant']).agg(
            total_trades=('profit', 'count'),
            win_rate=('profit', lambda x: (x > 0).mean() * 100),
            avg_profit=('profit', lambda x: x.mean() * 100),
            avg_days=('days_held', 'mean')
        ).round(2)
        
        summary_str = summary.to_string()
        print(summary_str)
        
        summary.to_csv("E:/github/ohlcv/output/regime_variant_matrix.csv")
        print("\nSaved detailed matrix to output/regime_variant_matrix.csv")
        
        # Export Raw Trade Logs
        raw_trades_path = "E:/github/ohlcv/output/regime_raw_trades.csv"
        df_results.to_csv(raw_trades_path, index=False)
        print(f"Saved raw trade logs to {raw_trades_path}")
        
    else:
        print("No trades found.")
