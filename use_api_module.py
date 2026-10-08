import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Add import at the top
if 'import { fetchRawData' not in content:
    content = "import { fetchRawData, fetchWorkspaces, saveWorkspace, loadWorkspace, deleteWorkspace } from './api.js';\n" + content

# Replace fetchRealData body
old_fetchReal = '''        if (window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[ticker]) {
            // It's a virtual block! Use in-memory data
            dailyData = window.VIRTUAL_BLOCKS[ticker];
        } else {
            // Real fetch
            const response = await fetch(`/api/data?ticker=${ticker}`);
            if (!response.ok) throw new Error('Network response was not ok');
            const text = await response.text();
            
            const lines = text.trim().split('\\n');
            for (let i = 1; i < lines.length; i++) {
                if (!lines[i]) continue;
                const cols = lines[i].split(',');
                const close = parseFloat(cols[5]) || parseFloat(cols[4]);
                dailyData.push({
                    time: cols[0],
                    open: parseFloat(cols[1]),
                    high: parseFloat(cols[2]),
                    low: parseFloat(cols[3]),
                    close: close,
                    value: close
                });
            }
        }'''

new_fetchReal = '''        if (window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[ticker]) {
            // It's a virtual block! Use in-memory data
            dailyData = window.VIRTUAL_BLOCKS[ticker];
        } else {
            // Real fetch via api.js
            dailyData = await fetchRawData(ticker);
        }'''

content = content.replace(old_fetchReal, new_fetchReal)

# Replace extractProfileBlocks fetch body
old_extractFetch = '''            const response = await fetch(`/api/data?ticker=${symbol}`);
            if (!response.ok) throw new Error('Network error');
            const text = await response.text();
            
            const lines = text.trim().split('\\n');
            const dailyData = [];
            for (let i = 1; i < lines.length; i++) {
                if (!lines[i]) continue;
                const cols = lines[i].split(',');
                const close = parseFloat(cols[5]) || parseFloat(cols[4]);
                dailyData.push({
                    time: cols[0],
                    open: parseFloat(cols[1]),
                    high: parseFloat(cols[2]),
                    low: parseFloat(cols[3]),
                    close: close,
                    value: close
                });
            }'''

new_extractFetch = '''            const dailyData = await fetchRawData(symbol);'''
content = content.replace(old_extractFetch, new_extractFetch)

# Function to safely replace Workspace API calls
# 1. initWorkspaceUI (fetching list)
old_ws_list = '''        try {
            const res = await fetch('/api/workspaces');
            if (res.ok) {
                const workspaces = await res.json();'''
new_ws_list = '''        try {
            const workspaces = await fetchWorkspaces();
            if (workspaces) {'''
content = content.replace(old_ws_list, new_ws_list)

old_ws_list2 = '''            const res = await fetch('/api/workspaces');
            if (res.ok) {
                const workspaces = await res.json();'''
new_ws_list2 = '''            const workspaces = await fetchWorkspaces();
            if (workspaces) {'''
content = content.replace(old_ws_list2, new_ws_list2)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated app_v2.js to use api.js')
