import pandas as pd
import numpy as np
import os
import warnings
warnings.filterwarnings('ignore')

def calculate_slope(series, window):
    # Calculate linear regression slope (b)
    x = np.arange(window)
    x_mean = x.mean()
    x_var = ((x - x_mean)**2).sum()
    if x_var == 0: return pd.Series(np.nan, index=series.index)
    
    def slope(y):
        if len(y) < window or np.isnan(y).any(): return np.nan
        y_mean = np.mean(y)
        return ((x - x_mean) * (y - y_mean)).sum() / x_var
        
    return series.rolling(window).apply(slope, raw=True)

data_dir = r"E:\github\ohlcv\data\market\nse\mstock"
stocks = ['GLENMARK.csv', 'KEC.csv', 'ABBOTINDIA.csv', 'BPCL.csv', 'SAIL.csv']

all_data = []

print("Gathering evidence on indicator relationships for High-Frequency (3-8 day) setups...\n")

for s in stocks:
    fp = os.path.join(data_dir, s)
    try:
        df = pd.read_csv(fp)
        
        # 1. Price and Targets
        df['fwd_5d_return'] = df['Close'].shift(-5) / df['Close'] - 1
        
        # 2. RSI (Short term for high freq)
        delta = df['Close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=5).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=5).mean()
        rs = gain / loss
        df['rsi_5'] = 100 - (100 / (1 + rs))
        
        # 3. ROC (Momentum)
        df['roc_8'] = df['Close'].pct_change(8) * 100
        
        # 4. LinReg Slope (Velocity) - Lookback 8 days for short-term trend
        slope = calculate_slope(df['Close'], 8)
        avg_price = df['Close'].rolling(8).mean()
        df['slope_8'] = (slope / avg_price) * 100 # Normalized percentage slope
        
        # 5. Acceleration (Change in slope)
        df['accel_8'] = df['slope_8'].diff(3)
        
        df = df.dropna()
        all_data.append(df)
    except Exception as e:
        pass

if len(all_data) > 0:
    combined = pd.concat(all_data, ignore_index=True)
    
    print("=========================================================")
    print(" EVIDENCE 1: HOW RSI BEHAVES DEPENDING ON ROC MOMENTUM")
    print("=========================================================")
    print("When a stock has High Momentum vs Low Momentum, the 'oversold' RSI level shifts.")
    
    bins = [-np.inf, -5, 0, 5, np.inf]
    labels = ['Severe Downtrend (ROC < -5%)', 'Mild Downtrend (ROC -5% to 0%)', 'Mild Uptrend (ROC 0% to 5%)', 'Strong Uptrend (ROC > 5%)']
    combined['roc_regime'] = pd.cut(combined['roc_8'], bins=bins, labels=labels)
    
    regime_stats = combined.groupby('roc_regime').agg({
        'rsi_5': ['mean', lambda x: np.percentile(x, 25), lambda x: np.percentile(x, 75)],
        'fwd_5d_return': ['count', 'mean']
    })
    regime_stats.columns = ['Avg_RSI', 'RSI_25th', 'RSI_75th', 'Total_Days', 'Avg_5d_Fwd_Return']
    
    for row in regime_stats.itertuples():
        print(f"\n{row.Index}:")
        print(f"  - Frequency: {row.Total_Days} days in this regime")
        print(f"  - RSI Range: 25th percentile is {row.RSI_25th:.1f}, Avg is {row.Avg_RSI:.1f}")
        print(f"  - Future 5-Day Return: {(row.Avg_5d_Fwd_Return * 100):.2f}%")
        
    print("\n=========================================================")
    print(" EVIDENCE 2: LINEAR REGRESSION SLOPE vs ACCELERATION")
    print("=========================================================")
    print("For a 3-8 day rotation, does catching negative acceleration (pullback) in a positive slope (uptrend) work?")
    
    # Positive Slope (Trend is UP) but Negative Acceleration (Pulling back)
    pullback_cond = (combined['slope_8'] > 0) & (combined['accel_8'] < -0.5)
    
    # Positive Slope (Trend is UP) and Positive Acceleration (Breaking out)
    breakout_cond = (combined['slope_8'] > 0) & (combined['accel_8'] > 0.5)
    
    pb = combined[pullback_cond]
    bo = combined[breakout_cond]
    
    print(f"\nCondition A: Buy the Pullback (Slope > 0, Accel < 0)")
    print(f"  - Frequency: {len(pb)} occurrences")
    print(f"  - Avg 5-Day Fwd Return: {(pb['fwd_5d_return'].mean() * 100):.2f}%")
    print(f"  - Win Rate (Profitable after 5 days): {(len(pb[pb['fwd_5d_return'] > 0]) / len(pb) * 100):.1f}%")
    
    print(f"\nCondition B: Buy the Breakout (Slope > 0, Accel > 0)")
    print(f"  - Frequency: {len(bo)} occurrences")
    print(f"  - Avg 5-Day Fwd Return: {(bo['fwd_5d_return'].mean() * 100):.2f}%")
    print(f"  - Win Rate (Profitable after 5 days): {(len(bo[bo['fwd_5d_return'] > 0]) / len(bo) * 100):.1f}%")
