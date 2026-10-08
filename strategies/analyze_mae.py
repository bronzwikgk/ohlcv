import pandas as pd
import numpy as np
import os
import json
import glob

DATA_DIR = r"E:\data\ohlcv\NSE"
START_DATE = '2024-01-01'

def calculate_rsi(series, period=14):
    delta = series.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def calculate_mae():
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
            if sym_col: allowed_symbols.update([str(s).strip() for s in idx_df[sym_col[0]].dropna().tolist()])
        except Exception: pass
            
    test_blocks = [b for b in all_blocks if b['symbol'] in allowed_symbols and b['end_date'] >= START_DATE]
    
def analyze_block(block):
    symbol = block['symbol']
    start_date = block['start_date']
    end_date = block['end_date']
    
    file_path = os.path.join(DATA_DIR, f"{symbol}.csv")
    if not os.path.exists(file_path): return []
        
    mae_list = []
    try:
        df = pd.read_csv(file_path)
        df['Date'] = pd.to_datetime(df['Date'] if 'Date' in df.columns else df.columns[0])
        df = df.sort_values('Date').reset_index(drop=True)
        
        close_col = 'Adj Close' if 'Adj Close' in df.columns else 'Close'
        df['Close'] = df[close_col]
        df['prev_close'] = df['Close'].shift(1)
        
        df['EMA_8'] = df['Close'].ewm(span=8, adjust=False).mean()
        df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
        df['rsi_3'] = calculate_rsi(df['Close'], 3)
        df['rsi_5'] = calculate_rsi(df['Close'], 5)
        df['rsi_8'] = calculate_rsi(df['Close'], 8)
        
        mask = (df['Date'] >= start_date) & (df['Date'] <= end_date)
        block_idx = df[mask].index
        
        for i in block_idx:
            if i < 20: continue
                
            entry_price = df.loc[i, 'Close']
            
            if entry_price > df.loc[i, 'EMA_8'] > df.loc[i, 'EMA_20']:
                target = entry_price * 1.08
                min_price_seen = entry_price
                min_r3 = df.loc[i, 'rsi_3']
                min_r5 = df.loc[i, 'rsi_5']
                min_r8 = df.loc[i, 'rsi_8']
                is_winner = False
                
                for j in range(i+1, min(i+45, len(df))):
                    curr_close = df.loc[j, 'Close']
                    if curr_close < min_price_seen:
                        min_price_seen = curr_close
                        
                    curr_r3 = df.loc[j, 'rsi_3']
                    curr_r5 = df.loc[j, 'rsi_5']
                    curr_r8 = df.loc[j, 'rsi_8']
                    
                    if pd.isna(min_r3) and not pd.isna(curr_r3): min_r3 = curr_r3
                    elif not pd.isna(curr_r3) and curr_r3 < min_r3: min_r3 = curr_r3
                        
                    if pd.isna(min_r5) and not pd.isna(curr_r5): min_r5 = curr_r5
                    elif not pd.isna(curr_r5) and curr_r5 < min_r5: min_r5 = curr_r5
                        
                    if pd.isna(min_r8) and not pd.isna(curr_r8): min_r8 = curr_r8
                    elif not pd.isna(curr_r8) and curr_r8 < min_r8: min_r8 = curr_r8
                        
                    if curr_close >= target:
                        is_winner = True
                        break
                
                if is_winner:
                    drop_pct = (min_price_seen / entry_price) - 1
                    mae_list.append({
                        'mae': drop_pct * 100,
                        'r3': min_r3,
                        'r5': min_r5,
                        'r8': min_r8
                    })
    except Exception as e:
        pass
    return mae_list

def calculate_mae():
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
            if sym_col: allowed_symbols.update([str(s).strip() for s in idx_df[sym_col[0]].dropna().tolist()])
        except Exception: pass
            
    test_blocks = [b for b in all_blocks if b['symbol'] in allowed_symbols and b['end_date'] >= START_DATE]
    
    print(f"Running MAE on {len(test_blocks)} blocks via Multiprocessing...")
    all_results = []
    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing
    with ProcessPoolExecutor(max_workers=multiprocessing.cpu_count()) as executor:
        for res in executor.map(analyze_block, test_blocks):
            all_results.extend(res)
            
    mae_df = pd.DataFrame(all_results)
    
    if len(mae_df) == 0:
        print("Error: 0 trades found!")
        return
        
    print("\n" + "="*50)
    print("MAXIMUM ADVERSE EXCURSION (MAE) & LOWEST RSI - WINNING TRADES")
    print(f"Total Winning Trades Analyzed: {len(mae_df)}")
    print("="*50)
    print(f"Average drop before winning: {mae_df['mae'].mean():.2f}%")
    print(f"50% of winners dropped less than: {mae_df['mae'].quantile(0.50):.2f}%")
    print(f"75% of winners dropped less than: {mae_df['mae'].quantile(0.25):.2f}%")
    print(f"90% of winners dropped less than: {mae_df['mae'].quantile(0.10):.2f}%")
    print(f"95% of winners dropped less than: {mae_df['mae'].quantile(0.05):.2f}%")
    
    print("\n--- LOWEST RSI VALUES BEFORE WINNING ---")
    print(f"50% of winners stayed above -> RSI 3: {mae_df['r3'].quantile(0.50):.1f} | RSI 5: {mae_df['r5'].quantile(0.50):.1f} | RSI 8: {mae_df['r8'].quantile(0.50):.1f}")
    print(f"75% of winners stayed above -> RSI 3: {mae_df['r3'].quantile(0.25):.1f} | RSI 5: {mae_df['r5'].quantile(0.25):.1f} | RSI 8: {mae_df['r8'].quantile(0.25):.1f}")
    print(f"90% of winners stayed above -> RSI 3: {mae_df['r3'].quantile(0.10):.1f} | RSI 5: {mae_df['r5'].quantile(0.10):.1f} | RSI 8: {mae_df['r8'].quantile(0.10):.1f}")
    print(f"95% of winners stayed above -> RSI 3: {mae_df['r3'].quantile(0.05):.1f} | RSI 5: {mae_df['r5'].quantile(0.05):.1f} | RSI 8: {mae_df['r8'].quantile(0.05):.1f}")
    print("="*50)

if __name__ == '__main__':
    calculate_mae()
