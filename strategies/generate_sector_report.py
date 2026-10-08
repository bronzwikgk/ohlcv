import pandas as pd
import json
import os

def generate_sector_report():
    raw_csv = "E:/github/ohlcv/output/regime_raw_trades.csv"
    meta_file = "E:/github/ohlcv/data/symbol_meta.json"
    report_path = "E:/github/ohlcv/output/sector_report.html"
    
    if not os.path.exists(raw_csv):
        print(f"Error: {raw_csv} not found.")
        return
        
    df = pd.read_csv(raw_csv)
    
    if os.path.exists(meta_file):
        with open(meta_file, 'r') as f:
            meta = json.load(f)
        df['sector'] = df['symbol'].map(lambda x: meta.get(x, {}).get('sector', 'Unknown'))
        df['industry'] = df['symbol'].map(lambda x: meta.get(x, {}).get('industry', 'Unknown'))
    else:
        df['sector'] = 'Unknown'
        df['industry'] = 'Unknown'
        
    # Get best variant by win rate
    best_variant = df.groupby('variant').apply(lambda x: (x['profit'] > 0).mean()).idxmax()
    best_df = df[df['variant'] == best_variant]
    
    sector_summary = best_df.groupby('sector').agg(
        Total_Trades=('profit', 'count'),
        Win_Rate=('profit', lambda x: (x > 0).mean() * 100),
        Avg_Profit=('profit', lambda x: x.mean() * 100)
    ).round(2).reset_index().sort_values(by='Total_Trades', ascending=False)
    
    sector_html = sector_summary.to_html(index=False, classes='summary-table')
    
    sector_labels = json.dumps(sector_summary['sector'].tolist())
    sector_data = json.dumps(sector_summary['Total_Trades'].tolist())
    
    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Sector Distribution Report</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{ font-family: 'Inter', sans-serif; background: #121212; color: #e0e0e0; margin: 20px; padding: 20px; }}
        h1, h2 {{ color: #ffffff; }}
        table.summary-table {{ width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px; background: #1e1e1e; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #333; }}
        th {{ background-color: #007bff; color: #fff; }}
        tr:hover {{ background-color: #222; }}
        .chart-container {{ width: 500px; height: 500px; }}
    </style>
</head>
<body>
    <h1>Sector Performance & Distribution</h1>
    <p>Based on the absolute best strategy variant: <strong>{best_variant}</strong></p>
    
    <div style="display: flex; gap: 50px; align-items: flex-start; margin-top: 40px;">
        <div style="flex: 1; max-width: 600px;">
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
                            borderWidth: 1,
                            borderColor: '#121212'
                        }}]
                    }},
                    options: {{
                        responsive: true,
                        maintainAspectRatio: false,
                        plugins: {{
                            legend: {{ position: 'right', labels: {{ color: '#e0e0e0', font: {{ size: 14 }} }} }}
                        }}
                    }}
                }});
            </script>
        </div>
    </div>
</body>
</html>
"""
    with open(report_path, "w", encoding='utf-8') as f:
        f.write(html)
    print(f"Saved lightweight sector report to {report_path}")

if __name__ == "__main__":
    generate_sector_report()
