import json

def analyze_best_worst(report_path, list_name):
    with open(report_path, 'r') as f:
        data = json.load(f)
        
    stock_profits = {}
    for stock, trades in data.get('trade_log', {}).items():
        total_profit = sum([t['profit'] for t in trades]) * 100
        stock_profits[stock] = {
            'total_return': total_profit,
            'num_trades': len(trades)
        }
        
    sorted_stocks = sorted(stock_profits.items(), key=lambda x: x[1]['total_return'], reverse=True)
    
    print(f"\n{'='*60}")
    print(f"BEST AND WORST STOCKS: {list_name}")
    print(f"{'='*60}")
    
    print("\n[+] TOP 5 HIGHEST RETURNERS:")
    for stock, stats in sorted_stocks[:5]:
        print(f"  {stock}: +{stats['total_return']:.2f}% (from {stats['num_trades']} trades)")
        
    print("\n[-] TOP 5 WORST LOSERS:")
    for stock, stats in reversed(sorted_stocks[-5:]):
        print(f"  {stock}: {stats['total_return']:.2f}% (from {stats['num_trades']} trades)")

nifty_report = r"E:\github\ohlcv\strategies\reports\market_structure_adjusted_ind_nifty200Momentum30_list_2016_2020_20261007_112022.json"
midsmall_report = r"E:\github\ohlcv\strategies\reports\market_structure_adjusted_ind_niftyMidSmallcap400MomentumQuality100_list_2016_2020_20261007_112100.json"

analyze_best_worst(nifty_report, "Nifty 200 Momentum 30")
analyze_best_worst(midsmall_report, "MidSmallcap 400 Momentum Quality 100")
