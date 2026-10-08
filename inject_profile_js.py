import re
import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

profile_js = '''
// --- PROFILE STUDIO LOGIC ---
let profileCharts = [];

function initProfileUI() {
    const btn = document.getElementById('btn-run-profiles');
    if (btn) btn.addEventListener('click', extractProfileBlocks);
}

// Add to switchAppMode
const originalSwitchAppMode = switchAppMode;
switchAppMode = function(mode) {
    document.querySelectorAll('.mode-toggle button').forEach(b => b.classList.remove('active'));
    const btn = document.querySelector(`.mode-toggle button[data-mode="${mode}"]`);
    if(btn) btn.classList.add('active');
    
    document.getElementById('main-chart-container').style.display = mode === 'charting' ? 'grid' : 'none';
    if (document.getElementById('screener-container')) document.getElementById('screener-container').style.display = mode === 'screener' ? 'block' : 'none';
    if (document.getElementById('profiles-container')) document.getElementById('profiles-container').style.display = mode === 'profiles' ? 'block' : 'none';
    
    if (mode === 'profiles') {
        initProfileUI();
    } else if (mode === 'screener' && document.getElementById('screener-deriv').children.length === 0) {
        initScreenerUI();
    }
};

async function extractProfileBlocks() {
    const stocksInput = document.getElementById('profile-stocks').value;
    const historyDays = parseInt(document.getElementById('profile-history').value);
    const blockSize = parseInt(document.getElementById('profile-block-size').value);
    const symbols = stocksInput.split(',').map(s => s.trim()).filter(s => s);
    
    const progress = document.getElementById('profile-progress');
    const gallery = document.getElementById('profile-gallery');
    
    progress.style.display = 'block';
    
    // Clear old charts to free memory
    profileCharts.forEach(c => c.remove());
    profileCharts = [];
    gallery.innerHTML = '';
    
    let blocksFound = 0;
    
    for (const sym of symbols) {
        try {
            const res = await fetch(`/api/data?ticker=${sym}`);
            if (!res.ok) continue;
            const text = await res.text();
            
            const lines = text.trim().split('\\n');
            const headers = lines[0].split(',');
            const dateIdx = headers.findIndex(h => h.toLowerCase().trim() === 'time' || h.toLowerCase().trim() === 'date');
            const closeIdx = headers.findIndex(h => h.toLowerCase().trim() === 'close');
            const highIdx = headers.findIndex(h => h.toLowerCase().trim() === 'high');
            const lowIdx = headers.findIndex(h => h.toLowerCase().trim() === 'low');
            
            let data = [];
            for (let i = 1; i < lines.length; i++) {
                if(!lines[i].trim()) continue;
                const cols = lines[i].split(',');
                data.push({
                    time: cols[dateIdx],
                    close: parseFloat(cols[closeIdx]),
                    high: parseFloat(cols[highIdx]),
                    low: parseFloat(cols[lowIdx])
                });
            }
            
            // Slice history
            if (data.length > historyDays) data = data.slice(data.length - historyDays);
            
            // Chop into blocks
            const numBlocks = Math.floor(data.length / blockSize);
            for (let b = 0; b < numBlocks; b++) {
                const blockData = data.slice(b * blockSize, (b + 1) * blockSize);
                blocksFound++;
                renderProfileBlock(sym, blockData, blocksFound);
            }
        } catch (err) {
            console.error('Error fetching ' + sym, err);
        }
    }
    
    document.getElementById('profile-results-count').textContent = blocksFound;
    progress.style.display = 'none';
}

function renderProfileBlock(symbol, blockData, index) {
    const gallery = document.getElementById('profile-gallery');
    
    // Math
    const logPriceSeries = [];
    const rocSeries = [];
    const stdSeries = [];
    const stderrSeries = [];
    const rocWindow = 5;
    const rocValues = [];
    
    let highest = -Infinity;
    let lowest = Infinity;
    let reversals = 0;
    
    for (let i = 0; i < blockData.length; i++) {
        const c = blockData[i].close;
        if (blockData[i].high > highest) highest = blockData[i].high;
        if (blockData[i].low < lowest) lowest = blockData[i].low;
        
        logPriceSeries.push({ time: blockData[i].time, value: Math.log(c) });
        
        if (i > 0) {
            const roc = Math.log(c) - Math.log(blockData[i-1].close);
            rocValues.push(roc);
            rocSeries.push({ time: blockData[i].time, value: roc });
            
            const dirNow = c > blockData[i-1].close ? 1 : -1;
            if (i > 1) {
                const dirPrev = blockData[i-1].close > blockData[i-2].close ? 1 : -1;
                if (dirNow !== dirPrev) reversals++;
            }
        } else {
            rocValues.push(0);
        }
        
        if (i >= rocWindow) {
            const window = rocValues.slice(-rocWindow);
            const mean = window.reduce((a,b) => a+b, 0) / rocWindow;
            const variance = window.reduce((a,b) => a + Math.pow(b - mean, 2), 0) / rocWindow;
            const std = Math.sqrt(variance);
            stdSeries.push({ time: blockData[i].time, value: std });
            stderrSeries.push({ time: blockData[i].time, value: std / Math.sqrt(rocWindow) });
        }
    }
    
    const startPrice = blockData[0].close;
    const endPrice = blockData[blockData.length - 1].close;
    const outcome = ((endPrice - startPrice) / startPrice) * 100;
    const amplitude = ((highest - lowest) / lowest) * 100;
    
    // HTML Wrapper
    const wrapper = document.createElement('div');
    wrapper.style.cssText = "background:var(--bg-surface); padding:16px; border-radius:8px; border:1px solid var(--border-color); display:flex; flex-direction:column; gap:10px;";
    
    const header = document.createElement('div');
    header.innerHTML = `
        <div style="font-weight:bold; font-size:14px; margin-bottom:8px;">Block #${index} | ${symbol} | ${blockData[0].time} to ${blockData[blockData.length-1].time}</div>
        <div style="display:flex; gap:20px; font-size:12px; color:var(--text-muted); background:rgba(0,0,0,0.2); padding:8px; border-radius:4px;">
            <div><span style="color:var(--text-main)">Outcome:</span> ${outcome.toFixed(2)}%</div>
            <div><span style="color:var(--text-main)">Amplitude:</span> ${amplitude.toFixed(2)}%</div>
            <div><span style="color:var(--text-main)">Frequency:</span> ${reversals} Reversals</div>
        </div>
    `;
    wrapper.appendChild(header);
    
    const chartsContainer = document.createElement('div');
    chartsContainer.style.cssText = "display:grid; grid-template-columns: 1fr 1fr; gap:10px;";
    wrapper.appendChild(chartsContainer);
    gallery.appendChild(wrapper);
    
    // Create the 4 Mini Charts
    const chartConfigs = [
        { data: logPriceSeries, color: '#2962FF', title: 'Log Price' },
        { data: rocSeries, color: '#E91E63', title: 'ROC (Log Returns)' },
        { data: stdSeries, color: '#FF9800', title: 'ROC Std Dev (5d)' },
        { data: stderrSeries, color: '#4CAF50', title: 'ROC Std Error (5d)' }
    ];
    
    chartConfigs.forEach(cfg => {
        const cdiv = document.createElement('div');
        cdiv.style.height = "200px";
        cdiv.style.position = "relative";
        chartsContainer.appendChild(cdiv);
        
        const titleDiv = document.createElement('div');
        titleDiv.style.cssText = "position:absolute; top:4px; left:8px; z-index:10; font-size:10px; font-weight:bold; color:" + cfg.color;
        titleDiv.textContent = cfg.title;
        cdiv.appendChild(titleDiv);
        
        const chart = LightweightCharts.createChart(cdiv, {
            layout: { background: { color: 'transparent' }, textColor: '#d1d4dc' },
            grid: { vertLines: { color: 'rgba(42, 46, 57, 0.2)' }, horzLines: { color: 'rgba(42, 46, 57, 0.2)' } },
            timeScale: { visible: false }
        });
        const lineSeries = chart.addLineSeries({ color: cfg.color, lineWidth: 2, crosshairMarkerVisible: false, priceLineVisible: false });
        lineSeries.setData(cfg.data);
        chart.timeScale().fitContent();
        profileCharts.push(chart);
    });
}
'''

if 'function extractProfileBlocks' not in content:
    content += '\n' + profile_js
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("app_v2.js updated with Profile Studio JS.")
else:
    print("Profile Studio JS already exists.")
