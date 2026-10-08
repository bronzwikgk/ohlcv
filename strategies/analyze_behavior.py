import json
import glob
import os

report_dir = r"E:\github\ohlcv\strategies\reports"
reports = glob.glob(os.path.join(report_dir, "*_20261007_12*.json"))

output_path = r"C:\Users\0dot1\.gemini\antigravity-ide\brain\4b53abca-f17c-4f67-9a0c-ed9d57cfb040\backtest_comparison.md"
with open(output_path, "w", encoding="utf-8") as out_f:
    out_f.write("## Strategy Behavior Comparison by Index\n\n")
    out_f.write("| Index | Trades | Win % | Avg Return | Reward/Risk | Avg Win | Avg Loss | Days Held (W/L) | Avg ROC at Entry |\n")
    out_f.write("| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |\n")

results = []

for r in reports:
    with open(r, 'r') as f:
        data = json.load(f)
        
    name = data.get('strategy_name', 'Unknown').replace('Pure Market Structure (Adjusted ', '').replace(' 2016-2020)', '')
    win_rate = data['results_summary']['win_rate']
    trades = data['results_summary']['total_trades']
    avg_ret = data['results_summary']['avg_return_percent']
    
    # Extract deeper metrics from the diagnostics section
    # The diagnostics might be buried or we can calculate them from trade_log
    
    wins = []
    losses = []
    for stock, trade_list in data['trade_log'].items():
        for t in trade_list:
            if t['profit'] > 0:
                wins.append(t)
            else:
                losses.append(t)
                
    avg_win = sum(t['profit'] for t in wins) / len(wins) * 100 if wins else 0
    avg_loss = sum(t['profit'] for t in losses) / len(losses) * 100 if losses else 0
    rr_ratio = abs(avg_win / avg_loss) if avg_loss != 0 else 0
    
    avg_days_win = sum(t['days_held'] for t in wins) / len(wins) if wins else 0
    avg_days_loss = sum(t['days_held'] for t in losses) / len(losses) if losses else 0
    
    avg_roc_win = sum(t.get('entry_roc', 0) for t in wins) / len(wins) if wins else 0
    avg_roc_loss = sum(t.get('entry_roc', 0) for t in losses) / len(losses) if losses else 0
    
    results.append({
        'name': name,
        'trades': trades,
        'win_rate': win_rate,
        'avg_ret': avg_ret,
        'rr_ratio': rr_ratio,
        'avg_win': avg_win,
        'avg_loss': avg_loss,
        'days_win': avg_days_win,
        'days_loss': avg_days_loss,
        'roc_win': avg_roc_win,
        'roc_loss': avg_roc_loss
    })

# Deduplicate
unique_results = {}
for r in results:
    unique_results[r['name']] = r

with open(output_path, "a", encoding="utf-8") as out_f:
    for name, r in sorted(unique_results.items(), key=lambda x: x[1]['win_rate'], reverse=True):
        out_f.write(f"| {name} | {r['trades']} | {r['win_rate']}% | {r['avg_ret']}% | {r['rr_ratio']:.2f} | {r['avg_win']:.2f}% | {r['avg_loss']:.2f}% | {r['days_win']:.1f} / {r['days_loss']:.1f} | {r['roc_win']:.1f}% / {r['roc_loss']:.1f}% |\n")

