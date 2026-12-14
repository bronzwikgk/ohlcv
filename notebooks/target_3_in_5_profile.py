import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import random
from scipy.stats import kurtosis, skew, entropy

data_dir = 'D:/0dot1_Aug_2016_master/data/mstock_mtf_daily_data'
all_files = [f.replace('.csv', '') for f in os.listdir(data_dir) if f.endswith('.csv')]
# Large sample to find these rare profiles
basket = random.sample(all_files, min(250, len(all_files))) 
BLOCK_SIZE = 63 # 3 months

features_list = []

for symbol in basket:
    file_path = os.path.join(data_dir, f"{symbol}.csv")
    try:
        df = pd.read_csv(file_path)
    except:
        continue
    df.rename(columns=lambda x: x.strip().lower(), inplace=True)
    if 'time' in df.columns: df.rename(columns={'time': 'date'}, inplace=True)
    df['date'] = pd.to_datetime(df['date'])
    
    # Using 1-day ROC to perfectly capture the daily drift of 0.6% - 1.0%
    df['roc_1'] = df['close'].pct_change() * 100.0
    
    for i in range(len(df) - BLOCK_SIZE, -1, -BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE].dropna(subset=['roc_1'])
        if len(block) < int(BLOCK_SIZE * 0.8): continue
        
        roc = block['roc_1'].values
        
        # 1. Base Stats
        mean_val = np.mean(roc)
        std_val = np.std(roc)
        skew_val = skew(roc)
        kurt_val = kurtosis(roc)
        
        # 2. Entropy (Choppiness / Randomness)
        hist_counts, _ = np.histogram(roc, bins='auto', density=True)
        hist_counts = hist_counts[hist_counts > 0]
        ent = entropy(hist_counts)
        
        # 3. Tail Magnitudes (P10/P90)
        p90 = np.percentile(roc, 90)
        p10 = np.percentile(roc, 10)
        right_tail_mag = np.mean(roc[roc >= p90]) if len(roc[roc >= p90]) > 0 else 0
        left_tail_mag = abs(np.mean(roc[roc <= p10])) if len(roc[roc <= p10]) > 0 else 0
        
        # 4. Tail Area (Frequency of outliers > 1.5% vs < -1.5%)
        # Used for the boolean filter
        right_tail_area = len(roc[roc > 1.5])
        left_tail_area = len(roc[roc < -1.5])
        
        # 5. Composite Score for the 3% target in 3-5 days
        score = (mean_val * 3) + (skew_val * 1) - (left_tail_mag * 2) - (kurt_val * 0.5) - (ent * 1)
        
        # 6. Strict Hard Filters
        is_target = False
        if (mean_val > 0.5) and (1.5 <= std_val <= 3.0) and (left_tail_area < right_tail_area):
            is_target = True
            
        features_list.append({
            'symbol': symbol,
            'start_date': block['date'].iloc[0],
            'end_date': block['date'].iloc[-1],
            'mean': mean_val,
            'std': std_val,
            'skew': skew_val,
            'kurtosis': kurt_val,
            'entropy': ent,
            'left_tail': left_tail_mag,
            'right_tail': right_tail_mag,
            'score': score,
            'is_target': is_target
        })

df_features = pd.DataFrame(features_list)

# --- RESULTS ---
targets = df_features[df_features['is_target'] == True].sort_values(by='score', ascending=False)

print("="*80)
print(f"Total Blocks Analyzed: {len(df_features)}")
print(f"Perfect 3-in-5 Target Profiles Found: {len(targets)}")
print("="*80)

if len(targets) > 0:
    # Display top 5 scoring target profiles
    top_targets = targets.head(5)
    
    for idx, row in top_targets.iterrows():
        sym = row['symbol']
        file_path = os.path.join(data_dir, f"{sym}.csv")
        df = pd.read_csv(file_path)
        df.rename(columns=lambda x: x.strip().lower(), inplace=True)
        if 'time' in df.columns: df.rename(columns={'time': 'date'}, inplace=True)
        df['date'] = pd.to_datetime(df['date'])
        df['roc_1'] = df['close'].pct_change() * 100.0
        
        block = df[(df['date'] >= row['start_date']) & (df['date'] <= row['end_date'])]
        roc = block['roc_1'].dropna().values
        
        fig, axes = plt.subplots(1, 2, figsize=(18, 5))
        
        # Price Axis
        axes[0].plot(block['date'], block['close'], color='black', label='Price')
        axes[0].set_title(f"3-in-5 Target | {sym} | {row['start_date'].date()} to {row['end_date'].date()}")
        axes[0].set_yscale('log')
        axes[0].grid(True, alpha=0.3)
        
        # Histogram Axis
        sns.histplot(roc, kde=True, ax=axes[1], color='mediumseagreen', bins=20)
        axes[1].set_xlim(-10, 10)
        axes[1].set_ylim(0, 15)
        
        title_stats = (f"Score: {row['score']:.2f} | Drift(μ): {row['mean']:.2f}% | Vol(σ): {row['std']:.2f}%\n"
                       f"Skew: {row['skew']:.2f} | Kurtosis: {row['kurtosis']:.2f} | L-Tail: {row['left_tail']:.2f}")
        axes[1].set_title(title_stats)
        
        axes[1].axvline(row['mean'], color='red', linestyle='--', linewidth=2, label='Mean Drift')
        
        # Visually highlight the standard deviation zone (the tight center)
        axes[1].axvspan(row['mean'] - row['std'], row['mean'] + row['std'], color='gold', alpha=0.2, label='±1σ Tight Center')
        
        axes[1].legend()
        plt.show()
else:
    print("No perfect matches found in this random sample. The filter criteria is extremely exclusive!")
