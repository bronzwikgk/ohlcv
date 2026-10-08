import subprocess
import os
import glob

directory = r"E:\man-machine\shunya\ohlcv"
script = r"E:\github\ohlcv\strategies\test_market_structure_adjusted.py"

lists = glob.glob(os.path.join(directory, "*.csv"))

print(f"Found {len(lists)} new index lists in {directory}. Starting bulk backtest run...\n")

for l in lists:
    list_name = os.path.basename(l)
    print(f"[{list_name}] -> Starting...")
    try:
        subprocess.run(["python", script, l], check=True)
        print(f"[{list_name}] -> Finished. Report generated.\n")
    except Exception as e:
        print(f"[{list_name}] -> Failed with error: {e}\n")

print("All new bulk backtests completed successfully!")
