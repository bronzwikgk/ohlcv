import re

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Completely remove whatever profiles-container exists right now
content = re.sub(r'<article id="profiles-container"[\s\S]*?</article>', '', content)

# Create a clean clone of the charting page
html = '''
        <article id="profiles-container" class="workspace-grid" style="display:none; padding: 20px;">
            <div style="display:flex; align-items:center; gap:8px; margin-bottom:16px; color: var(--text-main);">
                <span style="font-size:24px;">🧬</span>
                <h2 style="margin:0;">Profile Studio</h2>
            </div>
            
            <!-- Exact clone of main-chart-container -->
            <div id="profile-chart-container" class="workspace-grid">
                <!-- Will be populated by JS later -->
            </div>
        </article>
'''

content = content.replace('</main>', html + '\n    </main>')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Replaced profiles-container with a barebones clone of the charting layout')
