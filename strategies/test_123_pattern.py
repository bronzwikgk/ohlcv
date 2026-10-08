import pandas as pd
import numpy as np
import os
import json
import time
import glob
from concurrent.futures import ProcessPoolExecutor

DATA_DIR = r"E:\data\ohlcv\NSE"
FRICTION = 0.0045 # 0.45%
START_DATE = '2024-01-01'

def get_pivots(df, window=2):
    highs, lows = [], []
    for i in range(window, len(df) - window):
        curr = df.loc[i, 'Close']
        if curr > df.loc[i-1, 'Close'] and curr > df.loc[i-2, 'Close'] and curr > df.loc[i+1, 'Close'] and curr > df.loc[i+2, 'Close']:
            highs.append({'index': i, 'price': curr})
        if curr < df.loc[i-1, 'Close'] and curr < df.loc[i-2, 'Close'] and curr < df.loc[i+1, 'Close'] and curr < df.loc[i+2, 'Close']:
            lows.append({'index': i, 'price': curr})
    return highs, lows

def calculate_atr(df, period=14):
    high_low = df['High'] - df['Low']
    high_close = (df['High'] - df['Close'].shift()).abs()
    low_close = (df['Low'] - df['Close'].shift()).abs()
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = np.max(ranges, axis=1)
    return true_range.rolling(period).mean()

def calculate_rsi(series, period=14):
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
    
    if regime == 'Q1_Low_Vol': return []
    if end_date < START_DATE: return []
    
    file_path = os.path.join(DATA_DIR, f"{symbol}.csv")
    if not os.path.exists(file_path): return []
        
    try:
        df = pd.read_csv(file_path)
        df['Date'] = pd.to_datetime(df['Date'] if 'Date' in df.columns else df.columns[0])
        df = df.sort_values('Date').reset_index(drop=True)
        
        close_col = 'Adj Close' if 'Adj Close' in df.columns else 'Close'
        if close_col == 'Adj Close' and 'Close' in df.columns:
            ratio = df['Adj Close'] / df['Close']
            df['High'] = df['High'] * ratio
            df['Low'] = df['Low'] * ratio
            df['Open'] = df['Open'] * ratio
            df['Close'] = df['Adj Close']
        else:
            df['Close'] = df[close_col]
            
        df['prev_close'] = df['Close'].shift(1)
        
        highs, lows = get_pivots(df, window=2)
        df['pivot_h'] = np.nan
        df['pivot_l'] = np.nan
        for h in highs: df.loc[h['index'], 'pivot_h'] = h['price']
        for l in lows: df.loc[l['index'], 'pivot_l'] = l['price']
        
        df['confirmed_pivot_h'] = df['pivot_h'].shift(2)
        df['confirmed_pivot_l'] = df['pivot_l'].shift(2)
        
        df['last_h'] = df['confirmed_pivot_h'].ffill()
        df['last_l'] = df['confirmed_pivot_l'].ffill()
        
        df['EMA_8'] = df['Close'].ewm(span=8, adjust=False).mean()
        df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
        df['rsi_5'] = calculate_rsi(df['Close'], 5)
        df['rsi_8'] = calculate_rsi(df['Close'], 8)
        df['rsi_14'] = calculate_rsi(df['Close'], 14)
        df['atr'] = calculate_atr(df, 14)
        
        mask = (df['Date'] >= start_date) & (df['Date'] <= end_date)
        block_idx = df[mask].index
        
        trades = []
        
        for i in block_idx:
            if i < 20: continue
                
            entry_price = df.loc[i, 'Close']
            prev_close = df.loc[i-1, 'Close']
            
            cond1 = entry_price > df.loc[i, 'EMA_8'] > df.loc[i, 'EMA_20']
            cond2 = entry_price > df.loc[i, 'last_h'] and prev_close <= df.loc[i, 'last_h']
            
            if cond1 and cond2:
                atr = df.loc[i, 'atr']
                if pd.isna(atr): continue
                sl_atr = entry_price - (1.25 * atr)
                sl_pct = entry_price * 0.97
                stop_loss_price = max(sl_atr, sl_pct)
                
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
                    
                    for j in range(i+1, min(i+45, len(df))):
                        days_held += 1
                        eval_close = df.loc[j, 'Close'] # ONLY CLOSE TO CLOSE
                        
                        if eval_close <= stop_loss_price:
                            profit = (eval_close / entry_price) - 1 - FRICTION
                            trade_result = {'variant': v_name, 'profit': profit, 'exit': 'stop_loss', 'days': days_held}
                            break
                            
                        if v_rules['type'] == 'fixed':
                            if eval_close >= v_rules['tp']:
                                profit = (eval_close / entry_price) - 1 - FRICTION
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
                        exit_price = df.loc[min(i+44, len(df)-1), 'Close']
                        profit = (exit_price / entry_price) - 1 - FRICTION
                        trade_result = {'variant': v_name, 'profit': profit, 'exit': 'end_of_block', 'days': days_held}
                        
                    trades.append({
                        'symbol': symbol,
                        'entry_date': df.loc[i, 'Date'].strftime("%Y-%m-%d"),
                        'regime': regime,
                        'variant': trade_result['variant'],
                        'profit': trade_result['profit'],
                        'exit_reason': trade_result['exit'],
                        'days_held': trade_result['days']
                    })
        return trades
    except Exception as e:
        return []

