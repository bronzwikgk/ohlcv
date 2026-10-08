import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

profile_js = '''
// --- PROFILE STUDIO V2 ---
function initProfileUI() {
    const mainContainer = document.getElementById('main-chart-container');
    const profileContainer = document.getElementById('profile-chart-container');
    
    if (mainContainer) mainContainer.style.display = 'none';
    if (profileContainer) profileContainer.style.display = 'block';
}

async function extractProfileBlocks() {
    const historyDays = parseInt(document.getElementById('profile-history').value);
    const blockSize = parseInt(document.getElementById('profile-block-size').value);
    
    const checkedBoxes = Array.from(document.querySelectorAll('#dropdown-tickers input:checked')).map(el => el.value);
    const symbols = checkedBoxes.length > 0 ? checkedBoxes : ['DIXON', 'KPITTECH', 'POLYCAB', 'TRENT', 'ASTRAL'];
    
    const progress = document.getElementById('profile-progress');
    progress.style.display = 'block';
    
    window.VIRTUAL_BLOCKS = {};
    const virtualTickers = [];
    
    let processed = 0;
    
    for (const symbol of symbols) {
        try {
            // Force fetch real data, avoiding the virtual block check by temporarily clearing VIRTUAL_BLOCKS
            // Actually, we don't need to clear, because `symbol` won't be in VIRTUAL_BLOCKS yet!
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
            
            // Create blocks
            for (let i = 0; i <= recentData.length - blockSize; i += blockSize) {
                const block = recentData.slice(i, i + blockSize);
                const blockId = `${symbol}_BLK_${i / blockSize + 1}`;
                
                window.VIRTUAL_BLOCKS[blockId] = block;
                virtualTickers.push(blockId);
            }
            
        } catch (e) {
            console.error(`Error fetching ${symbol}`, e);
        }
        
        processed++;
        progress.textContent = `Processing ${processed}/${symbols.length} stocks... extracted ${virtualTickers.length} blocks.`;
    }
    
    progress.style.display = 'none';
    
    // Create a mock state for rendering
    const profileState = {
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
    
    await renderCharts(profileState, 'profile-chart-container');
}

window.extractProfileBlocks = extractProfileBlocks;
'''

if 'function initProfileUI()' not in content:
    content = content.replace('// --- BACKTEST', profile_js + '\n// --- BACKTEST')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Injected profile logic v2')
