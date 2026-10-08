import re

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# The wrapper currently in index.html is <div id="profiles-container" ... > ... </div>
# Let's completely remove it.
new_clone = '<article id="profiles-container" class="workspace-grid" style="display:none;"></article>'
content = re.sub(r'<div id="profiles-container"[\s\S]*?</div>', new_clone, content)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Replaced rogue div profiles-container with pure article clone')
