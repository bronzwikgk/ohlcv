import os

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

html = '''
        <article id="profiles-container" style="display:none; padding: 20px; color: var(--text-main); height: calc(100vh - 40px); overflow-y: auto;">
            <div style="display:flex; align-items:center; gap:8px; margin-bottom:16px;">
                <span style="font-size:24px;">🧬</span>
                <h2 style="margin:0;">Profile Studio</h2>
            </div>
            
            <div style="background: var(--bg-surface); padding: 16px; border-radius: 8px; margin-bottom: 20px; border: 1px solid var(--border-color);">
                <div style="display: flex; gap: 20px; align-items: flex-end; flex-wrap: wrap;">
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">History (Days)</label>
                        <input type="number" id="profile-history" class="inspector-input" style="width: 80px;" value="252">
                    </div>
                    
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Block Size (Days)</label>
                        <input type="number" id="profile-block-size" class="inspector-input" style="width: 80px;" value="42">
                    </div>
                    
                    <button id="btn-extract-blocks" class="drawer-btn" style="background:var(--accent); color:#fff; border:none; padding:8px 16px;" onclick="window.extractProfileBlocks()">Extract Blocks</button>
                </div>
            </div>
            
            <div id="profile-progress" style="display:none; margin-bottom:20px; font-size:12px; color:var(--text-muted);">Processing...</div>
            
            <article id="profile-chart-container" class="workspace-grid">
                <!-- VIRTUAL BLOCKS RENDER HERE USING MAIN CHART LOGIC -->
            </article>
        </article>
'''

if 'id="profiles-container"' not in content:
    content = content.replace('</main>', html + '\n    </main>')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Injected profiles-container HTML')
