import re
import os

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

profile_studio_html = '''
        <article id="profiles-container" style="display:none; padding: 20px; color: var(--text-main); height: calc(100vh - 40px); overflow-y: auto;">
            <h2>🧬 Profile Studio</h2>
            
            <div style="background: var(--bg-surface); padding: 16px; border-radius: 8px; margin-bottom: 20px; border: 1px solid var(--border-color);">
                <div style="display: flex; gap: 12px; align-items: flex-end; flex-wrap: wrap;">
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Stocks (Comma separated)</label>
                        <input type="text" id="profile-stocks" class="inspector-input" style="width: 250px;" value="DIXON,KPITTECH,POLYCAB,TRENT,ASTRAL">
                    </div>
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">History (Days)</label>
                        <input type="number" id="profile-history" class="inspector-input" style="width: 80px;" value="252">
                    </div>
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Block Size (Days)</label>
                        <input type="number" id="profile-block-size" class="inspector-input" style="width: 80px;" value="42">
                    </div>
                    
                    <button id="btn-run-profiles" class="drawer-btn" style="width:120px; background:var(--accent); color:#fff; border:none; padding:8px;">Extract Blocks</button>
                </div>
            </div>
            
            <div id="profile-progress" style="display:none; margin-bottom:20px; font-size:12px; color:var(--text-muted);">Extracting and rendering blocks...</div>
            
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                <h3 style="margin:0;">Extracted Blocks (<span id="profile-results-count">0</span>)</h3>
            </div>
            
            <div id="profile-gallery" style="display: flex; flex-direction: column; gap: 20px;">
                <!-- Filled via JS -->
            </div>
        </article>
'''

if 'id="profiles-container"' not in content:
    content = content.replace('</main>', profile_studio_html + '\n    </main>')
    content = content.replace('<button data-mode="screener">🔍 Screener</button>', '<button data-mode="screener">🔍 Screener</button>\n                    <button data-mode="profiles">🧬 Profiles</button>')
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("index.html updated with Profile Studio.")
else:
    print("Profile Studio HTML already exists.")
