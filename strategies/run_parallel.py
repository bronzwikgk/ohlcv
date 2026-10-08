import subprocess
import os
import glob
from concurrent.futures import ThreadPoolExecutor, as_completed

dir1 = r"E:\man-machine\datalist"
dir2 = r"E:\man-machine\shunya\ohlcv"
script = r"E:\github\ohlcv\strategies\test_market_structure_adjusted.py"

lists = glob.glob(os.path.join(dir1, "*.csv")) + glob.glob(os.path.join(dir2, "*.csv"))

# Filter out very small non-stock lists if needed, but we'll just run them all
# since the backtest script handles empty results gracefully.

print(f"Found {len(lists)} total index lists. Starting PARALLEL backtest run...\n")

def run_backtest(l):
    list_name = os.path.basename(l)
    try:
        # Run with unbuffered output so logs show up immediately if we capture them
        result = subprocess.run(["python", "-u", script, l], capture_output=True, text=True, check=True)
        return (list_name, True, "Completed.")
    except subprocess.CalledProcessError as e:
        return (list_name, False, f"Failed: {e.stderr}")

# Using max_workers=6 to hammer the CPU but not freeze the machine completely
with ThreadPoolExecutor(max_workers=6) as executor:
    futures = {executor.submit(run_backtest, l): l for l in lists}
    
    for future in as_completed(futures):
        list_name, success, msg = future.result()
        if success:
            print(f"[✅ SUCCESS] {list_name} finished generating report.")
        else:
            print(f"[❌ ERROR] {list_name} failed: {msg}")

print("\nALL PARALLEL BACKTESTS COMPLETED!")
