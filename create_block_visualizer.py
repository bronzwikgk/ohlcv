import os
import json

py_code = '''
# %% [markdown]
# # Profile Studio: Block Visualizer
# This notebook takes 5 Midcap stocks, limits data to 1 year, and chops them into non-overlapping 2-month blocks.
# We then plot Log Price, ROC, Rolling Std of ROC, and Rolling Std Error of ROC to visually classify the regimes.

# %%
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
import math

# ==========================================
# CONFIGURATION
# ==========================================
DATA_DIR = r"E:\\data\\ohlcv\\NSE"
BASKET = ["DIXON", "KPITTECH", "POLYCAB", "TRENT", "ASTRAL"]

TRADING_DAYS_YEAR = 252
BLOCK_SIZE = 42  # Approx 2 months of trading days
ROC_ROLLING_WINDOW = 5 # Window to calculate Rolling Std/Err of ROC

print(f"Configured to process {len(BASKET)} stocks into ~{int(TRADING_DAYS_YEAR/BLOCK_SIZE)} blocks each.")

# %% [markdown]
# ### Block Extraction and Math Engine
# This function measures the core attributes (Amplitude, Frequency, Outcome) and prepares the timeseries math.

# %%
def process_stock_blocks(symbol):
    file_path = os.path.join(DATA_DIR, f"{symbol}.csv")
    if not os.path.exists(file_path):
        print(f"Data not found for {symbol}")
        return []
        
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    df = df.sort_values('date').reset_index(drop=True)
    
    # Restrict to last 1 year (252 days)
    df = df.tail(TRADING_DAYS_YEAR).reset_index(drop=True)
    
    blocks = []
    # Create non-overlapping chunks
    num_blocks = len(df) // BLOCK_SIZE
    for i in range(num_blocks):
        start_idx = i * BLOCK_SIZE
        end_idx = start_idx + BLOCK_SIZE
        block_df = df.iloc[start_idx:end_idx].copy()
        
        # --- Core Math ---
        # 1. Log Price
        block_df['log_close'] = np.log(block_df['close'])
        
        # 2. Rate of Change (ROC) of Log Price (Daily Returns)
        block_df['roc'] = block_df['log_close'].diff()
        
        # 3. Rolling Std Dev of ROC
        block_df['roc_std'] = block_df['roc'].rolling(ROC_ROLLING_WINDOW).std()
        
        # 4. Std Error of ROC (Std / sqrt(N))
        block_df['roc_stderr'] = block_df['roc_std'] / math.sqrt(ROC_ROLLING_WINDOW)
        
        # --- Profile Attributes ---
        start_price = block_df['close'].iloc[0]
        end_price = block_df['close'].iloc[-1]
        
        outcome_pct = ((end_price - start_price) / start_price) * 100
        amplitude_pct = ((block_df['high'].max() - block_df['low'].min()) / block_df['low'].min()) * 100
        
        # Frequency (Reversals)
        block_df['daily_return'] = block_df['close'].diff()
        directions = np.where(block_df['daily_return'] > 0, 1, -1)
        reversals = sum(1 for j in range(1, len(directions)) if directions[j] != directions[j-1])
        
        blocks.append({
            'symbol': symbol,
            'start_date': block_df['date'].iloc[0].strftime('%Y-%m-%d'),
            'end_date': block_df['date'].iloc[-1].strftime('%Y-%m-%d'),
            'data': block_df,
            'outcome': outcome_pct,
            'amplitude': amplitude_pct,
            'frequency': reversals
        })
        
    return blocks

# Extract all blocks
all_blocks = []
for sym in BASKET:
    all_blocks.extend(process_stock_blocks(sym))

print(f"Successfully extracted {len(all_blocks)} blocks total.")

# %% [markdown]
# ### Visualizing the Blocks
# For each block, we will plot a 4-panel chart showing Log Price, ROC, ROC Std Dev, and ROC Std Error.

# %%
def plot_block(block, index):
    df = block['data']
    dates = df['date']
    
    fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
    fig.suptitle(f"Block #{index} | {block['symbol']} | {block['start_date']} to {block['end_date']}", fontsize=14, fontweight='bold')
    
    # Add Text Box with Attributes
    textstr = f"Outcome: {block['outcome']:.2f}%\\nAmplitude: {block['amplitude']:.2f}%\\nFrequency: {block['frequency']} reversals"
    props = dict(boxstyle='round', facecolor='wheat', alpha=0.5)
    axes[0].text(0.02, 0.95, textstr, transform=axes[0].transAxes, fontsize=10, verticalalignment='top', bbox=props)
    
    # 1. Log Price
    axes[0].plot(dates, df['log_close'], color='blue', linewidth=2)
    axes[0].set_ylabel('Log Price')
    axes[0].grid(True, alpha=0.3)
    
    # 2. ROC
    axes[1].plot(dates, df['roc'], color='purple', linewidth=1.5)
    axes[1].axhline(0, color='black', linestyle='--', alpha=0.5)
    axes[1].set_ylabel('ROC (Log Returns)')
    axes[1].grid(True, alpha=0.3)
    
    # 3. Std Dev of ROC
    axes[2].plot(dates, df['roc_std'], color='red', linewidth=1.5)
    axes[2].set_ylabel(f'Std Dev ROC ({ROC_ROLLING_WINDOW}d)')
    axes[2].grid(True, alpha=0.3)
    
    # 4. Std Error of ROC
    axes[3].plot(dates, df['roc_stderr'], color='orange', linewidth=1.5)
    axes[3].set_ylabel(f'Std Error ROC ({ROC_ROLLING_WINDOW}d)')
    axes[3].grid(True, alpha=0.3)
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

# Plot all 30 blocks
for i, block in enumerate(all_blocks):
    plot_block(block, i+1)

# %% [markdown]
# ### Conclusion
# By looking at the charts above, you can visually classify profiles. 
# For example, if a block has high Amplitude but a flat Log Price trend, the ROC will oscillate wildly and ROC Std Dev will spike—this is a **Choppy Profile**.
# If the Log Price forms a clean staircase, ROC stays consistently positive with low ROC Std Dev—this is a **Smooth Momentum Profile**.
'''

notebooks_dir = 'E:/github/ohlcv/notebooks'
cells = []
for block in py_code.split('# %%'):
    block = block.strip()
    if not block: continue
    if block.startswith('[markdown]'):
        source = block.replace('[markdown]', '').strip().split('\n')
        source = [line[2:] + '\n' if line.startswith('# ') else line + '\n' for line in source]
        cells.append({'cell_type': 'markdown', 'metadata': {}, 'source': source})
    else:
        source = [line + '\n' for line in block.split('\n')]
        cells.append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': source})

notebook = {'cells': cells, 'metadata': {}, 'nbformat': 4, 'nbformat_minor': 4}

ipynb_file = os.path.join(notebooks_dir, 'block_profile_studio.ipynb')
with open(ipynb_file, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=2)

print('Successfully generated block_profile_studio.ipynb')
