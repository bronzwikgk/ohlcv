async function loadRegimes() {
    document.getElementById('regime-container').innerHTML = 'Fetching massive regime map (this might take a second)...';
    try {
        const res = await fetch('/api/regimes');
        const regimeMap = await res.json();
        
        let html = '';
        const order = ['Q1_Low_Vol', 'Q2_Med_Vol', 'Q3_High_Vol', 'Q4_Extreme_Vol'];
        
        for (const regimeName of order) {
            const blocks = regimeMap[regimeName];
            if (!blocks) continue;
            
            let desc = '';
            if (regimeMap.thresholds) {
                const vals = Object.values(regimeMap.thresholds);
                if (vals.length >= 5) {
                    if (regimeName === 'Q1_Low_Vol') desc = `ATR: ${vals[0].toFixed(1)}% to ${vals[1].toFixed(1)}%`;
                    if (regimeName === 'Q2_Med_Vol') desc = `ATR: ${vals[1].toFixed(1)}% to ${vals[2].toFixed(1)}%`;
                    if (regimeName === 'Q3_High_Vol') desc = `ATR: ${vals[2].toFixed(1)}% to ${vals[3].toFixed(1)}%`;
                    if (regimeName === 'Q4_Extreme_Vol') desc = `ATR: ${vals[3].toFixed(1)}% to ${vals[4].toFixed(1)}%`;
                }
            }
            
            html += `
                <details class="regime-block" open>
                    <summary><strong>${regimeName.replace(/_/g, ' ')}</strong> <span style="font-size:0.9rem; color:#888; font-weight:normal; margin-left:10px;">${desc}</span> <span style="float:right; font-size:0.9rem;">(${blocks.length} blocks)</span></summary>
                    <div class="chart-grid" id="grid-${regimeName}"></div>
                </details>
            `;
        }
        document.getElementById('regime-container').innerHTML = html;
        
        // Render a few sample charts per regime bucket
        for (const regimeName of order) {
            const blocks = regimeMap[regimeName];
            if (!blocks) continue;
            const grid = document.getElementById(`grid-${regimeName}`);
            
            // Randomly shuffle to see different ones, or just take first 6
            const sampleBlocks = blocks.sort(() => 0.5 - Math.random()).slice(0, 6); 
            
            for (const b of sampleBlocks) {
                const rowDiv = document.createElement('div');
                rowDiv.className = 'row-container';
                
                const chartDiv = document.createElement('div');
                chartDiv.className = 'chart-container';
                
                const distWrapper = document.createElement('div');
                distWrapper.className = 'dist-wrapper';
                
                const distY = document.createElement('div');
                distY.className = 'dist-y-axis';
                
                const distX = document.createElement('div');
                distX.className = 'dist-x-axis';
                
                const distDiv = document.createElement('div');
                distDiv.className = 'dist-container';
                
                const distTitle = document.createElement('div');
                distTitle.className = 'dist-title';
                distTitle.innerText = 'TR% Dist';
                distDiv.appendChild(distTitle);
                
                distWrapper.appendChild(distY);
                distWrapper.appendChild(distDiv);
                distWrapper.appendChild(distX);
                
                rowDiv.appendChild(chartDiv);
                rowDiv.appendChild(distWrapper);
                
                const title = document.createElement('div');
                title.className = 'chart-title';
                title.innerText = `${b.symbol} | Mom: ${b.mom.toFixed(1)}% | Vol (IQR): ${b.vol.toFixed(1)}%`;
                chartDiv.appendChild(title);
                
                grid.appendChild(rowDiv);
                
                renderChart(chartDiv, distWrapper, b, regimeName);
            }
        }
    } catch (e) {
        document.getElementById('regime-container').innerHTML = 'Error: ' + e.message;
    }
}

