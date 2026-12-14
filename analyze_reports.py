import json, os, glob
from collections import defaultdict
import numpy as np

report_dir = r'E:\github\ohlcv\strategies\reports'
json_files = glob.glob(os.path.join(report_dir, '*.json'))

all_trades = []
win_trades = []
loss_trades = []

for f in json_files:
    try:
        with open(f, 'r') as fh:
            data = json.load(fh)
        trades = data.get('trade_log', {})
        for symbol, trades_list in trades.items():
            for r in trades_list:
                profit = r['profit']
                is_win = profit > 0
                trade_entry = {
                    'symbol': symbol,
                    'profit': profit,
                    'win': is_win,
                    'exit_reason': r['exit_reason'],
                    'days_held': r['days_held'],
                    'entry_price': r['entry_price'],
                    'exit_price': r['exit_price'],
                    'entry_rsi': r.get('entry_rsi'),
                    'entry_candle': r.get('entry_candle'),
                }
                all_trades.append(trade_entry)
                if is_win:
                    win_trades.append(trade_entry)
                else:
                    loss_trades.append(trade_entry)
    except Exception as e:
        pass

print(f"Total trades analyzed: {len(all_trades)}")
print(f"Winning trades: {len(win_trades)}")
print(f"Losing trades: {len(loss_trades)}")

# Calculate averages
avg_win = sum(t['profit'] for t in win_trades) / len(win_trades) * 100  # convert to percent
avg_loss = sum(t['profit'] for t in loss_trades) / len(loss_trades) * 100

print(f"\n=== AVERAGES ===")
print(f"Average Win: {avg_win:.2f}%")
print(f"Average Loss: {avg_loss:.2f}%")
print(f"Win/Loss Ratio: {abs(avg_win/avg_loss):.2f}")

# Major wins
print(f"\n=== TOP 5 MAJOR WINS ===")
top_wins = sorted(win_trades, key=lambda x: x['profit'], reverse=True)[:5]
for w in top_wins:
    print(f"  {w['symbol']}: {w['profit']*100:.2f}% | {w['exit_reason']} | {w['days_held']} days")

# Major losses
print(f"\n=== TOP 5 MAJOR LOSSES ===")
top_losses = sorted(loss_trades, key=lambda x: x['profit'])[:5]  # most negative
for l in top_losses:
    print(f"  {l['symbol']}: {l['profit']*100:.2f}% | {l['exit_reason']} | {l['days_held']} days")

# Exit reasons distribution
print(f"\n=== EXIT REASONS (WINNERS) ===")
win_reasons = defaultdict(int)
for w in win_trades:
    win_reasons[w['exit_reason']] += 1
for reason, count in sorted(win_reasons.items(), key=lambda x: x[1], reverse=True):
    print(f"  {reason}: {count} ({count/len(win_trades)*100:.1f}%)")

print(f"\n=== EXIT REASONS (LOSERS) ===")
loss_reasons = defaultdict(int)
for l in loss_trades:
    loss_reasons[l['exit_reason']] += 1
for reason, count in sorted(loss_reasons.items(), key=lambda x: x[1], reverse=True):
    print(f"  {reason}: {count} ({count/len(loss_trades)*100:.1f}%)")

# Periodic analysis - trades by symbol
print(f"\n=== TRADES BY SYMBOL (top 10) ===")
symbol_counts = defaultdict(int)
for t in all_trades:
    symbol_counts[t['symbol']] += 1
for symbol, count in sorted(symbol_counts.items(), key=lambda x: x[1], reverse=True)[:10]:
    ws = sum(1 for t in all_trades if t['symbol'] == symbol and t['win'])
    ls = sum(1 for t in all_trades if t['symbol'] == symbol and not t['win'])
    print(f"  {symbol}: {count} trades ({ws} wins, {ls} losses) | win%: {ws/count*100:.1f}%")

# Check for patterns in winners vs losers - RSI at entry
print(f"\n=== AVG RSI at ENTRY (Winners vs Losers) ===")
winner_risis = [t['entry_rsi'] for t in win_trades if t['entry_rsi'] is not None and not np.isnan(t['entry_rsi'])]
loser_risis = [t['entry_rsi'] for t in loss_trades if t['entry_rsi'] is not None and not np.isnan(t['entry_rsi'])]
if winner_risis:
    print(f"  Winners avg RSI: {np.mean(winner_risis):.1f} (n={len(winner_risis)})")
if loser_risis:
    print(f"  Losers avg RSI: {np.mean(loser_risis):.1f} (n={len(loser_risis)})")

# Check entry candle size patterns
print(f"\n=== AVG CANDLE SIZE at ENTRY (Winners vs Losers) ===")
winner_candles = [t['entry_candle'] for t in win_trades if t['entry_candle'] is not None]
loser_candles = [t['entry_candle'] for t in loss_trades if t['entry_candle'] is not None]
if winner_candles:
    print(f"  Winners avg candle: {np.mean(winner_candles):.2f}% (n={len(winner_candles)})")
if loser_candles:
    print(f"  Losers avg candle: {np.mean(loser_candles):.2f}% (n={len(loser_candles)})")

# Days held patterns
print(f"\n=== AVG DAYS HELD (Winners vs Losers) ===")
winner_days = [t['days_held'] for t in win_trades]
loser_days = [t['days_held'] for t in loss_trades]
if winner_days:
    print(f"  Winners avg days: {np.mean(winner_days):.1f} (n={len(winner_days)})")
if loser_days:
    print(f"  Losers avg days: {np.mean(loser_days):.1f} (n={len(loser_days)})")

# Check profit distribution by reason
print(f"\n=== AVG PROFIT BY EXIT REASON (LOSERS) ===")
reason_profits = defaultdict(list)
for l in loss_trades:
    reason_profits[l['exit_reason']].append(l['profit'])
for reason, profits in sorted(reason_profits.items(), key=lambda x: np.mean(x[1])):
    print(f"  {reason}: avg {np.mean(profits)*100:.2f}% (n={len(profits)})")

print(f"\n=== AVG PROFIT BY EXIT REASON (WINNERS) ===")
reason_profits_w = defaultdict(list)
for w in win_trades:
    reason_profits_w[w['exit_reason']].append(w['profit'])
for reason, profits in sorted(reason_profits_w.items(), key=lambda x: np.mean(x[1]), reverse=True):
    print(f"  {reason}: avg {np.mean(profits)*100:.2f}% (n={len(profits)})")