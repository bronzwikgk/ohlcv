import re
import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Restore fetchRealData virtual block logic
fetch_original = '''async function fetchRealData(ticker, timeframe, lookbacks = {}, state = null) {
    try {
        const response = await fetch(`/api/data?ticker=${ticker}`);
        if (!response.ok) throw new Error('Network response was not ok');
        const text = await response.text();
        
        const lines = text.trim().split('\\n');
        const headers = lines[0].split(',');
        const dailyData = [];

        for (let i = 1; i < lines.length; i++) {
            if (!lines[i]) continue;
            const cols = lines[i].split(',');
            const timeStr = cols[0];
            const open = parseFloat(cols[1]);
            const high = parseFloat(cols[2]);
            const low = parseFloat(cols[3]);
            // Use Adj Close (cols[5]) for all internal math and plotting
            const close = parseFloat(cols[5]) || parseFloat(cols[4]);
            
            dailyData.push({
                time: timeStr,
                open: open,
                high: high,
                low: low,
                close: close,
                value: close // for line chart fallback
            });
        }'''

fetch_replacement = '''window.VIRTUAL_BLOCKS = window.VIRTUAL_BLOCKS || {}; // Store virtual block data

async function fetchRealData(ticker, timeframe, lookbacks = {}, state = null) {
    try {
        let dailyData = [];
        
        if (window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[ticker]) {
            // It's a virtual block! Use in-memory data
            dailyData = window.VIRTUAL_BLOCKS[ticker];
        } else {
            // Real fetch
            const response = await fetch(`/api/data?ticker=${ticker}`);
            if (!response.ok) throw new Error('Network response was not ok');
            const text = await response.text();
            
            const lines = text.trim().split('\\n');
            for (let i = 1; i < lines.length; i++) {
                if (!lines[i]) continue;
                const cols = lines[i].split(',');
                const close = parseFloat(cols[5]) || parseFloat(cols[4]);
                dailyData.push({
                    time: cols[0],
                    open: parseFloat(cols[1]),
                    high: parseFloat(cols[2]),
                    low: parseFloat(cols[3]),
                    close: close,
                    value: close
                });
            }
        }'''

if 'window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[ticker]' not in content:
    content = content.replace(fetch_original, fetch_replacement)

# 2. Add containerId parameter to renderCharts and fix display logic
render_target_old = "const mainContainer = document.getElementById('main-chart-container');"
render_target_new = "const mainContainer = document.getElementById(window.CURRENT_APP_MODE === 'profiles' ? 'profile-chart-container' : 'main-chart-container');\n    if (!mainContainer) return;"
if "window.CURRENT_APP_MODE === 'profiles'" not in content.split('async function renderCharts(state) {')[1][:200]:
    content = content.replace(render_target_old, render_target_new)

# 3. Add _BLK_ replacement
stock_name_original = "const stockName = TICKERS.find(t => t.symbol === stockSymbol)?.name || stockSymbol;"
stock_name_replacement = '''let stockName = TICKERS.find(t => t.symbol === stockSymbol)?.name || stockSymbol;
        if (window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[stockSymbol]) {
            stockName = stockSymbol.replace('_BLK_', ' Block ');
        }'''
if "stockSymbol.replace('_BLK_', ' Block ');" not in content:
    content = content.replace(stock_name_original, stock_name_replacement)

# 4. Modify switchAppMode
switch_old = '''        } else if (mode === 'profiles') {
            const profileContainer = document.getElementById('profiles-container');
            if (profileContainer) profileContainer.style.display = mode === 'profiles' ? 'grid' : 'none';
            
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
        }'''

switch_new = '''        } else if (mode === 'profiles') {
            const profileContainer = document.getElementById('profiles-container');
            if (profileContainer) profileContainer.style.display = mode === 'profiles' ? 'flex' : 'none';
            
            // Try to load saved state
            const saved = sessionStorage.getItem('PROFILE_STATE');
            if (saved) {
                try {
                    const profileState = JSON.parse(saved);
                    document.getElementById('profile-history').value = profileState.historyDays || 252;
                    document.getElementById('profile-block-size').value = profileState.blockSize || 42;
                    document.getElementById('profile-min-blocks').value = profileState.minBlocks || 1;
                    document.getElementById('profile-max-blocks').value = profileState.maxBlocks || 10;
                    
                    if (profileState.stocks && profileState.stocks.length > 0) {
                        renderCharts(profileState);
                    }
                } catch(e) {}
            }
        }'''
