import json
import os
import glob
import numpy as np

def calculate_leaderboards():
    # Find the most recent market structure report
    reports_dir = r"E:\github\ohlcv\strategies\reports"
    files = glob.glob(os.path.join(reports_dir, "market_structure_v4_722stocks_*.json"))
    if not files:
        print("No report found yet.")
        return
    
    latest_file = max(files, key=os.path.getctime)
    print(f"Analyzing {os.path.basename(latest_file)}...\n")
    
    with open(latest_file, 'r') as f:
        data = json.load(f)
        
    trades_dict = data.get('trade_log', {})
    
    stock_stats = []
    
    for stock, trades in trades_dict.items():
        if len(trades) < 10:  # Require at least 10 trades to be statistically significant
            continue
            
        returns = [t['profit'] for t in trades]
        wins = [r for r in returns if r > 0]
        losses = [r for r in returns if r <= 0]
        
        win_rate = (len(wins) / len(returns)) * 100
        avg_ret = np.mean(returns) * 100
        
        avg_win = np.mean(wins) * 100 if wins else 0
        avg_loss = np.mean(losses) * 100 if losses else 0
        
        # Expectancy = (Win % * Average Win) + (Loss % * Average Loss)
        win_prob = len(wins) / len(returns)
        loss_prob = len(losses) / len(returns)
        expectancy = (win_prob * avg_win) + (loss_prob * avg_loss)
        
        stock_stats.append({
            'stock': stock,
            'trades': len(returns),
            'win_rate': win_rate,
            'avg_return': avg_ret,
            'expectancy': expectancy
        })
        
    if not stock_stats:
        print("No stocks with >= 10 trades found.")
        return
        
    print("="*60)
    print("🏆 TOP 5 STOCKS BY WIN RATE")
    print("="*60)
    best_wr = sorted(stock_stats, key=lambda x: x['win_rate'], reverse=True)[:5]
    for i, s in enumerate(best_wr):
        print(f"{i+1}. {s['stock']:<15} | WR: {s['win_rate']:>5.1f}% | Expectancy: {s['expectancy']:>5.2f}% | Trades: {s['trades']}")

    print("\n" + "="*60)
    print("🏆 TOP 5 STOCKS BY AVERAGE RETURN (PER TRADE)")
    print("="*60)
    best_ret = sorted(stock_stats, key=lambda x: x['avg_return'], reverse=True)[:5]
    for i, s in enumerate(best_ret):
        print(f"{i+1}. {s['stock']:<15} | Avg Ret: {s['avg_return']:>5.2f}% | Expectancy: {s['expectancy']:>5.2f}% | Trades: {s['trades']}")
        
    print("\n" + "="*60)
    print("🏆 TOP 5 STOCKS BY EXPECTANCY (Most Mathematically Reliable)")
    print("="*60)
    best_exp = sorted(stock_stats, key=lambda x: x['expectancy'], reverse=True)[:5]
    for i, s in enumerate(best_exp):
        print(f"{i+1}. {s['stock']:<15} | Expectancy: {s['expectancy']:>5.2f}% | WR: {s['win_rate']:>5.1f}% | Trades: {s['trades']}")

if __name__ == '__main__':
    calculate_leaderboards()
