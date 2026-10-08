import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update timeScale to zoom to edges in Profile Mode
old_timeScale = "timeScale: { borderColor: '#b0b0b0' },"
new_timeScale = "timeScale: { borderColor: '#b0b0b0', fixLeftEdge: window.CURRENT_APP_MODE === 'profiles', fixRightEdge: window.CURRENT_APP_MODE === 'profiles', rightOffset: window.CURRENT_APP_MODE === 'profiles' ? 0 : 12 },"
content = content.replace(old_timeScale, new_timeScale)

# 2. Update blocks to be collapsed initially in Profile Mode
old_details = '''        <ul class="stock-card">
            <details open>'''
new_details = '''        <ul class="stock-card">
            <details ${window.CURRENT_APP_MODE === 'profiles' ? '' : 'open'}>'''
content = content.replace(old_details, new_details)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated timeScale and collapsed state')
