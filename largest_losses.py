import json, os, glob
from collections import defaultdict
import numpy as np

report_dir = r'E:\github\ohlcv\strategies\reports'
json_files = glob.glob(os.path.join(report_dir, '*.json'))

all_losses = []

for f in json_files:
    try:
        with open(f, 'r') as fh:
            data = json.load(fh)
        trades = data.get('trade_log', {})
        for symbol, trades_list in trades.items():
            for r in trades_list:
                profit = r['profit']
                if profit <= 0:  # only losses
                    all_losses.append({
                        'symbol': symbol,
                        'profit': profit,
                        'exit_reason': r['exit_reason'],
                        'days_held': r['days_held'],
                        'entry_price': r['entry_price'],
                        'exit_price': r['exit_price'],
                    })
    except Exception as e:
        pass

# Sort by profit (most negative first = largest losses)
all_losses.sort(key=lambda x: x['profit'])

print(f"Total losing trades analyzed: {len(all_losses)}")
print()

# Top 10 largest losses
print("="*90)
print("TOP 10 LARGEST LOSSES (Most Negative Profit)")
print("="*90)

for i, loss in enumerate(all_losses[:10], 1):
    profit_pct = loss['profit'] * 100
    print(f"{i}. {loss['symbol']:<15} {profit_pct:>8.2f}% | {loss['exit_reason']:<20} | {loss['days_held']:>3d} days")

print()
print("="*90)
print("BOTTOM 5 (WORST LOSSES)")
print("="*90)

for i, loss in enumerate(all_losses[:5], 1):
    profit_pct = loss['profit'] * 100
    print(f"{i}. {loss['symbol']:<15} {profit_pct:>8.2f}% | {loss['exit_reason']:<20} | {loss['days_held']:>3d} days")
    # Show details for worst loss
    if i == 1:
        print(f"   Entry: {loss['entry_price']:.2f}, Exit: {loss['exit_price']:.2f}")
        # Calculate the price move
        move_pct = (loss['exit_price'] / loss['entry_price'] - 1) * 100
        print(f"   Full move: {move_pct:.2f}% (from entry to exit)")

# Distribution of loss sizes
print()
print("="*90)
print("LOSS SIZE DISTRIBUTION")
print("="*90)

# Group losses by size
loss_sizes = [abs(l['profit']) * 100 for l in all_losses]  # as positive percentages
bins = [0, 1, 3, 5, 10, 20, 50, 100, 200, 500, 1000]
for i in range(len(bins)-1):
    count = sum(1 for s in loss_sizes if bins[i] <= s < bins[i+1])
    if count > 0:
        label = f"{bins[i]}-{bins[i+1]-1}%" if bins[i+1] <= 500 else f"{bins[i]}+%"
        print(f"  {loss['symbol'] if i == 0 else ''}{label:>8}: {count} losses ({count/len(all_losses)*100:.1f}%)")

# By exit reason
print()
print("Largest losses BY EXIT REASON:")
reason_losses = defaultdict(list)
for l in all_losses:
    reason_losses[l['exit_reason']].append(l['profit'] * 100)

for reason, profits in reason_losses.items():
    worst = min(profits)  # most negative
    avg = np.mean(profits)
    print(f"  {reason:<20}: worst {worst:>7.2f}% avg {avg:>6.2f}% (n={len(profits)})")

# Top 3 by reason
print()
print("TOP 3 LOSSES BY EXIT REASON:")
for reason in ['structure_violation', 'trend_break', 'rsi_extreme_exit', 'time_stop']:
    if reason in reason_losses:
        losses_sorted = sorted(reason_losses[reason])
        worst_3 = losses_sorted[:3]
        print(f"  {reason:<20}:")
        for w in worst_3:
            sym = [l for l in all_losses if l['exit_reason'] == reason and l['profit'] * 100 == w][0]['symbol']
            print(f"    {w:>8.2f}% - {sym}")