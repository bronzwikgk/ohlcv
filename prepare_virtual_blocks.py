import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Step 1: Modify fetchRealData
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

fetch_replacement = '''window.VIRTUAL_BLOCKS = {}; // Store virtual block data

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

# Replace fetch block logic exactly
content = content.replace(fetch_original, fetch_replacement)

# Step 2: Modify renderCharts to take containerId
content = content.replace('async function renderCharts(state) {', 'async function renderCharts(state, containerId = "main-chart-container") {')
content = content.replace("const mainContainer = document.getElementById('main-chart-container');", "const mainContainer = document.getElementById(containerId);")

# Step 3: Modify Stock Name Resolution in renderCharts
stock_name_original = "const stockName = TICKERS.find(t => t.symbol === stockSymbol)?.name || stockSymbol;"
stock_name_replacement = '''let stockName = TICKERS.find(t => t.symbol === stockSymbol)?.name || stockSymbol;
        if (window.VIRTUAL_BLOCKS && window.VIRTUAL_BLOCKS[stockSymbol]) {
            stockName = stockSymbol.replace('_BLK_', ' Block ');
        }'''
content = content.replace(stock_name_original, stock_name_replacement)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Updated fetchRealData and renderCharts for virtual blocks')
