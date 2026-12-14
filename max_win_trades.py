import json, os, glob
from collections import defaultdict
import numpy as np

report_dir = r'E:\github\ohlcv\strategies\reports'
json_files = glob.glob(os.path.join(report_dir, '*.json'))

# Track per stock: total trades, total wins, largest win
stock_data = defaultdict(lambda: {'total_trades': 0, 'total_wins': 0, 'largest_win': 0})

all_trades = 0

for f in json_files:
    try:
        with open(f, 'r') as fh:
            data = json.load(fh)
        trades = data.get('trade_log', {})
        for symbol, trades_list in trades.items():
            all_trades += len(trades_list)
            stock_data[symbol]['total_trades'] += len(trades_list)
            for r in trades_list:
                profit = r['profit']
                if profit > 0:
                    stock_data[symbol]['total_wins'] += 1
                    if profit > stock_data[symbol]['largest_win']:
                        stock_data[symbol]['largest_win'] = profit
                else:
                    # count losses too for win rate
                    pass
    except Exception as e:
        pass

# Calculate win rates and find extremes
print(f"Total trades analyzed: {all_trades}")
print()

# Find stocks with most trades
print("="*80)
print("TOP 10 STOCKS BY TOTAL TRADES")
print("="*80)

sorted_by_trades = sorted(stock_data.items(), key=lambda x: x[1]['total_trades'], reverse=True)
for i, (symbol, data) in enumerate(sorted_by_trades[:10], 1):
    win_rate = (data['total_wins'] / data['total_trades'] * 100) if data['total_trades'] > 0 else 0
    print(f"{i}. {symbol:<15} Trades: {data['total_trades']:>5} | Wins: {data['total_wins']:>4} | Win%: {win_rate:>5.1f}% | Largest win: {data['largest_win']*100:>7.2f}%")

print()
print("="*80)
print("TOP 10 STOCKS BY LARGEST WIN %")
print("="*80)

sorted_by_largest_win = sorted(stock_data.items(), key=lambda x: x[1]['largest_win'], reverse=True)
for i, (symbol, data) in enumerate(sorted_by_largest_win[:10], 1):
    win_rate = (data['total_wins'] / data['total_trades'] * 100) if data['total_trades'] > 0 else 0
    total_trades = data['total_trades']
    print(f"{i}. {symbol:<15} Largest win: {data['largest_win']*100:>8.2f}% | Trades: {total_trades:>5} | Wins: {data['total_wins']:>4} | Win%: {win_rate:>5.1f}%")

print()
print("="*80)
print("STOCKS WITH BOTH HIGH TRADES AND HIGH WIN RATE")
print("="*80)

# Find stocks in top 10 for both categories
top_10_trades = set(s for s, d in sorted_by_trades[:10])
top_10_wins = set(s for s, d in sorted_by_largest_win[:10])
common = top_10_trades & top_10_wins

if common:
    print("Stocks appearing in top 10 for both:")
    for symbol in sorted(common):
        data = stock_data[symbol]
        win_rate = (data['total_wins'] / data['total_trades'] * 100) if data['total_trades'] > 0 else 0
        print(f"  {symbol:<15} Trades: {data['total_trades']:>5} | Largest win: {data['largest_win']*100:>7.2f}% | Win%: {win_rate:>5.1f}%")
else:
    print("No stocks appear in top 10 for both categories.")

# Show stocks with high trade count AND high win rate
print()
print("Stocks with 200+ trades AND win rate > 60%:")
for symbol, data in sorted_by_trades:
    if data['total_trades'] >= 200:
        win_rate = (data['total_wins'] / data['total_trades'] * 100) if data['total_trades'] > 0 else 0
        if win_rate > 60:
            largest_win_pct = data['largest_win'] * 100
            print(f"  {symbol:<15} Trades: {data['total_trades']:>4} | Win%: {win_rate:>5.1f}% | Largest win: {largest_win_pct:>7.2f}%")

# Show stocks with highest win rates regardless of trade count
print()
print("Stocks with win rate > 70% (any trade count):")
high_wr_stocks = [(s, d) for s, d in stock_data.items() if d['total_trades'] > 0 and (d['total_wins'] / d['total_trades'] * 100) > 70]
high_wr_stocks.sort(key=lambda x: x[1]['total_trades'], reverse=True)
for symbol, data in high_wr_stocks[:15]:
    win_rate = (data['total_wins'] / data['total_trades'] * 100) if data['total_trades'] > 0 else 0
    total_trades = data['total_trades']
    print(f"  {symbol:<15} Trades: {total_trades:>4} | Win%: {win_rate:>5.1f}% | Largest win: {data['largest_win']*100:>7.2f}%")