import os
import random
import sys
import pandas as pd
from concurrent.futures import ProcessPoolExecutor

# Import all strategy test_stock functions
from test_impulse import test_stock as test_impulse
from test_dynamic_rsi import test_stock as test_dynamic_rsi
from test_market_structure import test_structure as test_market_structure
from test_market_structure_adjusted import test_structure as test_market_structure_adjusted

DATA_DIR = r"E:\data\ohlcv\NSE"

def worker(args):
    filepath, strategy_name = args
    if strategy_name == 'impulse':
        res = test_impulse(filepath)
        return res[0], res[-1] # trades, records
    elif strategy_name == 'dynamic_rsi':
        res = test_dynamic_rsi(filepath)
        return res[0], res[-1]
    elif strategy_name == 'market_structure':
        res = test_market_structure(filepath)
        return res[0], res[-1]
    elif strategy_name == 'market_structure_adjusted':
        res = test_market_structure_adjusted(filepath)
        return res[0], res[-1]

def run_evaluation():
    strategies = [
        'impulse',
        'dynamic_rsi',
        'market_structure',
        'market_structure_adjusted'
    ]
    
    all_files = [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith('.csv')]
    random.seed(42)
    sample_files = random.sample(all_files, min(200, len(all_files)))
    
    print(f"Evaluating {len(strategies)} strategies across a {len(sample_files)} stock sample...\n")
    
    print(f"{'Strategy Name':<30} | {'Total Trades':<12} | {'Win Rate':<10} | {'Avg Profit':<10}")
    print("-" * 70)
    
    for strat in strategies:
        tasks = [(f, strat) for f in sample_files]
        total_trades = 0
        all_profits = []
        
        with ProcessPoolExecutor(max_workers=os.cpu_count()) as executor:
            for trades, records in executor.map(worker, tasks):
                if trades > 0:
                    total_trades += trades
                    for r in records:
                        all_profits.append(r['profit'])
        
        if total_trades > 0:
            wins = sum(1 for p in all_profits if p > 0)
            win_rate = (wins / total_trades) * 100
            avg_prof = (sum(all_profits) / total_trades) * 100
            print(f"{strat:<30} | {total_trades:<12} | {win_rate:>5.1f}%     | {avg_prof:>+5.2f}%")
        else:
            print(f"{strat:<30} | {0:<12} | {'0.0%':<10} | {'0.00%':<10}")

if __name__ == "__main__":
    run_evaluation()
