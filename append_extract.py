import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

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
            { instanceId: 'profile_direction', derivId: 'profile_direction' },
            { instanceId: 'profile_amplitude', derivId: 'profile_amplitude' },
            { instanceId: 'profile_rhythm', derivId: 'profile_rhythm' },
            { instanceId: 'profile_regularity', derivId: 'profile_regularity' }
        ]
    };
    
    virtualTickers.forEach(v => {
        profileState.timeframes[v] = 'daily';
        profileState.plots[v] = 'line';
        profileState.lookbacks[v] = {
            'profile_direction': [20],
            'profile_amplitude': [20],
            'profile_rhythm': [20],
            'profile_regularity': [20]
        };
    });
    
    sessionStorage.setItem('PROFILE_STATE', JSON.stringify(profileState));
    await renderCharts(profileState);
}

window.extractProfileBlocks = extractProfileBlocks;
'''

if 'window.extractProfileBlocks' not in content:
    content += extract_logic

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Appended extractProfileBlocks to app_v2.js')