def generate_semantic_report(df_results, output_path):
    print("Generating Semantic HTML Report...")
    variants = df_results['variant'].unique()
    
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Close-to-Close Optimized Report</title>
    <style>
        body {{ font-family: system-ui, -apple-system, sans-serif; background: #0d1117; color: #c9d1d9; line-height: 1.6; margin: 40px auto; max-width: 1200px; }}
        header, section, footer, article, details {{ margin-bottom: 30px; background: #161b22; padding: 25px; border-radius: 8px; border: 1px solid #30363d; }}
        h1, h2, h3, h4 {{ color: #58a6ff; margin-top: 0; border-bottom: 1px solid #30363d; padding-bottom: 10px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 15px; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #30363d; }}
        th {{ background-color: #21262d; color: #8b949e; }}
        tr:hover {{ background-color: #1f2428; }}
        summary {{ cursor: pointer; font-weight: bold; color: #58a6ff; font-size: 1.2em; }}
        details[open] summary {{ border-bottom: 1px solid #30363d; padding-bottom: 10px; margin-bottom: 15px; }}
        b, strong {{ color: #fff; }}
        mark {{ background-color: #238636; color: white; padding: 2px 6px; border-radius: 4px; }}
        del {{ color: #f85149; text-decoration: none; }}
    </style>
</head>
<body>
    <header>
        <h1>Strategy Performance Report (Close-to-Close Engine)</h1>
        <p><strong>Mode:</strong> Out-of-Sample Backtest (Since Jan 2024)</p>
        <p><strong>Universe:</strong> Pharma, FPI 150, LargeMidcap 250</p>
        <p><strong>Execution Rule:</strong> End-of-Day Close strictly. No Intraday Whipsaw Exits.</p>
    </header>
    <section>
        <h2>Variant Performance Comparison</h2>
        <table>
            <thead>
                <tr>
                    <th>Variant Name</th>
                    <th>Total Trades</th>
                    <th>Win Rate</th>
                    <th>Avg Net Profit</th>
                    <th>Avg Days Held</th>
                </tr>
            </thead>
            <tbody>
"""
    for v in variants:
        v_df = df_results[df_results['variant'] == v]
        trades = len(v_df)
        wins = len(v_df[v_df['profit'] > 0])
        win_rate = (wins / trades * 100) if trades > 0 else 0
        avg_prof = (v_df['profit'].mean() * 100) if trades > 0 else 0
        days = v_df['days_held'].mean() if trades > 0 else 0
        
        prof_fmt = f"<mark>+{avg_prof:.2f}%</mark>" if avg_prof > 0 else f"<del>{avg_prof:.2f}%</del>"
        
        html += f"""
                <tr>
                    <td><strong>{v}</strong></td>
                    <td>{trades}</td>
                    <td>{win_rate:.2f}%</td>
                    <td>{prof_fmt}</td>
                    <td>{days:.1f}</td>
                </tr>"""

    html += """
            </tbody>
        </table>
    </section>
</body>
</html>
"""
    with open(output_path, 'w') as f:
        f.write(html)
    print(f"Report saved to {output_path}")

if __name__ == '__main__':
    print("Loading Regime Map...")
    with open(r"E:\man-machine\datalist\regime_map.json", 'r') as f:
        regime_map = json.load(f)
        
    all_blocks = []
    for k in ['Q2_Med_Vol', 'Q3_High_Vol', 'Q4_Extreme_Vol']:
        all_blocks.extend(regime_map[k])
        
    index_files = glob.glob(r"E:\man-machine\datalist\*.csv") + glob.glob(r"E:\man-machine\shunya\ohlcv\*.csv")
    target_files = [f for f in index_files if 'niftypharmalist' in f or 'niftyIndiaFPI150' in f or 'niftylargemidcap250' in f]
    
    allowed_symbols = set()
    for idx_file in target_files:
        try:
            idx_df = pd.read_csv(idx_file)
            sym_col = [c for c in idx_df.columns if 'Symbol' in c or 'symbol' in c.lower()]
            if sym_col:
                allowed_symbols.update([str(s).strip() for s in idx_df[sym_col[0]].dropna().tolist()])
        except Exception: pass
            
    test_blocks = [b for b in all_blocks if b['symbol'] in allowed_symbols and b['end_date'] >= START_DATE]
    print(f"Running CLOSE-TO-CLOSE Backtest on {len(test_blocks)} blocks from Jan 2024 to Present...")
    
    start_time = time.time()
    final_trades = []
    
    with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
        for res in executor.map(test_block, test_blocks):
            final_trades.extend(res)
            
    df_results = pd.DataFrame(final_trades)
    print(f"Backtest completed in {time.time()-start_time:.2f} seconds.")
    
    report_path = r"E:\github\ohlcv\output\close_to_close_report.html"
    generate_semantic_report(df_results, report_path)
