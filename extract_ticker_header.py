import sys
import io

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('header class="ticker-header"')
if start != -1:
    end = text.find('</header>', start)
    print(text[start:end+9])
