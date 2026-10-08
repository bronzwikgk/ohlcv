import os
import pandas as pd
import json

output_dir = r"E:\man-machine\datalist"
workspace_dir = r"E:\github\ohlcv\ohlcv_app\workspaces"

profiles = [
    "profile_HighMom_LowVol.csv",
    "profile_HighMom_HighVol.csv",
    "profile_LowMom_LowVol.csv",
    "profile_LowMom_HighVol.csv"
]

# Ensure workspace dir exists
os.makedirs(workspace_dir, exist_ok=True)

for p in profiles:
    file_path = os.path.join(output_dir, p)
    if os.path.exists(file_path):
        df = pd.read_csv(file_path)
        # Take up to 15 stocks from each bucket so the browser doesn't freeze loading hundreds of charts
        stocks = df['Symbol'].head(15).tolist()
        
        workspace_name = p.replace('.csv', '')
        
        workspace_data = {
            "stocks": stocks,
            "derivatives": [
                {"id": "rsi_5", "type": "line", "panelId": "rsi_panel"},
                {"id": "atr_14", "type": "line", "panelId": "atr_panel"}
            ],
            "timeframes": {},
            "lookbacks": {}
        }
        
        ws_path = os.path.join(workspace_dir, f"{workspace_name}.json")
        with open(ws_path, 'w') as f:
            json.dump(workspace_data, f, indent=4)
            
        print(f"Created Workspace: {workspace_name}.json with {len(stocks)} stocks.")
