import re
import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Prepend the Settings Panel in renderCharts for Profiles Mode
settings_html = '''
    let html = '';
    
    if (window.CURRENT_APP_MODE === 'profiles') {
        const saved = sessionStorage.getItem('PROFILE_STATE');
        let hist = 252, blk = 42, minb = 1, maxb = 10;
        if (saved) {
            try {
                const s = JSON.parse(saved);
                if (s.historyDays) hist = s.historyDays;
                if (s.blockSize) blk = s.blockSize;
                if (s.minBlocks) minb = s.minBlocks;
                if (s.maxBlocks) maxb = s.maxBlocks;
            } catch(e) {}
        }
        
        html += `
        <ul class="stock-card">
            <details open>
                <summary class="stock-header">
                    <span class="stock-title">Profile Extraction Settings</span>
                </summary>
                <li class="chart-panel deriv-panel" style="padding: 16px;">
                    <div style="display: flex; gap: 20px; align-items: flex-end; flex-wrap: wrap;">
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Period (Days)</label>
                            <input type="number" id="profile-history" class="inspector-input" style="width: 80px;" value="${hist}">
                        </div>
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Block Duration (Days)</label>
                            <input type="number" id="profile-block-size" class="inspector-input" style="width: 80px;" value="${blk}">
                        </div>
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Min Blocks</label>
                            <input type="number" id="profile-min-blocks" class="inspector-input" style="width: 80px;" value="${minb}">
                        </div>
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Max Blocks</label>
                            <input type="number" id="profile-max-blocks" class="inspector-input" style="width: 80px;" value="${maxb}">
                        </div>
                        <button class="drawer-btn" style="background:var(--accent); color:#fff; border:none; padding:8px 16px; cursor:pointer; border-radius:4px;" onclick="window.extractProfileBlocks()">Generate Blocks</button>
                    </div>
                </li>
            </details>
        </ul>
        `;
    }
    
    state.stocks.forEach(stockSymbol => {'''

if 'Profile Extraction Settings' not in content:
    content = content.replace("let html = '';\n    state.stocks.forEach(stockSymbol => {", settings_html)

# Fix the dummy state in switchAppMode
# The user wants small caps selected. But they didn't generate blocks yet. If they want them to show UP, we need VALID panels.
switch_old = '''const smallCaps = ['DIXON', 'KPITTECH', 'POLYCAB'];
            const mockState = {
                stocks: smallCaps,
                timeframes: { 'DIXON': 'daily', 'KPITTECH': 'daily', 'POLYCAB': 'daily' },
                lookbacks: { 'DIXON': {}, 'KPITTECH': {}, 'POLYCAB': {} },
                plots: { 'DIXON': 'line', 'KPITTECH': 'line', 'POLYCAB': 'line' },
                overlays: { 'DIXON': { 'price': [] }, 'KPITTECH': { 'price': [] }, 'POLYCAB': { 'price': [] } },
                markers: {},
                panels: [
                    { instanceId: 'profile_log_price', derivId: 'log_price' },
                    { instanceId: 'profile_roc', derivId: 'roc_log' },
                    { instanceId: 'profile_roc_std', derivId: 'roc_std' },
                    { instanceId: 'profile_roc_stderr', derivId: 'roc_stderr' }
                ]
            };
            renderCharts(mockState);'''

switch_new = '''const smallCaps = ['DIXON', 'KPITTECH', 'POLYCAB'];
            const mockState = {
                stocks: smallCaps,
                timeframes: { 'DIXON': 'daily', 'KPITTECH': 'daily', 'POLYCAB': 'daily' },
                lookbacks: { 'DIXON': {}, 'KPITTECH': {}, 'POLYCAB': {} },
                plots: { 'DIXON': 'line', 'KPITTECH': 'line', 'POLYCAB': 'line' },
                overlays: { 'DIXON': { 'price': [] }, 'KPITTECH': { 'price': [] }, 'POLYCAB': { 'price': [] } },
                markers: {},
                panels: [
                    { instanceId: 'profile_direction', derivId: 'profile_direction' },
                    { instanceId: 'profile_amplitude', derivId: 'profile_amplitude' },
                    { instanceId: 'profile_rhythm', derivId: 'profile_rhythm' },
                    { instanceId: 'profile_regularity', derivId: 'profile_regularity' }
                ]
            };
            renderCharts(mockState);'''

content = content.replace(switch_old, switch_new)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Fixed panels in app_v2.js')
