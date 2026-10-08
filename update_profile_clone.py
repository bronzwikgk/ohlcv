import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Update renderCharts to select target container
render_target_old = "const mainContainer = document.getElementById('main-chart-container');"
render_target_new = '''const containerId = window.CURRENT_APP_MODE === 'profiles' ? 'profile-chart-container' : 'main-chart-container';
    const mainContainer = document.getElementById(containerId);
    if (!mainContainer) return; // Prevent errors if container is missing'''
if "window.CURRENT_APP_MODE === 'profiles'" not in content:
    content = content.replace(render_target_old, render_target_new)

# Update switchAppMode
switch_old = '''function switchAppMode(mode) {
    document.querySelectorAll('.mode-toggle button').forEach(b => b.classList.remove('active'));
    document.querySelector(`.mode-toggle button[data-mode="${mode}"]`).classList.add('active');
    
    document.getElementById('main-chart-container').style.display = mode === 'charting' ? 'grid' : 'none';
    if (document.getElementById('screener-container')) document.getElementById('screener-container').style.display = mode === 'screener' ? 'block' : 'none';
    
    if (mode === 'screener' && document.getElementById('screener-deriv').children.length === 0) {
        initScreenerUI();
    }
}'''

switch_new = '''function switchAppMode(mode) {
    window.CURRENT_APP_MODE = mode; // Store mode globally for renderCharts
    document.querySelectorAll('.mode-toggle button').forEach(b => b.classList.remove('active'));
    document.querySelector(`.mode-toggle button[data-mode="${mode}"]`).classList.add('active');
    
    document.getElementById('main-chart-container').style.display = mode === 'charting' ? 'grid' : 'none';
    
    const screenerContainer = document.getElementById('screener-container');
    if (screenerContainer) screenerContainer.style.display = mode === 'screener' ? 'block' : 'none';
    
    const profileContainer = document.getElementById('profiles-container');
    if (profileContainer) profileContainer.style.display = mode === 'profiles' ? 'block' : 'none';
    
    if (mode === 'screener' && document.getElementById('screener-deriv').children.length === 0) {
        initScreenerUI();
    }
    
    if (mode === 'profiles') {
        // Load a mock state with small cap stocks when opening Profile Studio
        const smallCaps = ['DIXON', 'KPITTECH', 'POLYCAB'];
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
        renderCharts(mockState);
    }
}'''

content = content.replace(switch_old, switch_new)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated switchAppMode to render small caps clone')
