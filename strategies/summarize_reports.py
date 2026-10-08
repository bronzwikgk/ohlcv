import json
import glob
import os

report_dir = r"E:\github\ohlcv\strategies\reports"
reports = glob.glob(os.path.join(report_dir, "*_20261007_12*.json"))

if not reports:
    print("Still crunching... no new parallel reports have finished yet.")
else:
    print(f"Results for {len(reports)} completed parallel tests:\n")
    print(f"{'Index Name':<40} | {'Win Rate':<10} | {'Trades':<8} | {'Avg Return':<10}")
    print("-" * 75)
    
    for r in sorted(reports):
        with open(r, 'r') as f:
            data = json.load(f)
            
        name = data.get('strategy_name', 'Unknown').replace('Pure Market Structure (Adjusted ', '').replace(' 2016-2020)', '')
        win_rate = data['results_summary']['win_rate']
        trades = data['results_summary']['total_trades']
        avg_ret = data['results_summary']['avg_return_percent']
        
        print(f"{name:<40} | {win_rate}%{' '*(9-len(str(win_rate)))} | {trades:<8} | {avg_ret}%")