async function renderChart(container, distContainer, block, regimeName) {
    try {
        const res = await fetch(`/api/data?ticker=${encodeURIComponent(block.symbol)}`);
        const text = await res.text();
        const lines = text.trim().split('\n');
        
        const lineData = [];
        const rawTrValues = [];
        
        // Start date might have been parsed differently, let's compare as YYYY-MM-DD strings
        // or just timestamps
        const startTarget = new Date(block.start_date).getTime();
        const endTarget = new Date(block.end_date).getTime();
        
        let startPrice = null;
        let prevClose = null;
        
        for (let i = 1; i < lines.length; i++) {
            if (!lines[i]) continue;
            const cols = lines[i].split(',');
            const timeStr = cols[0];
            const high = parseFloat(cols[2]);
            const low = parseFloat(cols[3]);
            const close = parseFloat(cols[5]) || parseFloat(cols[4]);
            
            const rowTime = new Date(timeStr).getTime();
            
            // Only capture prevClose if we are before or inside the block
            if (rowTime < startTarget) {
                prevClose = close;
            }
            
            if (rowTime >= startTarget && rowTime <= endTarget) {
                if (startPrice === null) startPrice = close;
                // Convert to percentage change from start
                const pctChange = ((close - startPrice) / startPrice) * 100;
                lineData.push({ time: timeStr, value: pctChange });
                
                // Calculate Daily TR%
                let tr = high - low;
                if (prevClose !== null) {
                    const tr2 = Math.abs(high - prevClose);
                    const tr3 = Math.abs(low - prevClose);
                    tr = Math.max(tr, tr2, tr3);
                }
                const trPct = (tr / close) * 100;
                rawTrValues.push(trPct);
                
                prevClose = close;
            }
        }
        
        const chart = LightweightCharts.createChart(container, {
            layout: { background: { type: 'solid', color: '#0c0d0f' }, textColor: '#888' },
            grid: { vertLines: { color: '#2B2B43' }, horzLines: { color: '#2B2B43' } },
            timeScale: { timeVisible: true, borderVisible: true },
            rightPriceScale: { visible: false },
            leftPriceScale: { visible: true, borderVisible: true }
        });
        
        // Pick color based on regime
        let lineColor = '#2962FF'; // Default blue
        if (regimeName === 'Q1_Low_Vol') lineColor = '#00e676'; // Green
        else if (regimeName === 'Q2_Med_Vol') lineColor = '#81c784'; // Light green
        else if (regimeName === 'Q3_High_Vol') lineColor = '#ffb74d'; // Orange
        else if (regimeName === 'Q4_Extreme_Vol') lineColor = '#ff5252'; // Red
        
        const lineSeries = chart.addSeries(LightweightCharts.LineSeries, {
            color: lineColor,
            lineWidth: 2,
            crosshairMarkerVisible: false,
            priceScaleId: 'left',
            autoscaleInfoProvider: () => ({
                priceRange: {
                    minValue: -40,
                    maxValue: 80,
                },
            }),
        });
        
        lineSeries.setData(lineData);
        chart.timeScale().fitContent();
        
        // Generate Normal Distribution Histogram (HTML)
        if (rawTrValues.length > 0) {
            const minTr = Math.min(...rawTrValues);
            const maxTr = Math.max(...rawTrValues);
            const numBins = 20;
            const binSize = (maxTr - minTr) / numBins;
            const bins = new Array(numBins).fill(0);
            
            rawTrValues.forEach(val => {
                let binIdx = Math.floor((val - minTr) / binSize);
                if (binIdx >= numBins) binIdx = numBins - 1;
                if (binIdx < 0) binIdx = 0;
                bins[binIdx]++;
            });
            
            const maxCount = Math.max(...bins, 1);
            
            const distDiv = distContainer.querySelector('.dist-container');
            const distY = distContainer.querySelector('.dist-y-axis');
            const distX = distContainer.querySelector('.dist-x-axis');
            
            // Draw Y-axis labels
            distY.innerHTML = `<span>${maxCount}</span><span>${Math.floor(maxCount/2)}</span><span>0</span>`;
            
            // Draw X-axis labels (min, mid, max)
            distX.innerHTML = `<span>${minTr.toFixed(1)}%</span><span>${(minTr + (maxTr-minTr)/2).toFixed(1)}%</span><span>${maxTr.toFixed(1)}%</span>`;
            
            bins.forEach((count, i) => {
                const bar = document.createElement('div');
                bar.className = 'dist-bar';
                const heightPct = (count / maxCount) * 100;
                bar.style.height = `${heightPct}%`;
                
                const binMin = minTr + (i * binSize);
                const binMax = binMin + binSize;
                bar.setAttribute('data-val', `${count} days (${binMin.toFixed(1)}%-${binMax.toFixed(1)}%)`);
                
                distDiv.appendChild(bar);
            });
        }
        
        // Handle resizing
        new ResizeObserver(entries => {
            if (entries.length === 0 || entries[0].target !== container) { return; }
            const newRect = entries[0].contentRect;
            chart.applyOptions({ height: newRect.height, width: newRect.width });
        }).observe(container);
        
    } catch (e) {
        console.error("Failed to render", block.symbol, e);
    }
}

loadRegimes();
