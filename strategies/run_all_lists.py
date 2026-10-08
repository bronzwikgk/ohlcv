import subprocess
import os

lists = [
    r"E:\man-machine\datalist\ind_nifty200Momentum30_list.csv",
    r"E:\man-machine\datalist\ind_niftyMidSmallcap400MomentumQuality100_list.csv",
    r"E:\man-machine\datalist\ind_niftytotalmarket_list.csv",
    r"E:\man-machine\datalist\mStock_mtf.csv",
    r"E:\man-machine\datalist\nse_fo_stocks.csv"
]

script = r"E:\github\ohlcv\strategies\test_market_structure_adjusted.py"

print("Starting bulk backtest run...\n")

for l in lists:
    list_name = os.path.basename(l)
    print(f"[{list_name}] -> Starting...")
    try:
        subprocess.run(["python", script, l], check=True)
        print(f"[{list_name}] -> Finished. Report generated.\n")
    except Exception as e:
        print(f"[{list_name}] -> Failed with error: {e}\n")

print("All bulk backtests completed successfully!")
