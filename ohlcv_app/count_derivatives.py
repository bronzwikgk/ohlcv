import re

file_path = 'E:/github/ohlcv/ohlcv_app/data_list/derivatives.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

ids = re.findall(r'id:\s*[\'\"]([^\'\"]+)[\'\"]', content)
names = re.findall(r'name:\s*[\'\"]([^\'\"]+)[\'\"]', content)

for i, n in zip(ids, names):
    print(f'- {n} ({i})')

print(f'\nTotal: {len(ids)}')
