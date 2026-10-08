import re

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

content = re.sub(r'<article id="profiles-container"[\s\S]*?</article>', '', content)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Removed profiles-container from index.html')
