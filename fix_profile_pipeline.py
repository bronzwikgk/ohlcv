import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update extractProfileBlocks to store full context and time boundaries
old_extract_loop = '''            const recentData = dailyData.slice(-historyDays);
            let symbolBlocks = 0;
            for (let i = recentData.length; i >= blockSize && totalBlocks < maxBlocks; i -= blockSize) {
                const block = recentData.slice(i - blockSize, i);
                symbolBlocks++;
                totalBlocks++;
                const blockId = `${symbol}_BLK_${symbolBlocks}`;
                window.VIRTUAL_BLOCKS[blockId] = block;
                virtualTickers.push(blockId);
            }'''

new_extract_loop = '''            const historyStart = Math.max(0, dailyData.length - historyDays);
            const recentData = dailyData.slice(historyStart);
            let symbolBlocks = 0;
            
            for (let i = recentData.length; i >= blockSize && totalBlocks < maxBlocks; i -= blockSize) {
                const blockSlice = recentData.slice(i - blockSize, i);
                if (blockSlice.length === 0) continue;
                
                symbolBlocks++;
                totalBlocks++;
                const blockId = `${symbol}_BLK_${symbolBlocks}`;
                
                window.VIRTUAL_BLOCKS[blockId] = {
                    symbol: symbol,
                    fullData: dailyData,
                    startTime: blockSlice[0].time,
                    endTime: blockSlice[blockSlice.length - 1].time
                };
                virtualTickers.push(blockId);
            }'''

content = content.replace(old_extract_loop, new_extract_loop)

# 2. Update fetchRealData to process full context, then slice
old_fetch_real = '''        if (window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[ticker]) {
            // It's a virtual block! Use in-memory data
            dailyData = window.VIRTUAL_BLOCKS[ticker];
        } else {
            // Real fetch via api.js
            dailyData = await fetchRawData(ticker);
        }

        let aggregatedData = dailyData;
        if (timeframe === 'weekly') {
            aggregatedData = aggregateOHLC(dailyData, getWeekStart);
        } else if (timeframe === 'monthly') {
            aggregatedData = aggregateOHLC(dailyData, getMonthStart);
        }

        const derivData = computeDerivatives(aggregatedData, state, ticker);
        
        return { data: aggregatedData, derivData };'''

new_fetch_real = '''        let vBlock = null;
        if (window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[ticker]) {
            vBlock = window.VIRTUAL_BLOCKS[ticker];
            dailyData = vBlock.fullData; // Use FULL history for accurate math
        } else {
            dailyData = await fetchRawData(ticker);
        }

        let aggregatedData = dailyData;
        if (timeframe === 'weekly') {
            aggregatedData = aggregateOHLC(dailyData, getWeekStart);
        } else if (timeframe === 'monthly') {
            aggregatedData = aggregateOHLC(dailyData, getMonthStart);
        }

        // Compute derivatives on the FULL dataset
        const derivData = computeDerivatives(aggregatedData, state, ticker);
        
        if (vBlock) {
            // Slice the data down to the virtual block window AFTER math is done
            aggregatedData = aggregatedData.filter(d => d.time >= vBlock.startTime && d.time <= vBlock.endTime);
            
            for (let key in derivData) {
                if (Array.isArray(derivData[key])) {
                    derivData[key] = derivData[key].filter(d => d.time >= vBlock.startTime && d.time <= vBlock.endTime);
                }
            }
        }
        
        return { data: aggregatedData, derivData };'''

content = content.replace(old_fetch_real, new_fetch_real)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Fixed Virtual Block Lookback Pipeline')
