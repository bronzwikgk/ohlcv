import pandas as pd
import numpy as np
import os
import json
from concurrent.futures import ProcessPoolExecutor

DATA_DIR = r"E:\data\ohlcv\NSE"
UNIVERSE_LIST = r"E:\man-machine\datalist\ind_niftytotalmarket_list.csv"
OUTPUT_FILE = r"E:\man-machine\datalist\regime_map.json"
BLOCK_SIZE_DAYS = 60 # ~3 months of trading days

def process_stock_blocks(stock_symbol):
    file_path = os.path.join(DATA_DIR, f"{stock_symbol}.csv")
    if not os.path.exists(file_path):
        return []
        
    try:
        df = pd.read_csv(file_path)
        if len(df) < BLOCK_SIZE_DAYS:
            return []
            
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date').reset_index(drop=True)
        
        close_col = 'Adj Close' if 'Adj Close' in df.columns else 'Close'
        if close_col == 'Adj Close' and 'Close' in df.columns:
            ratio = df['Adj Close'] / df['Close']
            df['High'] = df['High'] * ratio
            df['Low'] = df['Low'] * ratio
            df['Open'] = df['Open'] * ratio
        
        # Calculate True Range for Volatility
        df['prev_close'] = df[close_col].shift(1)
        df['tr1'] = df['High'] - df['Low']
        df['tr2'] = abs(df['High'] - df['prev_close'])
        df['tr3'] = abs(df['Low'] - df['prev_close'])
        df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        
        blocks = []
        # Chunk into 60-day non-overlapping blocks
        for i in range(0, len(df) - BLOCK_SIZE_DAYS + 1, BLOCK_SIZE_DAYS):
            chunk = df.iloc[i:i+BLOCK_SIZE_DAYS]
            
            start_price = chunk[close_col].iloc[0]
            end_price = chunk[close_col].iloc[-1]
            
            if start_price == 0:
                continue
                
            # Block Momentum: Total return over the 3 months
            momentum = ((end_price - start_price) / start_price) * 100
            
            # Block Volatility: Interquartile Range (25%-75%) Mean of TR%
            # This ignores anomalous gap days that skew the average
            chunk_tr_pct = (chunk['true_range'] / chunk[close_col]) * 100
            
            q25 = chunk_tr_pct.quantile(0.25)
            q75 = chunk_tr_pct.quantile(0.75)
            
            # Filter to middle 50% of days
            iqr_data = chunk_tr_pct[(chunk_tr_pct >= q25) & (chunk_tr_pct <= q75)]
            
            # If for some reason IQR is empty (e.g. all 0s), fallback
            if len(iqr_data) == 0:
                iqr_data = chunk_tr_pct
                
            iqr_mean = iqr_data.mean()
            iqr_std = iqr_data.std()
            
            volatility = iqr_mean
            
            blocks.append({
                "symbol": stock_symbol,
                "start_date": chunk['Date'].iloc[0].strftime("%Y-%m-%d"),
                "end_date": chunk['Date'].iloc[-1].strftime("%Y-%m-%d"),
                "mom": momentum,
                "vol": volatility,
                "vol_std": iqr_std if pd.notna(iqr_std) else 0.0
            })
            
        return blocks
    except Exception:
        return []

if __name__ == "__main__":
    print("Loading universe...")
    universe_df = pd.read_csv(UNIVERSE_LIST)
    if 'Symbol' in universe_df.columns:
        symbols = universe_df['Symbol'].dropna().unique().tolist()
    else:
        symbols = universe_df.iloc[:, 0].dropna().unique().tolist()
        
    print(f"Chopping {len(symbols)} stocks into 3-month regimes...")
    all_blocks = []
    
    with ProcessPoolExecutor() as executor:
        for res in executor.map(process_stock_blocks, symbols):
            all_blocks.extend(res)
            
    if not all_blocks:
        print("Error: No blocks generated.")
        exit()
        
    print(f"Generated {len(all_blocks)} total 3-month time-blocks across the market.")
    
    df_blocks = pd.DataFrame(all_blocks)
    
    # Bucket strictly by Volatility Quartiles (Ignore Momentum)
    df_blocks['vol_quartile'] = pd.qcut(df_blocks['vol'], 4, labels=['Q1_Low_Vol', 'Q2_Med_Vol', 'Q3_High_Vol', 'Q4_Extreme_Vol'])
    
    # Calculate exact thresholds for the UI
    thresholds = df_blocks['vol'].quantile([0, 0.25, 0.5, 0.75, 1.0]).to_dict()
    print("Volatility Quartile Thresholds (ATR %):")
    print(f"Q1 (Low)     : {thresholds[0]:.2f}% to {thresholds[0.25]:.2f}%")
    print(f"Q2 (Med)     : {thresholds[0.25]:.2f}% to {thresholds[0.5]:.2f}%")
    print(f"Q3 (High)    : {thresholds[0.5]:.2f}% to {thresholds[0.75]:.2f}%")
    print(f"Q4 (Extreme) : {thresholds[0.75]:.2f}% to {thresholds[1.0]:.2f}%")
    
    regime_map = {
        "Q1_Low_Vol": [],
        "Q2_Med_Vol": [],
        "Q3_High_Vol": [],
        "Q4_Extreme_Vol": [],
        "thresholds": thresholds
    }
    
    for _, b in df_blocks.iterrows():
        regime_map[b['vol_quartile']].append(b.to_dict())
            
    print("\nRegime Classification Complete:")
    for k in ['Q1_Low_Vol', 'Q2_Med_Vol', 'Q3_High_Vol', 'Q4_Extreme_Vol']:
        print(f"  - {k}: {len(regime_map[k])} blocks")
        
    with open(OUTPUT_FILE, 'w') as f:
        json.dump(regime_map, f, indent=2)
        
    print(f"\nSaved Regime Map to {OUTPUT_FILE}")