content = content.replace(switch_old, switch_new)

# 5. Inject extractProfileBlocks
extract_logic = '''
// --- PROFILE STUDIO BLOCK EXTRACTION ---
async function extractProfileBlocks() {
    const historyDays = parseInt(document.getElementById('profile-history').value) || 252;
    const blockSize = parseInt(document.getElementById('profile-block-size').value) || 42;
    const minBlocks = parseInt(document.getElementById('profile-min-blocks').value) || 1;
    const maxBlocks = parseInt(document.getElementById('profile-max-blocks').value) || 10;
    
    // Get currently selected stocks from main view OR use defaults if none
    const checkedBoxes = Array.from(document.querySelectorAll('#dropdown-tickers input:checked')).map(el => el.value);
    const symbols = checkedBoxes.length > 0 ? checkedBoxes : ['DIXON', 'KPITTECH', 'POLYCAB'];
    
    window.VIRTUAL_BLOCKS = {};
    const virtualTickers = [];
    
    for (const symbol of symbols) {
        try {
            const response = await fetch(`/api/data?ticker=${symbol}`);
            if (!response.ok) throw new Error('Network error');
            const text = await response.text();
            
            const lines = text.trim().split('\\n');
            const dailyData = [];
            for (let i = 1; i < lines.length; i++) {
                if (!lines[i]) continue;
                const cols = lines[i].split(',');
                const close = parseFloat(cols[5]) || parseFloat(cols[4]);
                dailyData.push({
                    time: cols[0],
                    open: parseFloat(cols[1]),
                    high: parseFloat(cols[2]),
                    low: parseFloat(cols[3]),
                    close: close,
                    value: close
                });
            }
            
            const recentData = dailyData.slice(-historyDays);
            let numBlocks = 0;
            // Create blocks starting from the end, moving backwards
            for (let i = recentData.length; i >= blockSize && numBlocks < maxBlocks; i -= blockSize) {
                const block = recentData.slice(i - blockSize, i);
                numBlocks++;
                const blockId = `${symbol}_BLK_${numBlocks}`;
                window.VIRTUAL_BLOCKS[blockId] = block;
                virtualTickers.push(blockId);
            }
        } catch (e) {
            console.error(`Error fetching ${symbol}`, e);
        }
    }
    
    const profileState = {
        historyDays: historyDays,
        blockSize: blockSize,
        minBlocks: minBlocks,
        maxBlocks: maxBlocks,
        stocks: virtualTickers,
        timeframes: {},
        lookbacks: {},
        plots: {},
        overlays: {},
        markers: {},
        panels: [
            { instanceId: 'profile_log_price', derivId: 'log_price' },
            { instanceId: 'profile_roc', derivId: 'roc_log' },
            { instanceId: 'profile_roc_std', derivId: 'roc_std' },
            { instanceId: 'profile_roc_stderr', derivId: 'roc_stderr' }
        ]
    };
    
    virtualTickers.forEach(v => {
        profileState.timeframes[v] = 'daily';
        profileState.plots[v] = 'line';
        profileState.lookbacks[v] = {
            'profile_log_price': [0],
            'profile_roc': [0],
            'profile_roc_std': [5],
            'profile_roc_stderr': [5]
        };
    });
    
    sessionStorage.setItem('PROFILE_STATE', JSON.stringify(profileState));
    await renderCharts(profileState);
}

window.extractProfileBlocks = extractProfileBlocks;
'''

if 'function extractProfileBlocks()' not in content:
    content = content.replace('// --- BACKTEST', extract_logic + '\n// --- BACKTEST')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated app_v2.js with robust Profile Builder block rendering')
