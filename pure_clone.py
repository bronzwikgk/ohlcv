import re

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace the profiles container with a pure clone
pure_clone = '<article id="profiles-container" class="workspace-grid" style="display:none;"></article>'
content = re.sub(r'<article id="profiles-container"[\s\S]*?</article>', pure_clone, content)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Replaced profiles-container with an exact pure clone of main-chart-container')
