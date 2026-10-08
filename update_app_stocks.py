import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace: const stocksInput = document.getElementById('profile-stocks').value;
# With: const symbols = state.stocks.length > 0 ? state.stocks : ["DIXON", "KPITTECH", "POLYCAB", "TRENT", "ASTRAL"];
content = content.replace("const stocksInput = document.getElementById('profile-stocks').value;", "")
content = content.replace("const symbols = stocksInput.split(',').map(s => s.trim()).filter(s => s);", "const symbols = state.stocks.length > 0 ? state.stocks : ['DIXON', 'KPITTECH', 'POLYCAB', 'TRENT', 'ASTRAL'];")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('app_v2.js updated to use state.stocks')
