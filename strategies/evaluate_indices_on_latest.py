import pandas as pd
import glob
import os

def run_index_eval():
    print("Loading latest trades...")
    df = pd.read_csv("E:/github/ohlcv/output/regime_raw_trades.csv")
    df = df[df['variant'] == 'tp_8_pct'].copy()
    
    # Load all index lists
    dir1 = r"E:\man-machine\datalist"
    dir2 = r"E:\man-machine\shunya\ohlcv"
    index_files = glob.glob(os.path.join(dir1, "*.csv")) + glob.glob(os.path.join(dir2, "*.csv"))
    
    results = []
    
    for idx_file in index_files:
        try:
            index_df = pd.read_csv(idx_file)
            sym_col = [c for c in index_df.columns if 'Symbol' in c or 'symbol' in c.lower()]
            if not sym_col:
                continue
            
            symbols = [str(s).strip() for s in index_df[sym_col[0]].dropna().tolist()]
            
            # Filter trades by this index
            idx_trades = df[df['symbol'].isin(symbols)]
            if len(idx_trades) == 0:
                continue
                
            total_trades = len(idx_trades)
            wins = len(idx_trades[idx_trades['profit'] > 0])
            win_rate = (wins / total_trades) * 100
            avg_profit = idx_trades['profit'].mean() * 100
            
            results.append({
                'Index_Name': os.path.basename(idx_file).replace('.csv', ''),
                'Total_Trades': total_trades,
                'Win_Rate': win_rate,
                'Avg_Profit_Pct': avg_profit
            })
            
        except Exception as e:
            pass

    # Create summary DataFrame
    res_df = pd.DataFrame(results)
    res_df = res_df[res_df['Total_Trades'] > 50] # Filter out tiny noise
    res_df = res_df.sort_values('Win_Rate', ascending=False)
    
    print("\n" + "="*80)
    print("PERFORMANCE OF OUR LATEST ENGINE (WITH 0.45% FRICTION) ON SPECIFIC INDICES")
    print("="*80)
    print(res_df.to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    
    # Save as HTML
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Index Performance Report</title>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #121212; color: #e0e0e0; margin: 20px; padding: 20px; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px; background: #1e1e1e; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #333; }}
        th {{ background-color: #6a1b9a; color: #fff; }}
        tr:hover {{ background-color: #222; }}
    </style>
</head>
<body>
    <h1>Index Performance (Optimized Engine)</h1>
    <p>Using Variant: <strong>tp_8_pct</strong> (Macro 8% Target) | Includes 0.45% Friction</p>
    {res_df.to_html(index=False, float_format=lambda x: f"{x:.2f}")}
</body>
</html>
"""
    with open("E:/github/ohlcv/output/index_report.html", "w") as f:
        f.write(html)
    print("\nSaved interactive HTML report to E:/github/ohlcv/output/index_report.html")

if __name__ == '__main__':
    run_index_eval()
