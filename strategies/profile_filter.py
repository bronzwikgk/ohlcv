import pandas as pd
import numpy as np
import os
import glob
from concurrent.futures import ProcessPoolExecutor

# Directories
DATA_DIR = r"E:\data\ohlcv\NSE"
OUTPUT_DIR = r"E:\man-machine\datalist"
UNIVERSE_LIST = r"E:\man-machine\datalist\ind_niftytotalmarket_list.csv" # Or nse_symbols.csv

def compute_profile(stock_symbol):
    file_path = os.path.join(DATA_DIR, f"{stock_symbol}.csv")
    if not os.path.exists(file_path):
        return None
        
    try:
        df = pd.read_csv(file_path)
        if len(df) < 100:
            return None
            
        df['Date'] = pd.to_datetime(df['Date'])
        df = df.sort_values('Date').reset_index(drop=True)
        
        # Use Adj Close if available, else Close
        close_col = 'Adj Close' if 'Adj Close' in df.columns else 'Close'
        
        # Calculate Volatility (ATR 14 as % of price)
        df['prev_close'] = df[close_col].shift(1)
        df['tr1'] = df['High'] - df['Low']
        df['tr2'] = abs(df['High'] - df['prev_close'])
        df['tr3'] = abs(df['Low'] - df['prev_close'])
        df['true_range'] = df[['tr1', 'tr2', 'tr3']].max(axis=1)
        df['atr_14'] = df['true_range'].rolling(14).mean()
        df['atr_pct'] = (df['atr_14'] / df[close_col]) * 100
        
        # Calculate Momentum (60-day ROC)
        df['roc_60'] = df[close_col].pct_change(periods=60) * 100
        
        # Get the latest profile
        latest = df.iloc[-1]
        
        return {
            'symbol': stock_symbol,
            'momentum_60d': latest['roc_60'],
            'volatility_atr_pct': latest['atr_pct']
        }
    except Exception:
        return None

if __name__ == "__main__":
    print("Loading universe...")
    universe_df = pd.read_csv(UNIVERSE_LIST)
    if 'Symbol' in universe_df.columns:
        symbols = universe_df['Symbol'].dropna().unique().tolist()
    else:
        symbols = universe_df.iloc[:, 0].dropna().unique().tolist()
    
    print(f"Profiling {len(symbols)} stocks...")
    results = []
    
    with ProcessPoolExecutor() as executor:
        for res in executor.map(compute_profile, symbols):
            if res:
                results.append(res)
                
    profile_df = pd.DataFrame(results).dropna()
    
    # Calculate Quartiles for relative bucketing
    mom_median = profile_df['momentum_60d'].median()
    vol_median = profile_df['volatility_atr_pct'].median()
    
    print(f"Median Momentum (60-day): {mom_median:.2f}%")
    print(f"Median Volatility (Daily ATR): {vol_median:.2f}%\n")
    
    # Bucket 1: High Momentum, Low Volatility (The Golden Trenders)
    hm_lv = profile_df[(profile_df['momentum_60d'] > mom_median) & (profile_df['volatility_atr_pct'] < vol_median)]
    
    # Bucket 2: High Momentum, High Volatility (The Explosive Runners)
    hm_hv = profile_df[(profile_df['momentum_60d'] > mom_median) & (profile_df['volatility_atr_pct'] >= vol_median)]
    
    # Bucket 3: Low Momentum, Low Volatility (Dead Money)
    lm_lv = profile_df[(profile_df['momentum_60d'] <= mom_median) & (profile_df['volatility_atr_pct'] < vol_median)]
    
    # Bucket 4: Low Momentum, High Volatility (Choppy Mess)
    lm_hv = profile_df[(profile_df['momentum_60d'] <= mom_median) & (profile_df['volatility_atr_pct'] >= vol_median)]
    
    # Save the custom lists
    hm_lv['symbol'].to_csv(os.path.join(OUTPUT_DIR, "profile_HighMom_LowVol.csv"), index=False, header=["Symbol"])
    hm_hv['symbol'].to_csv(os.path.join(OUTPUT_DIR, "profile_HighMom_HighVol.csv"), index=False, header=["Symbol"])
    lm_lv['symbol'].to_csv(os.path.join(OUTPUT_DIR, "profile_LowMom_LowVol.csv"), index=False, header=["Symbol"])
    lm_hv['symbol'].to_csv(os.path.join(OUTPUT_DIR, "profile_LowMom_HighVol.csv"), index=False, header=["Symbol"])
    
    print("Generated 4 Custom Behavioral Indices:")
    print(f"1. High Momentum / Low Volatility  : {len(hm_lv)} stocks")
    print(f"2. High Momentum / High Volatility : {len(hm_hv)} stocks")
    print(f"3. Low Momentum / Low Volatility   : {len(lm_lv)} stocks")
    print(f"4. Low Momentum / High Volatility  : {len(lm_hv)} stocks")
    print(f"\nSaved to {OUTPUT_DIR}. You can now run the parallel backtester on these!")
