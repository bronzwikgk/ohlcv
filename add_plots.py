import os
import json

py_file = 'E:/github/ohlcv/profile_prototype.py'
with open(py_file, 'r', encoding='utf-8') as f:
    content = f.read()

# Add a section to plot the actual price charts
new_plot_code = '''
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
'''

if "def plot_block_chart" not in content:
    content += '\n' + new_plot_code

# Save the updated py file
with open(py_file, 'w', encoding='utf-8') as f:
    f.write(content)

# Convert to IPYNB
notebooks_dir = 'E:/github/ohlcv/notebooks'
cells = []
blocks = content.split('# %%')
for block in blocks:
    block = block.strip()
    if not block:
        continue
        
    if block.startswith('[markdown]'):
        source = block.replace('[markdown]', '').strip().split('\n')
        source = [line[2:] + '\n' if line.startswith('# ') else line + '\n' for line in source]
        cells.append({'cell_type': 'markdown', 'metadata': {}, 'source': source})
    else:
        source = [line + '\n' for line in block.split('\n')]
        cells.append({'cell_type': 'code', 'execution_count': None, 'metadata': {}, 'outputs': [], 'source': source})

notebook = {'cells': cells, 'metadata': {}, 'nbformat': 4, 'nbformat_minor': 4}

ipynb_file = os.path.join(notebooks_dir, 'profile_prototype.ipynb')
with open(ipynb_file, 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=2)

print('Updated prototype with price chart plots.')
