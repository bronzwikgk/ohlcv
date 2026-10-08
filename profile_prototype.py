# %% [markdown]
# # Volatility Profile Builder Prototype
# This notebook measures the Change, Amplitude, and Frequency (Reversals) 
# for a basket of Small Cap stocks over 1-Month rolling blocks (20 trading days).

# %%
import pandas as pd
import numpy as np
import os
import matplotlib.pyplot as plt

# Define our Small Cap / Mid Cap basket
basket = ["ANGELONE", "CAMS", "CDSL", "BSE", "MCX"]
data_dir = r"E:\data\ohlcv\NSE"
BLOCK_SIZE = 20  # ~1 month of trading days

# Prepare an empty list to store all blocks across all stocks
all_blocks = []

def measure_block(block_df, symbol):
    """Measures Change, Amplitude, and Frequency for a 1-month slice of data."""
    start_price = block_df['close'].iloc[0]
    end_price = block_df['close'].iloc[-1]
    
    # 1. Net Change (%)
    net_change_pct = ((end_price - start_price) / start_price) * 100
    
    # 2. Amplitude (%) -> Max High vs Min Low
    highest_high = block_df['high'].max()
    lowest_low = block_df['low'].min()
    amplitude_pct = ((highest_high - lowest_low) / lowest_low) * 100
    
    # 3. Frequency -> Number of Daily Reversals
    directions = block_df['direction'].values
    reversals = 0
    for i in range(1, len(directions)):
        if directions[i] != directions[i-1]:
            reversals += 1
            
    return {
        "Symbol": symbol,
        "End_Date": block_df['date'].iloc[-1].strftime('%Y-%m-%d'),
        "Change_Pct": round(net_change_pct, 2),
        "Amplitude_Pct": round(amplitude_pct, 2),
        "Reversals": reversals
    }

# %% [markdown]
# ### Process the Data
# We will loop through each stock, calculate daily directions, and extract our 20-day blocks.

# %%
for symbol in basket:
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    
    if not os.path.exists(file_path):
        print(f"Skipping {symbol} - CSV not found at {file_path}")
        continue
        
    # Load and clean data
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    
    # Ensure date column exists
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    df = df.sort_values('date').reset_index(drop=True)
    
    # Calculate daily direction (+1 for up, -1 for down)
    df['daily_return'] = df['close'].diff()
    df['direction'] = np.where(df['daily_return'] > 0, 1, -1)
    
    # Extract Rolling Blocks
    print(f"Processing {symbol}... (Total Days: {len(df)})")
    for i in range(len(df) - BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE]
        metrics = measure_block(block, symbol)
        all_blocks.append(metrics)

# Combine into a single Master Database
profile_df = pd.DataFrame(all_blocks)
print(f"\nSuccessfully extracted {len(profile_df)} rolling 1-month blocks!")
profile_df.head()

# %% [markdown]
# ### Mining Profiles
# Now we can query our database to find specific "Volatility Signatures".
# Let's find "Smooth Momentum" blocks: Big moves with very few pullbacks.

# %%
# Rule: Amplitude > 20%, Positive Change > 15%, Very few daily reversals (< 8 out of 20 days)
momentum_blocks = profile_df[
    (profile_df['Amplitude_Pct'] > 20.0) & 
    (profile_df['Change_Pct'] > 15.0) & 
    (profile_df['Reversals'] < 8)
]

print(f"Found {len(momentum_blocks)} 'Smooth Momentum' blocks.")
momentum_blocks.sort_values('Amplitude_Pct', ascending=False).head(10)

# %% [markdown]
# Let's find "High-Volatility Chop" blocks. 
# Huge swings, but ultimately went nowhere and reversed constantly.

# %%
# Rule: Amplitude > 20%, but Net Change is basically 0, and constantly reversing direction.
chop_blocks = profile_df[
    (profile_df['Amplitude_Pct'] > 20.0) & 
    (profile_df['Change_Pct'].abs() < 3.0) & 
    (profile_df['Reversals'] >= 10)
]

print(f"Found {len(chop_blocks)} 'Volatile Chop' blocks.")
chop_blocks.sort_values('Amplitude_Pct', ascending=False).head(10)

# %% [markdown]
# ### Visualizing the Profiles
# Let's plot Amplitude vs Frequency (Reversals) to visually see the regimes.

# %%
plt.figure(figsize=(10, 6))

# Plot all blocks lightly in the background
plt.scatter(profile_df['Reversals'], profile_df['Amplitude_Pct'], alpha=0.1, color='gray', label='All Blocks')

# Highlight our Momentum Blocks in Green
plt.scatter(momentum_blocks['Reversals'], momentum_blocks['Amplitude_Pct'], color='green', label='Smooth Momentum', alpha=0.7)

# Highlight our Chop Blocks in Red
plt.scatter(chop_blocks['Reversals'], chop_blocks['Amplitude_Pct'], color='red', label='Volatile Chop', alpha=0.7)

plt.title('Volatility Profile Mapping (1-Month Blocks)')
plt.xlabel('Frequency (Number of Reversals in 20 days)')
plt.ylabel('Amplitude (Max % Swing)')
plt.legend()
plt.grid(True, alpha=0.3)
plt.show()


# %% [markdown]
# ### Visualizing the Actual Blocks (Price Charts)
# Let's plot the actual Close Price charts for the top 3 blocks we found in each category so you can visually verify what these profiles look like in reality.

# %%
def plot_block_chart(symbol, end_date, title_prefix, color):
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    if not os.path.exists(file_path): return
    
    df = pd.read_csv(file_path)
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    date_col = 'time' if 'time' in df.columns else 'date'
    df['date'] = pd.to_datetime(df[date_col])
    
    # Find the end_date index
    end_idx = df[df['date'].dt.strftime('%Y-%m-%d') == end_date].index
    if len(end_idx) == 0: return
    end_idx = end_idx[0]
    
    # Extract the block
    start_idx = max(0, end_idx - BLOCK_SIZE + 1)
    block_df = df.iloc[start_idx:end_idx+1]
    
    plt.figure(figsize=(6, 3))
    plt.plot(block_df['date'], block_df['close'], color=color, linewidth=2)
    plt.title(f"{title_prefix} - {symbol} (Ending {end_date})")
    plt.grid(True, alpha=0.3)
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()

print("--- Top 3 SMOOTH MOMENTUM Blocks ---")
top_momentum = momentum_blocks.sort_values('Amplitude_Pct', ascending=False).head(3)
for _, row in top_momentum.iterrows():
    plot_block_chart(row['Symbol'], row['End_Date'], "Momentum", "green")

print("--- Top 3 VOLATILE CHOP Blocks ---")
top_chop = chop_blocks.sort_values('Amplitude_Pct', ascending=False).head(3)
for _, row in top_chop.iterrows():
    plot_block_chart(row['Symbol'], row['End_Date'], "Chop", "red")
