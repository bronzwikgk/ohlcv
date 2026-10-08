import re

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

new_html = '''<div id="profiles-container" style="display:none; padding:16px; overflow-y:auto; height:100%; display:flex; flex-direction:column; gap:16px;">
            <ul class="stock-card" style="margin:0;">
                <details open>
                    <summary class="stock-header">
                        <span class="stock-title">Profile Settings</span>
                    </summary>
                    <li class="chart-panel deriv-panel" style="padding: 16px; border-top: 1px solid var(--border-color);">
                        <div style="display: flex; gap: 20px; align-items: flex-end; flex-wrap: wrap;">
                            <div>
                                <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Period (Days)</label>
                                <input type="number" id="profile-history" class="inspector-input" style="width: 80px;" value="252">
                            </div>
                            <div>
                                <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Block Duration (Days)</label>
                                <input type="number" id="profile-block-size" class="inspector-input" style="width: 80px;" value="42">
                            </div>
                            <div>
                                <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Min Blocks</label>
                                <input type="number" id="profile-min-blocks" class="inspector-input" style="width: 80px;" value="1">
                            </div>
                            <div>
                                <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Max Blocks</label>
                                <input type="number" id="profile-max-blocks" class="inspector-input" style="width: 80px;" value="10">
                            </div>
                            <button class="drawer-btn" style="background:var(--accent); color:#fff; border:none; padding:8px 16px; cursor:pointer; border-radius:4px;" onclick="window.extractProfileBlocks()">Generate Blocks</button>
                        </div>
                    </li>
                </details>
            </ul>
            <article id="profile-chart-container" class="workspace-grid" style="flex:1; overflow-y:auto; margin:0; padding:0;"></article>
        </div>'''

content = re.sub(r'<article id="profiles-container"[\s\S]*?</article>', new_html, content)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated profiles-container in index.html')
