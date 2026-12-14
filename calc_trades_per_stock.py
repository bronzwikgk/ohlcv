import json, os, glob
from collections import defaultdict
import numpy as np

report_dir = r'E:\github\ohlcv\strategies\reports'
json_files = glob.glob(os.path.join(report_dir, 'market_structure_adjusted_*2016*2020*.json'))

# Also get the ALL-stocks report
json_files.append(os.path.join(report_dir, 'market_structure_adjusted_ALL_stocks_20261002_154539.json'))

all_trades_by_stock = defaultdict(list)
total_trades = 0
total_years = 5  # 2016-2020

for f in json_files:
    try:
        with open(f, 'r') as fh:
            data = json.load(fh)
        trades = data.get('trade_log', {})
        for symbol, trades_list in trades.items():
            total_trades += len(trades_list)
            for r in trades_list:
                all_trades_by_stock[symbol].append(r)
    except Exception as e:
        print(f"Error reading {f}: {e}")

print(f"Total stocks analyzed: {len(all_trades_by_stock)}")
print(f"Total trades: {total_trades}")
print(f"Period: 5 years (2016-2020)")
print()

# Calculate trades per stock per year
print("="*80)
print("TRADES PER STOCK PER ANNUM")
print("="*80)

# Sort by number of trades
stock_stats = []
for symbol, trades in all_trades_by_stock.items():
    n_trades = len(trades)
    n_years = 5.0  # 2016-2020
    trades_per_year = n_trades / n_years
    wins = sum(1 for t in trades if t['profit'] > 0)
    win_rate = (wins / n_trades) * 100 if n_trades > 0 else 0
    avg_return = np.mean([t['profit'] for t in trades]) * 100 if trades else 0
    stock_stats.append({
        'symbol': symbol,
        'total_trades': n_trades,
        'trades_per_year': trades_per_year,
        'win_rate': win_rate,
        'avg_return': avg_return
    })

# Sort by trades per year descending
stock_stats.sort(key=lambda x: x['trades_per_year'], reverse=True)

print(f"{'Symbol':<15} {'Total Trades':>12} {'/Year':>8} {'Win%':>7} {'Avg Ret%':>10}")
print("-"*80)

# Top 20 by trades per year
for s in stock_stats[:20]:
    print(f"{s['symbol']:<15} {s['total_trades']:>12} {s['trades_per_year']:>8.1f} {s['win_rate']:>7.1f} {s['avg_return']:>10.2f}")

print()
print(f"Average across all {len(stock_stats)} stocks:")
avg_trades_per_year = sum(s['trades_per_year'] for s in stock_stats) / len(stock_stats)
avg_win_rate = sum(s['win_rate'] * s['total_trades'] for s in stock_stats) / total_trades if total_trades > 0 else 0
avg_avg_return = sum(s['avg_return'] * s['total_trades'] for s in stock_stats) / total_trades if total_trades > 0 else 0
print(f"  Trades/year: {avg_trades_per_year:.2f}")
print(f"  Win rate: {avg_win_rate:.1f}%")
print(f"  Avg return: {avg_avg_return:.2f}%")

# Also show lowest
print()
print("Lowest trade frequency stocks (bottom 10):")
for s in stock_stats[-10:]:
    print(f"  {s['symbol']}: {s['total_trades']} total ({s['trades_per_year']:.1f}/year) | WR: {s['win_rate']:.1f}% | Ret: {s['avg_return']:.2f}%")

# Histogram of trades per stock
print()
print("Distribution of trades per stock per year:")
bins = [0, 1, 2, 5, 10, 20, 50, 100, 500]
for i in range(len(bins)-1):
    count = sum(1 for s in stock_stats if bins[i] <= s['trades_per_year'] < bins[i+1])
    if count > 0:
        label = f"{bins[i]}-{bins[i+1]-1}" if bins[i+1] <= 500 else f"{bins[i]}+"
        print(f"  {label:>6}: {count} stocks")