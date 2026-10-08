import re

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    text = f.read()

# Replace everything from `<article id="profiles-container"` to `</main>` with the clean version
start_marker = '<article id="profiles-container"'
end_marker = '</main>'

start_idx = text.find(start_marker)
end_idx = text.find(end_marker, start_idx)

if start_idx != -1 and end_idx != -1:
    clean_html = '<article id="profiles-container" class="workspace-grid" style="display:none;"></article>\n    </main>'
    text = text[:start_idx] + clean_html + text[end_idx + len(end_marker):]
    
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(text)
    print('Cleaned up index.html perfectly')
else:
    print('Markers not found')
