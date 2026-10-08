import pandas as pd
import yfinance as yf
import json
import os
from concurrent.futures import ThreadPoolExecutor

def build_metadata():
    raw_csv = "E:/github/ohlcv/output/regime_raw_trades.csv"
    meta_file = "E:/github/ohlcv/data/symbol_meta.json"
    
    if not os.path.exists(raw_csv):
        print("No trades found.")
        return
        
    df = pd.read_csv(raw_csv)
    symbols = df['symbol'].unique()
    
    if os.path.exists(meta_file):
        with open(meta_file, 'r') as f:
            meta = json.load(f)
    else:
        meta = {}
        
    symbols_to_fetch = [s for s in symbols if s not in meta]
    print(f"Total symbols: {len(symbols)}. Fetching metadata for {len(symbols_to_fetch)} symbols...")
    
    def fetch_sym(sym):
        try:
            info = yf.Ticker(f"{sym}.NS").info
            sector = info.get('sector', 'Unknown')
            industry = info.get('industry', 'Unknown')
            # Some sanity check, if yfinance gives None
            if not sector: sector = 'Unknown'
            if not industry: industry = 'Unknown'
            return sym, {'sector': sector, 'industry': industry}
        except:
            return sym, {'sector': 'Unknown', 'industry': 'Unknown'}

    if symbols_to_fetch:
        with ThreadPoolExecutor(max_workers=10) as executor:
            results = executor.map(fetch_sym, symbols_to_fetch)
            for sym, data in results:
                meta[sym] = data
                print(f"[{sym}] Sector: {data['sector']}")
        
        with open(meta_file, 'w') as f:
            json.dump(meta, f, indent=4)
            
    print("Metadata build complete.")

if __name__ == "__main__":
    build_metadata()
