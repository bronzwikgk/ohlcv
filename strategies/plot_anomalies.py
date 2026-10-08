import pandas as pd
import matplotlib.pyplot as plt
import os

def plot_trade(symbol, entry_date, days_held, title, filename):
    file_path = f"E:/github/ohlcv/data/market/nse/csv/{symbol}.csv"
    if not os.path.exists(file_path):
        print(f"Data not found for {symbol}")
        return
        
    df = pd.read_csv(file_path)
    df['Date'] = pd.to_datetime(df['Date'])
    df = df.sort_values('Date').reset_index(drop=True)
    
    # Scale High and Low
    ratio = df['Adj Close'] / df['Close']
    df['High'] = df['High'] * ratio
    df['Low'] = df['Low'] * ratio
    df['Close'] = df['Adj Close']
    
    entry_dt = pd.to_datetime(entry_date)
    
    try:
        entry_idx = df[df['Date'] >= entry_dt].index[0]
    except IndexError:
        return
        
    start_idx = max(0, entry_idx - 60)
    end_idx = min(len(df) - 1, entry_idx + days_held + 20)
    
    plot_df = df.iloc[start_idx:end_idx]
    
    plt.figure(figsize=(12, 6))
    plt.plot(plot_df['Date'], plot_df['Close'], label='Adj Close', color='blue')
    plt.axvline(entry_dt, color='green', linestyle='--', label='Entry Date')
    
    exit_dt = df.iloc[min(len(df)-1, entry_idx + days_held)]['Date']
    plt.axvline(exit_dt, color='red', linestyle='--', label='Exit Date')
    
    plt.title(title)
    plt.xlabel('Date')
    plt.ylabel('Adjusted Price')
    plt.legend()
    plt.grid(True)
    
    out_path = f"C:/Users/0dot1/.gemini/antigravity-ide/brain/4b53abca-f17c-4f67-9a0c-ed9d57cfb040/{filename}"
    plt.savefig(out_path)
    plt.close()
    print(f"Saved {out_path}")

plot_trade('CARBORUNIV', '2004-08-10', 43, 'The 500% Bug (CARBORUNIV)', 'bug_trade_carboruniv.png')
plot_trade('KARURVYSYA', '2011-04-04', 1, 'Worst Loss -25% (KARURVYSYA)', 'loss_trade_karurvysya.png')
