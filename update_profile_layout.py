import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# I need to replace the entire `renderProfileBlock` function.
# Let's extract the start and end of it.
start_str = "function renderProfileBlock(symbol, blockData, index) {"
end_str = "profileCharts.push(chart);\n    });\n}"

start_idx = content.find(start_str)
end_idx = content.find(end_str) + len(end_str)

if start_idx != -1 and end_idx != -1:
    new_func = '''function renderProfileBlock(symbol, blockData, index) {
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
    
    // HTML Wrapper for the block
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
    
    // Main UI list container for collapsible panels
    const listContainer = document.createElement('ul');
    listContainer.style.cssText = "list-style:none; padding:0; margin:0; display:flex; flex-direction:column; gap:8px;";
    wrapper.appendChild(listContainer);
    gallery.appendChild(wrapper);
    
    const chartConfigs = [
        { data: logPriceSeries, color: '#2962FF', title: 'Log Price' },
        { data: rocSeries, color: '#E91E63', title: 'ROC (Log Returns)' },
        { data: stdSeries, color: '#FF9800', title: 'ROC Std Dev (5d)' },
        { data: stderrSeries, color: '#4CAF50', title: 'ROC Std Error (5d)' }
    ];
    
    let chartInstances = [];
    
    chartConfigs.forEach((cfg, i) => {
        const li = document.createElement('li');
        li.className = 'chart-panel deriv-panel';
        
        li.innerHTML = `
            <div class="panel-header">
                <div class="panel-title">${cfg.title}</div>
                <div class="panel-controls">
                    <button class="btn-icon profile-panel-toggle">_</button>
                </div>
            </div>
            <div class="chart-container" style="height:150px; position:relative;"></div>
        `;
        listContainer.appendChild(li);
        
        const toggleBtn = li.querySelector('.profile-panel-toggle');
        toggleBtn.addEventListener('click', () => {
            li.classList.toggle('minimized');
            if (li.classList.contains('minimized')) {
                toggleBtn.textContent = '□';
            } else {
                toggleBtn.textContent = '_';
                // Trigger resize
                window.dispatchEvent(new Event('resize'));
            }
        });
        
        const cdiv = li.querySelector('.chart-container');
        const chart = LightweightCharts.createChart(cdiv, {
            layout: { background: { color: 'transparent' }, textColor: '#d1d4dc' },
            grid: { vertLines: { color: 'rgba(42, 46, 57, 0.2)' }, horzLines: { color: 'rgba(42, 46, 57, 0.2)' } },
            timeScale: { visible: false }
        });
        const lineSeries = chart.addSeries(LightweightCharts.LineSeries, { color: cfg.color, lineWidth: 2, crosshairMarkerVisible: false, priceLineVisible: false });
        lineSeries.setData(cfg.data);
        chart.timeScale().fitContent();
        profileCharts.push(chart);
        chartInstances.push(chart);
    });
    
    // Sync crosshairs and scrolling for these 4 charts
    chartInstances.forEach(sourceChart => {
        sourceChart.timeScale().subscribeVisibleTimeRangeChange(range => {
            chartInstances.forEach(targetChart => {
                if (targetChart !== sourceChart) {
                    targetChart.timeScale().setVisibleRange(range);
                }
            });
        });
        
        sourceChart.subscribeCrosshairMove(param => {
            chartInstances.forEach(targetChart => {
                if (targetChart !== sourceChart) {
                    if (param.time) {
                        targetChart.setCrosshairPosition(param.price, param.time, targetChart.series()[0]);
                    } else {
                        targetChart.clearCrosshairPosition();
                    }
                }
            });
        });
    });
}'''
    content = content[:start_idx] + new_func + content[end_idx:]
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Updated renderProfileBlock in app_v2.js")
else:
    print("Could not find renderProfileBlock in app_v2.js")
