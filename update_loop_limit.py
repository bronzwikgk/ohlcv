import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

old_loop = '''    window.VIRTUAL_BLOCKS = {};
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
    }'''

new_loop = '''    window.VIRTUAL_BLOCKS = {};
    const virtualTickers = [];
    let totalBlocks = 0;
    
    for (const symbol of symbols) {
        try {
            if (totalBlocks >= maxBlocks) break; // Global block limit
            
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
            let symbolBlocks = 0;
            for (let i = recentData.length; i >= blockSize && totalBlocks < maxBlocks; i -= blockSize) {
                const block = recentData.slice(i - blockSize, i);
                symbolBlocks++;
                totalBlocks++;
                const blockId = `${symbol}_BLK_${symbolBlocks}`;
                window.VIRTUAL_BLOCKS[blockId] = block;
                virtualTickers.push(blockId);
            }
        } catch (e) {
            console.error(`Error fetching ${symbol}`, e);
        }
    }'''

content = content.replace(old_loop, new_loop)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated loop limits')
