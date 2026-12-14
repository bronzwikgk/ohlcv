import json, os, glob

report_dir = r'E:\github\ohlcv\strategies\reports'
json_files = glob.glob(os.path.join(report_dir, '*.json'))

auph_data = None
source_file = None

for f in json_files:
    try:
        with open(f, 'r') as fh:
            data = json.load(fh)
        trades = data.get('trade_log', {})
        if 'AUROPHARMA' in trades:
            auph_data = trades['AUROPHARMA']
            source_file = f
            break
    except:
        pass

if auph_data:
    # Save to file
    output = r'E:\github\ohlcv\aupharma_trades.json'
    with open(output, 'w') as f:
        json.dump(auph_data, f, indent=4)
    
    print(f"=== AUROPHARMA TRADE LOG ===")
    print(f"Source: {os.path.basename(source_file)}")
    print(f"Total trades: {len(auph_data)}")
    print()
    
    # Calculate stats
    wins = [t for t in auph_data if t['profit'] > 0]
    losses = [t for t in auph_data if t['profit'] <= 0]
    
    print(f"Wins: {len(wins)}")
    print(f"Losses: {len(losses)}")
    print(f"Win rate: {len(wins)/len(auph_data)*100:.1f}%")
    
    # Largest win
    largest_win = max(wins, key=lambda x: x['profit'])
    print(f"Largest win: {largest_win['profit']*100:.2f}%")
    print(f"  Exit reason: {largest_win['exit_reason']}")
    print(f"  Days held: {largest_win['days_held']}")
    
    # Largest loss
    largest_loss = max(losses, key=lambda x: x['profit'])  # most negative = smallest profit
    print(f"Largest loss: {largest_loss['profit']*100:.2f}%")
    print(f"  Exit reason: {largest_loss['exit_reason']}")
    print(f"  Days held: {largest_loss['days_held']}")
    
    # Exit reason distribution
    exit_reasons = {}
    for t in auph_data:
        reason = t['exit_reason']
        exit_reasons[reason] = exit_reasons.get(reason, 0) + 1
    
    print(f"\nExit reason distribution:")
    for reason, count in sorted(exit_reasons.items(), key=lambda x: x[1], reverse=True):
        pct = count / len(auph_data) * 100
        print(f"  {reason}: {count} ({pct:.1f}%)")
    
    # Trade details - show all trades
    print(f"\n=== ALL {len(auph_data)} TRADES ===")
    for i, trade in enumerate(auph_data, 1):
        profit_pct = trade['profit'] * 100
        sym = trade.get('symbol', 'AUROPHARMA')
        arrow = '->'
        print(f"{i:3d}. {str(sym):<15} "
              f"profit: {profit_pct:6.2f}% | "
              f"{trade['exit_reason']:<20} | "
              f"{trade['days_held']:2d}d | "
              f"entry: {trade['entry_price']:.2f} {arrow} exit: {trade['exit_price']:.2f}")
    
else:
    print("AUROPHARMA not found in any report file")