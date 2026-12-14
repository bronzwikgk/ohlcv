import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import random
from scipy.stats import kurtosis
from mpl_toolkits.mplot3d import Axes3D

data_dir = 'D:/0dot1_Aug_2016_master/data/mstock_mtf_daily_data'
all_files = [f.replace('.csv', '') for f in os.listdir(data_dir) if f.endswith('.csv')]
# Sample 150 stocks for robust 3D clustering
basket = random.sample(all_files, min(150, len(all_files))) 
BLOCK_SIZE = 63 # Approx 3 months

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
    
    # 2-day distribution bell curve
    df['roc_2'] = df['close'].pct_change(2) * 100.0
    
    for i in range(len(df) - BLOCK_SIZE, -1, -BLOCK_SIZE):
        block = df.iloc[i : i + BLOCK_SIZE].dropna(subset=['roc_2'])
        if len(block) < int(BLOCK_SIZE * 0.8): continue
        
        roc = block['roc_2'].values
        
        # 1. Center - Drift Direction
        mean_val = np.mean(roc)
        
        # 2. Right-side spread (Upside potential)
        p90 = np.percentile(roc, 90)
        right_tail_vals = roc[roc >= p90]
        right_tail = np.mean(right_tail_vals) if len(right_tail_vals) > 0 else 0
        
        # 3. Left-side spread (Downside fragility)
        p10 = np.percentile(roc, 10)
        left_tail_vals = roc[roc <= p10]
        left_tail = abs(np.mean(left_tail_vals)) if len(left_tail_vals) > 0 else 0
        
        # 4. Choppiness
        kurt = kurtosis(roc)
        
        # Metrics
        speed = mean_val + right_tail
        stability = right_tail - left_tail
        choppiness = kurt
        
        features_list.append({
            'symbol': symbol,
            'start_date': block['date'].iloc[0],
            'end_date': block['date'].iloc[-1],
            'mean': mean_val,
            'right_tail': right_tail,
            'left_tail': left_tail,
            'speed': speed,
            'stability': stability,
            'choppiness': choppiness
        })

df_features = pd.DataFrame(features_list)

# --- 3D CLUSTER PLOT ---
fig = plt.figure(figsize=(12, 10))
ax = fig.add_subplot(111, projection='3d')

# Subsample to avoid overlapping blobs
sample_df = df_features.sample(min(2000, len(df_features)))

# X = Left Tail (Risk), Y = Right Tail (Upside), Z = Center (Drift)
x = sample_df['left_tail'] 
y = sample_df['right_tail'] 
z = sample_df['mean'] 

sc = ax.scatter(x, y, z, c=sample_df['stability'], cmap='RdYlGn', s=25, alpha=0.7)
ax.set_xlabel('Left Tail (Downside Risk)')
ax.set_ylabel('Right Tail (Upside Potential)')
ax.set_zlabel('Mean (Center Drift)')
plt.title("3D Profile Clusters: Risk vs Upside vs Drift")
plt.colorbar(sc, label="Stability Score (Right - Left)")
plt.show()

# --- CLUSTER NAMING RULES ---
def identify_cluster(row):
    # Right-heavy + low-left + tight-center -> Stable Fast Winner
    if row['right_tail'] > 4.5 and row['left_tail'] < 3.5 and abs(row['mean']) < 0.8:
        return 'Stable Fast Winner'
    # Right-heavy + low-left + wide-center -> Choppy Fast Winner
    elif row['right_tail'] > 4.5 and row['left_tail'] < 3.5 and abs(row['mean']) >= 0.8:
        return 'Choppy Fast Winner'
    # Heavy left tail
    elif row['left_tail'] > 5.0 and row['right_tail'] < 4.0:
        return 'Bleeder'
    # High upside, High downside
    elif row['right_tail'] >= 5.0 and row['left_tail'] >= 5.0:
        return 'Volatile / Whiplash'
    # Tight everywhere
    elif row['right_tail'] < 3.0 and row['left_tail'] < 3.0:
        return 'Grinding Range'
    else:
        return 'Indecisive'

df_features['cluster'] = df_features.apply(identify_cluster, axis=1)

print("="*80)
print("CLUSTER DISTRIBUTIONS:")
print(df_features['cluster'].value_counts())
print("="*80)

# --- VISUALIZING THE CLUSTERS ---
clusters_to_plot = ['Stable Fast Winner', 'Choppy Fast Winner', 'Volatile / Whiplash', 'Bleeder']
for c in clusters_to_plot:
    matches = df_features[df_features['cluster'] == c]
    if len(matches) == 0: continue
    
    print(f"\n[{c}] EXAMPLES:")
    
    # Pick 3 random examples
    sample = matches.sample(min(3, len(matches)))
    
    for idx, row in sample.iterrows():
        sym = row['symbol']
        file_path = os.path.join(data_dir, f"{sym}.csv")
        df = pd.read_csv(file_path)
        df.rename(columns=lambda x: x.strip().lower(), inplace=True)
        if 'time' in df.columns: df.rename(columns={'time': 'date'}, inplace=True)
        df['date'] = pd.to_datetime(df['date'])
        df['roc_2'] = df['close'].pct_change(2) * 100.0
        
        block = df[(df['date'] >= row['start_date']) & (df['date'] <= row['end_date'])]
        roc = block['roc_2'].dropna().values
        
        fig, axes = plt.subplots(1, 2, figsize=(18, 5))
        
        # Price Axis
        axes[0].plot(block['date'], block['close'], color='black', label='Price')
        axes[0].set_title(f"{sym} | {row['start_date'].date()} to {row['end_date'].date()} | {c}")
        axes[0].set_yscale('log')
        axes[0].grid(True, alpha=0.3)
        
        # Histogram Axis
        sns.histplot(roc, kde=True, ax=axes[1], color='dodgerblue', bins=20)
        axes[1].set_xlim(-15, 15)
        axes[1].set_ylim(0, 20)
        
        title_stats = (f"2-Day ROC | Speed: {row['speed']:.2f} | Stability: {row['stability']:.2f} | "
                       f"Center: {row['mean']:.2f} | R: {row['right_tail']:.2f} | L: {row['left_tail']:.2f}")
        axes[1].set_title(title_stats)
        
        # Mark center
        axes[1].axvline(row['mean'], color='red', linestyle='--', linewidth=2, label='Mean Drift')
        
        # Shade the tails implicitly by drawing vertical lines at P10 and P90 thresholds
        p10 = np.percentile(roc, 10)
        p90 = np.percentile(roc, 90)
        axes[1].axvspan(-15, p10, color='red', alpha=0.1, label='Left Tail (Risk)')
        axes[1].axvspan(p90, 15, color='green', alpha=0.1, label='Right Tail (Reward)')
        
        axes[1].legend()
        plt.show()
