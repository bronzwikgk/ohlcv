import pandas as pd
import os

def generate_report():
    raw_csv = "E:/github/ohlcv/output/regime_raw_trades.csv"
    report_path = "E:/github/ohlcv/output/multi_variant_regime_report.html"
    
    if not os.path.exists(raw_csv):
        print(f"Error: {raw_csv} not found. Run the backtest first.")
        return
        
    print(f"Loading raw trades from {raw_csv}...")
    df = pd.read_csv(raw_csv)
    
    # Ensure entry_date is datetime
    df['entry_date'] = pd.to_datetime(df['entry_date'])
    df['year'] = df['entry_date'].dt.year
    
    # Merge Sector and Industry
    import json
    meta_file = "E:/github/ohlcv/data/symbol_meta.json"
    if os.path.exists(meta_file):
        with open(meta_file, 'r') as f:
            meta = json.load(f)
        df['sector'] = df['symbol'].map(lambda x: meta.get(x, {}).get('sector', 'Unknown'))
        df['industry'] = df['symbol'].map(lambda x: meta.get(x, {}).get('industry', 'Unknown'))
    else:
        df['sector'] = 'Unknown'
        df['industry'] = 'Unknown'
        
    print("Computing deep summary metrics...")
    
    metrics = []
    for variant in df['variant'].unique():
        v_df = df[df['variant'] == variant]
        
        total_trades = len(v_df)
        unique_stocks = v_df['symbol'].nunique()
        unique_years = v_df['year'].nunique() if v_df['year'].nunique() > 0 else 1
        
        avg_trade_stock = total_trades / unique_stocks if unique_stocks > 0 else 0
        avg_trade_stock_annum = avg_trade_stock / unique_years
        
        wins = v_df[v_df['profit'] > 0]['profit']
        losses = v_df[v_df['profit'] <= 0]['profit']
        
        win_rate = (len(wins) / total_trades * 100) if total_trades > 0 else 0
        avg_win = (wins.mean() * 100) if not wins.empty else 0
        avg_loss = (losses.mean() * 100) if not losses.empty else 0
        max_profit = (v_df['profit'].max() * 100) if not v_df.empty else 0
        max_loss = (v_df['profit'].min() * 100) if not v_df.empty else 0
        
        # Best / Worst Stock
        stock_profits = v_df.groupby('symbol')['profit'].sum()
        best_stock = stock_profits.idxmax() if not stock_profits.empty else "N/A"
        worst_stock = stock_profits.idxmin() if not stock_profits.empty else "N/A"
        
        # Best / Worst Year
        year_profits = v_df.groupby('year')['profit'].sum()
        best_year = int(year_profits.idxmax()) if not year_profits.empty else "N/A"
        worst_year = int(year_profits.idxmin()) if not year_profits.empty else "N/A"
        
        metrics.append({
            'Variant': variant,
            'Total Trades': total_trades,
            'Win Rate': f"{win_rate:.1f}%",
            'Avg Win': f"{avg_win:+.2f}%",
            'Avg Loss': f"{avg_loss:+.2f}%",
            'Max Profit': f"{max_profit:+.2f}%",
            'Max Loss': f"{max_loss:+.2f}%",
            'Avg Tr/Stock': f"{avg_trade_stock:.1f}",
            'Avg Tr/Stock/Yr': f"{avg_trade_stock_annum:.1f}",
            'Best Stock': best_stock,
            'Worst Stock': worst_stock,
            'Best Year': best_year,
            'Worst Year': worst_year
        })
        
    summary = pd.DataFrame(metrics)
    summary = summary.sort_values(by='Win Rate', ascending=False)
    summary_html = summary.to_html(index=False, classes='summary-table')
    
    print("Computing Sector & Industry metrics...")
    # Best Variant for sector breakdown
    best_variant = summary.iloc[0]['Variant']
    best_df = df[df['variant'] == best_variant]
    
    sector_summary = best_df.groupby('sector').agg(
        Total_Trades=('profit', 'count'),
        Win_Rate=('profit', lambda x: (x > 0).mean() * 100),
        Avg_Profit=('profit', lambda x: x.mean() * 100)
    ).round(2).reset_index().sort_values(by='Win_Rate', ascending=False)
    sector_html = sector_summary.to_html(index=False, classes='summary-table')
    
    industry_summary = best_df.groupby('industry').agg(
        Total_Trades=('profit', 'count'),
        Win_Rate=('profit', lambda x: (x > 0).mean() * 100),
        Avg_Profit=('profit', lambda x: x.mean() * 100)
    ).round(2).reset_index().sort_values(by='Win_Rate', ascending=False)
    industry_html = industry_summary.to_html(index=False, classes='summary-table')
    
    sector_labels = json.dumps(sector_summary['sector'].tolist())
    sector_data = json.dumps(sector_summary['Total_Trades'].tolist())
    
    print("Generating HTML...")
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Regime Multi-Variant Report</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #121212; color: #e0e0e0; margin: 20px; }}
        h1, h2, h3 {{ color: #ffffff; }}
        .matrix {{ background: #1e1e1e; padding: 15px; border-radius: 8px; margin-bottom: 30px; font-family: monospace; white-space: pre-wrap; }}
        .variant-section {{ margin-bottom: 40px; background: #1a1a1a; padding: 15px; border-radius: 8px; border: 1px solid #333; }}
        table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }}
        th, td {{ padding: 8px; text-align: left; border-bottom: 1px solid #333; }}
        th {{ background-color: #2a2a2a; color: #fff; position: sticky; top: 0; }}
        tr:hover {{ background-color: #222; }}
        .profit {{ color: #00e676; font-weight: bold; }}
        .loss {{ color: #ff5252; font-weight: bold; }}
        table.summary-table {{ width: 100%; margin-bottom: 40px; }}
        .summary-table th {{ background-color: #007bff; color: white; font-size: 13px; text-align: center; }}
        .summary-table td {{ font-size: 13px; text-align: center; }}
        .chart-container {{ width: 500px; height: 500px; margin-bottom: 40px; }}
    </style>
</head>
<body>
    <h1>Strategy Variant Performance Report (Overall)</h1>
    <p>Filtered by RSI(3) &lt; 80 | Friction: 0.45% | Universal Stop: 2x ATR</p>
    
    <h2>Overall Summary (All Regimes Combined)</h2>
    {summary_html}
    
    <h2>Sector Performance (For Best Variant: {best_variant})</h2>
    <div style="display: flex; gap: 40px; align-items: flex-start;">
        <div style="flex: 1;">
            {sector_html}
        </div>
        <div class="chart-container">
            <canvas id="sectorPie"></canvas>
            <script>
                var ctx = document.getElementById('sectorPie').getContext('2d');
                var myPieChart = new Chart(ctx, {{
                    type: 'doughnut',
                    data: {{
                        labels: {sector_labels},
                        datasets: [{{
                            data: {sector_data},
                            backgroundColor: [
                                '#FF6384', '#36A2EB', '#FFCE56', '#4BC0C0', '#9966FF',
                                '#FF9F40', '#E7E9ED', '#8AC926', '#1982C4', '#6A4C93',
                                '#F15BB5', '#00BBF9'
                            ],
                            borderWidth: 0
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {{
                            legend: {{ position: 'right', labels: {{ color: '#fff' }} }}
                        }}
                    }}
                }});
            </script>
        </div>
    </div>
    
    <h2>Industry Performance (For Best Variant: {best_variant})</h2>
    {industry_html}
    
    <h2>Trade Logs by Strategy Variant</h2>
"""
    
    for variant in df['variant'].unique():
        html += f'<div class="variant-section">'
        html += f'<h3>Variant: {variant}</h3>'
        html += f'<div class="scroll-box"><table>'
        html += f'<tr><th>Symbol</th><th>Entry Date</th><th>Regime</th><th>Profit %</th><th>Exit Reason</th><th>Days Held</th></tr>'
        
        v_trades = df[df['variant'] == variant].sort_values('entry_date', ascending=False)
        
        for _, row in v_trades.iterrows():
            prof = row['profit'] * 100
            prof_class = "profit" if prof > 0 else "loss"
            html += f"<tr>"
            html += f"<td>{row['symbol']}</td>"
            html += f"<td>{row['entry_date']}</td>"
            html += f"<td>{row['regime']}</td>"
            html += f"<td class='{prof_class}'>{prof:+.2f}%</td>"
            html += f"<td>{row['exit_reason']}</td>"
            html += f"<td>{row['days_held']}</td>"
            html += f"</tr>"
        
        html += "</table></div></div>"
        
    html += "</body></html>"
    
    with open(report_path, "w", encoding='utf-8') as f:
        f.write(html)
        
    print(f"Success! Saved HTML report to {report_path}")

if __name__ == "__main__":
    generate_report()
