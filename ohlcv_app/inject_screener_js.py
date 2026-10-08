import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Add mode switching logic if not present
if 'function switchAppMode(mode)' not in content:
    js_addition = '''
// --- SCREENER LOGIC ---
function switchAppMode(mode) {
    document.querySelectorAll('.mode-toggle button').forEach(b => b.classList.remove('active'));
    document.querySelector(`.mode-toggle button[data-mode="${mode}"]`).classList.add('active');
    
    document.getElementById('main-chart-container').style.display = mode === 'charting' ? 'grid' : 'none';
    if (document.getElementById('screener-container')) document.getElementById('screener-container').style.display = mode === 'screener' ? 'block' : 'none';
    
    if (mode === 'screener' && document.getElementById('screener-deriv').children.length === 0) {
        initScreenerUI();
    }
}

document.querySelectorAll('.mode-toggle button').forEach(btn => {
    btn.addEventListener('click', (e) => switchAppMode(e.target.dataset.mode));
});

function initScreenerUI() {
    const derivSelect = document.getElementById('screener-deriv');
    DERIVATIVES_CONFIG.forEach(d => {
        const opt = document.createElement('option');
        opt.value = d.id;
        opt.textContent = d.name;
        derivSelect.appendChild(opt);
    });
    
    document.getElementById('btn-run-screener').addEventListener('click', runScreener);
    document.getElementById('btn-load-screener-panels').addEventListener('click', loadScreenerPanels);
}

let lastScreenerResults = [];

async function runScreener() {
    const derivId = document.getElementById('screener-deriv').value;
    const lookback = parseInt(document.getElementById('screener-lookback').value) || 20;
    const op = document.getElementById('screener-op').value;
    const val = parseFloat(document.getElementById('screener-val').value);
    
    const dConfig = DERIVATIVES_CONFIG.find(d => d.id === derivId);
    if (!dConfig) return;

    const progressDiv = document.getElementById('screener-progress');
    const countSpan = document.getElementById('screener-count');
    const totalSpan = document.getElementById('screener-total');
    const tbody = document.getElementById('screener-tbody');
    
    progressDiv.style.display = 'block';
    totalSpan.textContent = TICKERS.length;
    tbody.innerHTML = '<tr><td colspan="4" style="padding:20px; text-align:center;">Scanning...</td></tr>';
    
    lastScreenerResults = [];
    let processed = 0;
    
    // Process in batches of 20 to avoid overwhelming the browser
    const BATCH_SIZE = 20;
    for (let i = 0; i < TICKERS.length; i += BATCH_SIZE) {
        const batch = TICKERS.slice(i, i + BATCH_SIZE);
        const promises = batch.map(async tickerObj => {
            const sym = tickerObj.symbol;
            // Fake a state to compute the derivative
            const tempState = { panels: [{ instanceId: 'temp_instance', derivId: derivId }], lookbacks: { [sym]: { 'temp_instance': [lookback] } } };
            const data = await fetchRealData(sym, 'daily', tempState, tempState); // might need to adjust based on computeDerivatives signature
            
            if (data.derivData && data.derivData['temp_instance']) {
                const series = data.derivData['temp_instance'];
                if (series.length > 0) {
                    const lastVal = series[series.length - 1].value;
                    if (lastVal !== undefined && lastVal !== null) {
                        let match = false;
                        if (op === '>' && lastVal > val) match = true;
                        if (op === '<' && lastVal < val) match = true;
                        
                        if (match) {
                            lastScreenerResults.push({ symbol: sym, name: tickerObj.name, value: lastVal });
                        }
                    }
                }
            }
            processed++;
            countSpan.textContent = processed;
        });
        await Promise.all(promises);
    }
    
    progressDiv.style.display = 'none';
    document.getElementById('screener-results-count').textContent = lastScreenerResults.length;
    
    if (lastScreenerResults.length > 0) {
        document.getElementById('btn-load-screener-panels').style.display = 'inline-block';
        lastScreenerResults.sort((a, b) => op === '>' ? b.value - a.value : a.value - b.value); // sort best matches first
        
        tbody.innerHTML = lastScreenerResults.map(r => `
            <tr style="border-bottom:1px solid var(--border-color);">
                <td style="padding:12px; font-weight:bold;">${r.symbol}</td>
                <td style="padding:12px;">${r.name}</td>
                <td style="padding:12px; color:var(--accent);">${r.value.toFixed(4)}</td>
                <td style="padding:12px;">
                    <button class="drawer-btn" style="padding:4px 8px;" onclick="window.addScreenerStockToChart('${r.symbol}')">+ Add to Charts</button>
                </td>
            </tr>
        `).join('');
    } else {
        document.getElementById('btn-load-screener-panels').style.display = 'none';
        tbody.innerHTML = '<tr><td colspan="4" style="padding:20px; text-align:center;">No stocks matched the criteria.</td></tr>';
    }
}

window.addScreenerStockToChart = function(symbol) {
    const state = gatherStateFromUI();
    if (!state.stocks.includes(symbol)) {
        state.stocks.push(symbol);
        saveState(state);
        renderCharts(state);
    }
    switchAppMode('charting');
};

function loadScreenerPanels() {
    if (lastScreenerResults.length === 0) return;
    const state = gatherStateFromUI();
    state.stocks = lastScreenerResults.map(r => r.symbol);
    saveState(state);
    renderCharts(state);
    switchAppMode('charting');
}
'''
    
    content += '\n' + js_addition
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Screener JS injected.")
else:
    print("Screener JS already present.")
