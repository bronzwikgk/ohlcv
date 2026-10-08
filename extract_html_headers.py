import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    text = f.read()

match = re.search(r'<header class="ticker-header"[\s\S]*?</header>', text)
if match:
    print('--- TICKER HEADER ---')
    print(match.group(0))

match2 = re.search(r'<header class="panel-header"[\s\S]*?</header>', text)
if match2:
    print('\n--- PANEL HEADER ---')
    print(match2.group(0))
