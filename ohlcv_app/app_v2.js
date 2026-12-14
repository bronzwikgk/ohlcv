import { fetchRawData, fetchWorkspaces, saveWorkspace, loadWorkspace, deleteWorkspace } from './api.js';
import './uiComponents.js';
import { TICKERS } from './data_list/tickers.js';
import { stateManager } from './stateManager.js';
import { DERIVATIVES_CONFIG, SMOOTHING_OPTIONS } from './data_list/derivatives.js';
import { computeDerivatives, computeReturnsProfile } from './math.js';

window.STRATEGY_TRADES = {};
window.CURRENT_STRATEGY_FILE = null;

function updateDebugInfo(msg) {
    let debugDiv = document.getElementById('marker-debug');
    if (!debugDiv) {
        debugDiv = document.createElement('div');
        debugDiv.id = 'marker-debug';
        debugDiv.style = 'position:fixed; bottom:10px; right:10px; background:rgba(0,0,0,0.8); color:#00ff00; padding:10px; z-index:9999; font-family:monospace; font-size:12px; pointer-events:none; white-space:pre-wrap;';
        document.body.appendChild(debugDiv);
    }
    debugDiv.innerHTML = msg;
}


// --- TIMEFRAME AGGREGATION ---
function getWeekStart(dateStr) {
    const d = new Date(dateStr);
    const day = d.getDay();
    const diff = d.getDate() - day + (day === 0 ? -6 : 1);
    const monday = new Date(d.setDate(diff));
    return monday.toISOString().split('T')[0];
}

function getMonthStart(dateStr) {
    return dateStr.substring(0, 7) + '-01';
}

function aggregateOHLC(data, getGroupKey) {
    if (data.length === 0) return [];
    const groups = {};
    const keys = [];
    
    data.forEach(candle => {
        const key = getGroupKey(candle.time);
        if (!groups[key]) {
            groups[key] = {
                time: candle.time, // retain first day of group as time
                open: candle.open,
                high: candle.high,
                low: candle.low,
                close: candle.close,
                value: candle.close
            };
            keys.push(key);
        } else {
            groups[key].high = Math.max(groups[key].high, candle.high);
            groups[key].low = Math.min(groups[key].low, candle.low);
            groups[key].close = candle.close;
            groups[key].value = candle.close;
        }
    });
    
    return keys.map(k => groups[k]);
}

// --- FETCH REAL DATA ---
window.VIRTUAL_BLOCKS = window.VIRTUAL_BLOCKS || {}; // Store virtual block data

async function fetchRealData(ticker, timeframe, lookbacks = {}, state = null) {
    try {
        let dailyData = [];
        
        let vBlock = null;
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
        
        return { data: aggregatedData, derivData };
    } catch (error) {
        console.error('Error fetching data:', error);
        return { data: [], derivData: {} };
    }
}

// --- STATE MANAGER ---
const STATE_KEY = 'ohlcv_ui_state';
window.APP_CONFIG = {
    DEFAULT_WORKSPACE_NAME: 'Untitled'
};
window.ACTIVE_WORKSPACE = sessionStorage.getItem('active_workspace') || 'autosave';

function loadState() {
    const raw = sessionStorage.getItem(STATE_KEY);
    if (raw) {
        const state = JSON.parse(raw);
        state.lookbacks = state.lookbacks || {};
        state.markers = state.markers || {};
        state.timeframes = state.timeframes || {};
        state.sources = state.sources || {};
        
        // MIGRATION: Convert old state.derivatives to state.panels
        if (state.derivatives && !state.panels) {
            state.panels = state.derivatives.map(dId => {
                return { instanceId: dId + '_' + Math.floor(Math.random() * 1000000), derivId: dId };
            });
            
            // Map old lookbacks/sources/markers keyed by derivId to new instanceId
            if (state.stocks) {
                state.stocks.forEach(stock => {
                    if (state.lookbacks[stock]) {
                        const newLookbacks = {};
                        state.panels.forEach(p => {
                            if (state.lookbacks[stock][p.derivId]) {
                                newLookbacks[p.instanceId] = state.lookbacks[stock][p.derivId];
                            }
                        });
                        state.lookbacks[stock] = newLookbacks;
                    }
                    if (state.sources[stock]) {
                        const newSources = {};
                        state.panels.forEach(p => {
                            if (state.sources[stock][p.derivId]) {
                                newSources[p.instanceId] = state.sources[stock][p.derivId];
                            }
                        });
                        state.sources[stock] = newSources;
                    }
                    if (state.markers[stock]) {
                        state.markers[stock].forEach(m => {
                            const panel = state.panels.find(p => p.derivId === m.derivId);
                            if (panel) m.instanceId = panel.instanceId;
                        });
                    }
                });
            }
            delete state.derivatives;
        }
        
        state.panels = state.panels || [];
        
        // Convert old string timeframe to object if necessary
        if (typeof state.timeframe === 'string') {
            const tf = state.timeframe;
            state.timeframes = {};
            state.stocks.forEach(s => state.timeframes[s] = tf);
            delete state.timeframe;
        }
        return state;
    }
    
    const rocId      = 'roc_'           + Math.floor(Math.random() * 1000000);
    const rocAccelId = 'roc_acceleration_' + Math.floor(Math.random() * 1000000);
    const rocStdId   = 'roc_std_pct_'   + Math.floor(Math.random() * 1000000);
    return {
        timeframes: { 'TCS': 'daily' },
        stocks: ['TCS'],
        panels: [
            { instanceId: rocId,      derivId: 'roc' },
            { instanceId: rocAccelId, derivId: 'roc_acceleration' },
            { instanceId: rocStdId,   derivId: 'roc_std_pct' }
        ],
        lookbacks: {
            'TCS': {
                [rocId]:      [20],
                [rocAccelId]: [20],
                [rocStdId]:   [20]
            }
        },
        plots: { 'TCS': 'line' },
        overlays: { 'TCS': { 'price': [] } },
        markers: {}
    };
}

function saveState(state) {
    sessionStorage.setItem(STATE_KEY, JSON.stringify(state));
    // Sync to server disk silently
    fetch(`/api/workspaces?name=${window.ACTIVE_WORKSPACE}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(state)
    }).catch(err => console.error('Failed to sync workspace to disk:', err));
}

function applyStateToUI(state) {
    const tfRadio = document.querySelector(`input[name="timeframe"][value="${state.timeframe}"]`);
    if (tfRadio) tfRadio.checked = true;

    document.querySelectorAll('input[name="stock"]').forEach(cb => {
        cb.checked = state.stocks.includes(cb.value);
    });
}
window.applyStateToUI = applyStateToUI;

// Global UI helpers added for legacy calls
function switchAppMode(mode) {
    document.querySelectorAll('.mode-toggle button').forEach(b => b.classList.remove('active'));
    const btn = document.querySelector(`.mode-toggle button[data-mode="${mode}"]`);
    if (btn) btn.classList.add('active');
    const chartContainer = document.getElementById('main-chart-container');
    if (chartContainer) chartContainer.style.display = mode === 'charting' ? 'grid' : 'none';
    const screener = document.getElementById('screener-container');
    if (screener) screener.style.display = mode === 'screener' ? 'block' : 'none';
    const profiles = document.getElementById('profiles-container');
    if (profiles) profiles.style.display = mode === 'profiles' ? 'block' : 'none';
    const backtests = document.getElementById('backtests-container');
    if (backtests) backtests.style.display = mode === 'backtests' ? 'block' : 'none';
}
window.switchAppMode = switchAppMode;

function togglePanel(panelId) {
    const panel = document.getElementById(panelId);
    if (!panel) return;
    const li = panel.closest('li');
    if (li) li.classList.toggle('minimized');
}
window.togglePanel = togglePanel;
window.applyStateToUI = applyStateToUI;

function gatherStateFromUI() {
    const currentState = loadState();
    const stocks = Array.from(document.querySelectorAll('input[name="stock"]:checked')).map(cb => cb.value);
    
    return { 
        timeframes: currentState.timeframes || {}, 
        stocks, 
        panels: currentState.panels || [], 
        lookbacks: currentState.lookbacks || {}, 
        plots: currentState.plots || {},
        overlays: currentState.overlays || {},
        markers: currentState.markers || {},
        sources: currentState.sources || {}
    };
}

// --- RENDER ENGINE ---
let globalChartObserver = null;

let isRendering = false;
let currentRenderId = 0;
async function renderCharts(state) {
    if (isRendering) return; // Simple lock
    const renderId = ++currentRenderId;
    isRendering = true;
    
    let savedLogicalRange = null;
    if (window.appCharts && window.appCharts.length > 0 && window.appCharts[0].chart) {
        try {
            savedLogicalRange = window.appCharts[0].chart.timeScale().getVisibleLogicalRange();
        } catch(e) {}
    }
    
    try {
    const containerId = window.CURRENT_APP_MODE === 'profiles' ? 'profiles-container' : 'main-chart-container';
    const mainContainer = document.getElementById(containerId);
    if (!mainContainer) return; // Prevent errors if container is missing
    
    if (globalChartObserver) {
        globalChartObserver.disconnect();
    }
    
    // Load Strategy File dynamically
    const strategyFile = state.strategyFile || 'strategy_trades.json';
    if (window.CURRENT_STRATEGY_FILE !== strategyFile) {
        try {
            const r = await fetch(strategyFile + '?t=' + Date.now());
            if (r.ok) {
                window.STRATEGY_TRADES = await r.json();
                window.CURRENT_STRATEGY_FILE = strategyFile;
            } else {
                window.STRATEGY_TRADES = {};
            }
        } catch (e) {
            window.STRATEGY_TRADES = {};
        }
    }

    if (state.stocks.length === 0) {
        mainContainer.innerHTML = '<p style="padding: 20px;">No stocks selected. Please select a ticker and click Apply.</p>';
        return;
    }

    
    // Generate HTML for each selected stock
    
    let html = '';
    
    if (window.CURRENT_APP_MODE === 'profiles') {
        const saved = sessionStorage.getItem('PROFILE_STATE');
        let hist = 252, blk = 42, minb = 1, maxb = 10;
        if (saved) {
            try {
                const s = JSON.parse(saved);
                if (s.historyDays) hist = s.historyDays;
                if (s.blockSize) blk = s.blockSize;
                if (s.minBlocks) minb = s.minBlocks;
                if (s.maxBlocks) maxb = s.maxBlocks;
            } catch(e) {}
        }
        
        html += `
        <ul class="stock-card">
            <details ${window.CURRENT_APP_MODE === 'profiles' ? '' : 'open'}>
                <summary class="stock-header">
                    <span class="stock-title">Profile Extraction Settings</span>
                </summary>
                <li class="chart-panel deriv-panel" style="padding: 16px;">
                    <div style="display: flex; gap: 20px; align-items: flex-end; flex-wrap: wrap;">
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Period (Days)</label>
                            <input type="number" id="profile-history" class="inspector-input" style="width: 80px;" value="${hist}">
                        </div>
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Block Duration (Days)</label>
                            <input type="number" id="profile-block-size" class="inspector-input" style="width: 80px;" value="${blk}">
                        </div>
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Min Blocks</label>
                            <input type="number" id="profile-min-blocks" class="inspector-input" style="width: 80px;" value="${minb}">
                        </div>
                        <div>
                            <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Max Blocks</label>
                            <input type="number" id="profile-max-blocks" class="inspector-input" style="width: 80px;" value="${maxb}">
                        </div>
                        <button class="drawer-btn" style="background:var(--accent); color:#fff; border:none; padding:8px 16px; cursor:pointer; border-radius:4px;" onclick="window.extractProfileBlocks()">Generate Blocks</button>
                    </div>
                </li>
            </details>
        </ul>
        `;
    }
    

    state.stocks.forEach(stockSymbol => {
        let stockName = TICKERS.find(t => t.symbol === stockSymbol)?.name || stockSymbol;
        if (stateManager.virtualBlocks && stateManager.virtualBlocks[stockSymbol]) {
            stockName = stockSymbol.replace('_BLK_', ' Block ');
        }
        
        const tf = (state.timeframes && state.timeframes[stockSymbol]) || 'weekly';
        
        html += `
        <div class="stock-card-layout" style="display: flex; gap: 16px; align-items: flex-start; height: 100%;">
            <ul class="stock-card" style="flex: 1; min-width: 0;">
                <details ${window.CURRENT_APP_MODE === 'profiles' ? '' : 'open'}>
                    <summary class="stock-header">
                        <span class="stock-title">${stockName}</span>
                        <button class="btn-icon danger" title="Close Stock" onclick="window.removeStock(this, '${stockSymbol}')">✕</button>
                    </summary>
                    
                    <ohlcv-price-panel id="price-panel-${stockSymbol}"></ohlcv-price-panel>
`;

        if (state.panels) {
            state.panels.forEach(panel => {
                const d = DERIVATIVES_CONFIG.find(c => c.id === panel.derivId);
                if (!d) return;
                const instanceId = panel.instanceId;
                
                html += `
                <li class="chart-panel deriv-panel" id="panel-${stockSymbol}-${instanceId}">
                    <header class="panel-header">
                        <div class="title-and-legend">
                            <span class="panel-title">${d.name}</span>
                            <span class="chart-legend" id="legend-${stockSymbol}-${instanceId}"></span>
                        </div>
                        <div class="panel-controls" style="position: relative;">
                            <button class="btn-icon" title="Toggle Documentation" onclick="window.toggleDocs(this, '${stockSymbol}', '${instanceId}')">ℹ️</button>
                            <button class="btn-icon" title="Minimize" onclick="this.closest('li').classList.toggle('minimized')"><i data-lucide="minus" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon" title="Maximize" onclick="this.closest('li').classList.toggle('maximized')"><i data-lucide="maximize" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon danger" title="Close" onclick="window.removePanel(this)"><i data-lucide="x" style="width:14px;height:14px;pointer-events:none;"></i></button>
                        </div>
                    </header>
                    <section id="chart-${stockSymbol}-${instanceId}" class="chart-canvas deriv-chart"></section>
                    <section id="docs-${stockSymbol}-${instanceId}" class="docs-canvas" style="display:none; padding: 20px; background: var(--bg-surface); height: 100%; overflow-y: auto;">
                        <h3 style="margin-top: 0;">${d.name}</h3>
                        <p><strong>What is it?</strong><br>${d.what_is_it}</p>
                    </section>
                </li>`;
            });
        }

        html += `
                </details>
            </ul>
            
            <aside class="global-inspector inspector" style="width: 320px; flex-shrink: 0; background: var(--bg-surface); border-radius: 8px; border: 1px solid var(--border-color); display: flex; flex-direction: column; max-height: 800px; overflow-y: auto; overflow-x: hidden;">
                <header class="inspector__header" style="position:sticky; top:0; z-index:10; background:var(--bg-surface); border-bottom: 1px solid var(--border-color); padding: 12px 16px;">
                    <h2 style="margin:0; font-size:13px;">${stockSymbol} Properties</h2>
                </header>
                <div class="inspector__body" style="padding: 0;">
                    ${window.buildUnifiedInspector(stockSymbol, state)}
                </div>
            </aside>
        </div>
        `;
    });
    // Pre-fetch all data before touching the DOM to prevent UI flashing
    const preloadedData = {}; window.APP_PRELOADED_DATA = preloadedData;
    for (const stockSymbol of state.stocks) {
        const stockLookbacks = state.lookbacks[stockSymbol] || {};
        const tf = (state.timeframes && state.timeframes[stockSymbol]) || 'weekly';
        preloadedData[stockSymbol] = await fetchRealData(stockSymbol, tf, stockLookbacks, state);
    }

    mainContainer.innerHTML = html;

    // Initialize Web Components
    document.querySelectorAll('ohlcv-price-panel').forEach(panel => {
        const symbol = panel.id.replace('price-panel-', '');
        const tf = state.timeframes[symbol] || 'daily';
        panel.render(symbol, tf, state);
    });
    
    // Initialize Lucide Icons for the newly injected HTML (Derivative panels)
    if (typeof lucide !== 'undefined') {
        lucide.createIcons({ root: mainContainer });
    }


    // Load Returns Profile Data for all stocks
    state.stocks.forEach(stockSymbol => {
        if (window.updateReturnsProfile) {
            window.updateReturnsProfile(stockSymbol);
        }
    });

    // Instantiate Charts
    if (typeof LightweightCharts === 'undefined') return;

    globalChartObserver = new ResizeObserver(entries => {
        entries.forEach(entry => {
            if(entry.target._chartInstance) {
                entry.target._chartInstance.resize(entry.contentRect.width, entry.contentRect.height);
            }
        });
    });

    

const commonChartConfig = {
        layout: { background: { color: '#ffffff' }, textColor: '#111111' },
        grid: { vertLines: { color: '#e5e5e5' }, horzLines: { color: '#e5e5e5' } },
        crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
        timeScale: { borderColor: '#b0b0b0', fixLeftEdge: window.CURRENT_APP_MODE === 'profiles', fixRightEdge: window.CURRENT_APP_MODE === 'profiles', rightOffset: window.CURRENT_APP_MODE === 'profiles' ? 0 : 12 },
        rightPriceScale: { visible: false },
        leftPriceScale: { visible: true, borderColor: '#b0b0b0', minimumWidth: 60 }
    };

    // We instantiate independently for each stock grouping
    window.APP_DATA = window.APP_DATA || {};
    window.ACTIVE_RANGES = window.ACTIVE_RANGES || {};
    for (const stockSymbol of state.stocks) {
        const stockLookbacks = state.lookbacks[stockSymbol] || {};
        const tf = (state.timeframes && state.timeframes[stockSymbol]) || 'weekly';
        const dataset = preloadedData[stockSymbol];
        window.APP_DATA[stockSymbol] = dataset.data;
        
        if (dataset.data.length === 0) {
            console.warn(`No data for ${stockSymbol}`);
            continue;
        }

        const stockCharts = []; // Sync charts only within the same stock

        // Price Chart
        const priceContainer = document.getElementById(`chart-${stockSymbol}-price`);
        const priceLegend = document.getElementById(`legend-${stockSymbol}-price`);
        const priceChart = LightweightCharts.createChart(priceContainer, {
            width: priceContainer.clientWidth, height: priceContainer.clientHeight, ...commonChartConfig
        });
        priceContainer._chartInstance = priceChart;
        priceContainer._mainData = dataset.data;
        globalChartObserver.observe(priceContainer);

        const plotType = (state.plots && state.plots[stockSymbol]) || 'candle';
        let currentPriceSeries;
        
        if (plotType === 'candle') {
            currentPriceSeries = priceChart.addSeries(LightweightCharts.CandlestickSeries, {
                upColor: '#26a69a', downColor: '#ef5350', borderVisible: false, wickUpColor: '#26a69a', wickDownColor: '#ef5350', priceScaleId: 'left'
            });
            currentPriceSeries.setData(dataset.data);
        } else {
            currentPriceSeries = priceChart.addSeries(LightweightCharts.LineSeries, { color: '#2962ff', lineWidth: 2, priceScaleId: 'left' });
            const lineData = dataset.data.map(d => ({ time: d.time, value: d.close }));
            currentPriceSeries.setData(lineData);
        }
        
        priceContainer._mainSeries = currentPriceSeries;
        stockCharts.push({ chart: priceChart, series: currentPriceSeries, isPrice: true, container: priceContainer, legend: priceLegend, panelId: 'price' });

        // Deriv Charts
        if (state.panels) {
            state.panels.forEach(panel => {
                const d = DERIVATIVES_CONFIG.find(c => c.id === panel.derivId);
                if (!d) return;
                const instanceId = panel.instanceId;
                
                if (d.id === 'returns_profile') return; // Handled separately
                
                const container = document.getElementById(`chart-${stockSymbol}-${instanceId}`);
                if (!container) return; // Might be returns profile which has a different container setup
                
                const legend = document.getElementById(`legend-${stockSymbol}-${instanceId}`);
                const chart = LightweightCharts.createChart(container, {
                    width: container.clientWidth, height: container.clientHeight, ...commonChartConfig
                });
                container._chartInstance = chart;
                const derivDataSets = dataset.derivData[instanceId] || [];
                container._mainData = derivDataSets[0]?.data || [];
                globalChartObserver.observe(container);
                const COLORS = ['#2962ff', '#ff6d00', '#00c853', '#d50000', '#aa00ff'];
                const seriesGroup = [];
                
                derivDataSets.forEach((ds, idx) => {
                    const color = COLORS[idx % COLORS.length];
                    const seriesOptions = { color, lineWidth: 2, priceScaleId: 'left' };
                    
                    if (d.config && d.config.fixed_scale) {
                        seriesOptions.autoscaleInfoProvider = () => ({
                            priceRange: {
                                minValue: d.config.fixed_scale.min,
                                maxValue: d.config.fixed_scale.max,
                            },
                            margins: { above: 0, below: 0 }
                        });
                    }
                    
                    const series = chart.addSeries(LightweightCharts.LineSeries, seriesOptions);
                    series.setData(ds.data);
                    
                    if (idx === 0 && d.config && d.config.reference_lines) {
                        d.config.reference_lines.forEach(line => {
                            series.createPriceLine({
                                price: line.price,
                                color: line.color,
                                lineWidth: 1,
                                lineStyle: line.style !== undefined ? line.style : 2,
                                axisLabelVisible: true,
                                title: line.title || ''
                            });
                        });
                    }
                    
                    seriesGroup.push({ series, lookback: ds.lookback, name: `Lookback ${ds.lookback}` });
                });
                
                container._derivSeriesGroup = seriesGroup;
                stockCharts.push({ chart, seriesGroup, isPrice: false, container, legend, dataRef: derivDataSets[0]?.data || [], panelId: instanceId });
            });
        }

        // Apply Markers logic has been centralized to window.refreshMarkers()\n        // Restore zoom state
    if (!window.appChartsDict) window.appChartsDict = {};
    window.appChartsDict[stockSymbol] = stockCharts;
    window.appCharts = stockCharts;
    window.refreshMarkers(stockSymbol); // Apply markers after appCharts is ready
    if (savedLogicalRange && stockCharts.length > 0 && stockCharts[0].chart) {
        // Defer zoom restoration until chart layout is complete
        setTimeout(() => {
            stockCharts.forEach(c => {
                try { c.chart.timeScale().setVisibleLogicalRange(savedLogicalRange); } catch(e) {}
            });
        }, 50);
    }
    
    }

    // Trigger all active overlays to plot automatically
    document.querySelectorAll('.overlay-checkbox:checked').forEach(cb => {
        window.toggleOverlayInput(cb);
    });
    // Render active marker rules in the property panel UI
    if (state.stocks) {
        state.stocks.forEach(stockSymbol => {
            if (typeof window.renderActiveMarkers === 'function') {
                window.applyStateToUI();
            }
        });
    }

    // Attach tree toggle listeners for TradingView-style object tree inspector
    document.querySelectorAll('.tree-toggle').forEach(toggle => {
        toggle.addEventListener('click', (e) => {
            e.preventDefault();
            e.stopPropagation();
            const expanded = toggle.getAttribute('aria-expanded') === 'true';
            const targetId = toggle.getAttribute('aria-controls');
            const targetContainer = document.getElementById(targetId);
            
            if (!targetContainer) return;
            
            if (expanded) {
                targetContainer.hidden = true;
                toggle.setAttribute('aria-expanded', 'false');
            } else {
                targetContainer.hidden = false;
                toggle.setAttribute('aria-expanded', 'true');
            }
        });
    });

    } finally {
        isRendering = false;
    }
}

// --- BULK ACTIONS ---
function wireBulkActions(triggerUpdate) {
    document.querySelectorAll('.bulk-actions').forEach(container => {
        const selectAll = container.querySelector('.btn-select-all');
        const clearAll = container.querySelector('.btn-deselect-all');
        const form = container.closest('form');
        
        selectAll.addEventListener('click', async () => {
            form.querySelectorAll('input[type="checkbox"]').forEach(cb => {
                if (cb.parentElement.style.display !== 'none') {
                    cb.checked = true;
                }
            });
            await triggerUpdate();
        });
        
        clearAll.addEventListener('click', async () => {
            form.querySelectorAll('input[type="checkbox"]').forEach(cb => {
                if (cb.parentElement.style.display !== 'none') {
                    cb.checked = false;
                }
            });
            await triggerUpdate();
        });
    });
}

// --- GLOBALS ---
window.switchTab = (btn) => {
    const targetId = btn.getAttribute('data-target');
    const stockCard = btn.closest('.stock-card');
    
    // Deactivate all buttons
    stockCard.querySelectorAll('.tab-btn').forEach(b => {
        b.style.background = 'none';
        b.style.fontWeight = 'normal';
    });
    
    // Hide all panes
    stockCard.querySelectorAll('.tab-pane').forEach(p => p.style.display = 'none');
    
    // Activate clicked button and pane
    btn.style.background = 'var(--bg-hover)';
    btn.style.fontWeight = 'bold';
    document.getElementById(targetId).style.display = 'block';

    // If it's the returns tab, auto-load if empty
    if (targetId.startsWith('returns-')) {
        const symbol = targetId.replace('returns-', '');
        if (document.getElementById(`returns-content-${symbol}`).innerHTML === 'Loading profile...') {
            window.updateReturnsProfile(symbol);
        }
    }
};

window._returnsProfileDebounce = {};
window.debouncedUpdateReturnsProfile = (symbol) => {
    if (window._returnsProfileDebounce[symbol]) clearTimeout(window._returnsProfileDebounce[symbol]);
    window._returnsProfileDebounce[symbol] = setTimeout(() => {
        window.updateReturnsProfile(symbol);
    }, 150);
};

window.updateReturnsProfile = async (symbol) => {
    const container = document.getElementById(`returns-content-${symbol}`);
    const input = document.getElementById(`returns-period-${symbol}`);
    if (!container || !input) return;

    // Use the first valid integer if multiple are typed
    const periodStrs = input.value.split(',').map(s => parseInt(s.trim())).filter(n => !isNaN(n));
    if (periodStrs.length === 0) return;
    const period = periodStrs[0]; 
    
    try {
        const fullData = window.APP_DATA && window.APP_DATA[symbol];
        if (!fullData || fullData.length === 0) {
            container.innerHTML = '<p>No data available</p>';
            return;
        }

        let activeData = fullData;
        const range = window.ACTIVE_RANGES && window.ACTIVE_RANGES[symbol];
        
        // Sync to the visible logical range of the chart
        if (range && range.from !== null && range.to !== null) {
            const startIdx = Math.max(0, Math.floor(range.from));
            const endIdx = Math.min(fullData.length, Math.ceil(range.to));
            if (endIdx - startIdx > period) {
                activeData = fullData.slice(startIdx, endIdx);
            }
        }

        const profile = computeReturnsProfile(activeData, period);
        
        if (!profile) {
            container.innerHTML = '<p style="color: var(--text-muted); text-align: center; margin-top: 50px;">Not enough visible data points to calculate a ' + period + '-day return.</p>';
            return;
        }

        const maxCount = Math.max(...Object.values(profile.bins));
        const binKeys = Object.keys(profile.bins).sort((a,b)=>a-b);
        const minBin = parseFloat(binKeys[0]);
        const maxBin = parseFloat(binKeys[binKeys.length - 1]);
        
        // Calculate dynamic width based on number of bins
        const numBins = binKeys.length;
        const barWidth = Math.max(4, Math.min(20, 800 / numBins));

        let bars = '';
        binKeys.forEach(binStr => {
            const bin = parseFloat(binStr);
            const count = profile.bins[bin];
            const height = (count / maxCount) * 100;
            const color = bin < 0 ? 'var(--danger)' : 'var(--success)';
            bars += `<div style="flex-shrink:0; width:${barWidth}px; background:${color}; height:${height}%; margin-right:1px; border-radius:2px 2px 0 0;" title="Return: ${bin}% to ${bin+1}%\nOccurrences: ${count}"></div>`;
        });

        container.innerHTML = `
            <div style="position: relative; width: 100%;">
                
                <!-- Chart Area (Full Width) -->
                <div style="display: flex; margin-top: 10px; width: 100%;">
                    <!-- Y-Axis -->
                    <div style="display: flex; flex-direction: column; justify-content: space-between; align-items: flex-end; padding-right: 8px; border-right: 1px solid var(--border-color); color: var(--text-muted); font-size: 11px; height: 200px; min-width: 40px;">
                        <span>${maxCount}</span>
                        <span>${Math.round(maxCount * 0.75)}</span>
                        <span>${Math.round(maxCount * 0.5)}</span>
                        <span>${Math.round(maxCount * 0.25)}</span>
                        <span>0</span>
                    </div>
                    
                    <!-- Histogram Bars -->
                    <div style="flex-grow: 1; display: flex; flex-direction: column; padding-left: 8px;">
                        <div style="height: 200px; display:flex; justify-content: center; align-items:flex-end; border-bottom:1px solid var(--border-color); overflow-x:hidden; padding-bottom:0;">
                            ${bars}
                        </div>
                        
                        <!-- X-Axis -->
                        <div style="display:flex; justify-content: space-between; margin-top: 6px; color: var(--text-muted); font-size: 11px; padding: 0 10px;">
                            <span>${minBin}%</span>
                            <span style="color: var(--text-main); font-weight: bold;">0%</span>
                            <span>+${maxBin}%</span>
                        </div>
                    </div>
                </div>

                <!-- Overlay Summary Table -->
                <div style="position: absolute; top: 10px; right: 20px; width: 220px; background: rgba(255, 255, 255, 0.95); box-shadow: 0 4px 12px rgba(0,0,0,0.1); border-radius: 8px; border: 1px solid var(--border-color); z-index: 10;">
                    <table style="width:100%; border-collapse:collapse; font-size: 11px;">
                        <tr style="border-bottom:1px solid var(--border-color); background: var(--bg-panel);">
                            <th style="padding:8px; text-align:left; border-radius: 8px 0 0 0;">${period}-Day Summary</th>
                            <th style="padding:8px; text-align:right; border-radius: 0 8px 0 0;"></th>
                        </tr>
                        <tr style="border-bottom:1px solid #f0f0f0;">
                            <td style="padding:6px 8px;">Win Rate</td>
                            <td style="padding:6px 8px; text-align:right; font-weight:bold; color: ${profile.winRate > 50 ? 'var(--success)' : 'var(--danger)'}">${profile.winRate.toFixed(1)}%</td>
                        </tr>
                        <tr style="border-bottom:1px solid #f0f0f0;">
                            <td style="padding:6px 8px;">Expected Return</td>
                            <td style="padding:6px 8px; text-align:right; font-weight:bold;">${profile.mean.toFixed(2)}%</td>
                        </tr>
                        <tr style="border-bottom:1px solid #f0f0f0;">
                            <td style="padding:6px 8px;">Worst Drop</td>
                            <td style="padding:6px 8px; text-align:right; font-weight:bold; color: var(--danger)">${profile.min.toFixed(2)}%</td>
                        </tr>
                        <tr>
                            <td style="padding:6px 8px;">Best Gain</td>
                            <td style="padding:6px 8px; text-align:right; font-weight:bold; color: var(--success)">${profile.max.toFixed(2)}%</td>
                        </tr>
                    </table>
                </div>
            </div>
        `;
    } catch (e) {
        console.error(e);
        container.innerHTML = '<p>Error loading data</p>';
    }
};

window.removeStock = (btn, stockSymbol) => {
    // Uncheck in sidebar
    const checkbox = document.querySelector(`input[name="stock"][value="${stockSymbol}"]`);
    if (checkbox) checkbox.checked = false;
    
    // Update State
    const state = loadState();
    state.stocks = state.stocks.filter(s => s !== stockSymbol);
    saveState(state);
    
    // Rerender
    if (window.triggerUpdate) {
        window.triggerUpdate();
    }
};

window.removePanel = (btn) => {
    const li = btn.closest('li');
    if (!li) return;
    
    const section = li.querySelector('.chart-canvas');
    if (section && section.id) {
        // e.g. chart-TCS-roc_12345
        const parts = section.id.split('-');
        if (parts.length >= 3) {
            const instanceId = parts.slice(2).join('-');
            
            // Save state
            const state = loadState();
            state.panels = state.panels.filter(p => p.instanceId !== instanceId);
            saveState(state);
            renderCharts(state);
        }
    }
    
    if (globalChartObserver && section) {
        globalChartObserver.unobserve(section);
    }
    li.remove();
};

window.toggleDocs = (btn, stockSymbol, derivId) => {
    const chart = document.getElementById(`chart-${stockSymbol}-${derivId}`);
    const docs = document.getElementById(`docs-${stockSymbol}-${derivId}`);
    
    if (!chart || !docs) {
        console.error("Missing chart or docs container for", stockSymbol, derivId);
        return;
    }
    
    const isDocsVisible = docs.style.display === 'block';
    
    if (isDocsVisible) {
        docs.style.display = 'none';
        chart.style.display = 'block';
        btn.style.background = '';
    } else {
        chart.style.display = 'none';
        docs.style.display = 'block';
        btn.style.background = 'var(--bg-hover)';
    }
};

window.toggleOverlayInput = (checkbox) => {
    const row = checkbox.closest('.layer-item') || checkbox.closest('div');
    const container = row.querySelector('.layer-controls') || row.querySelector('.overlay-period-container');
    if (!container) return;
    const input = container.querySelector('.overlay-period-input');
    const colorPicker = container.querySelector('.overlay-color-picker');
    
    if (checkbox.checked) {
        input.disabled = false;
        if (colorPicker) colorPicker.disabled = false;
        container.style.opacity = '1';
        if (!input.value) input.value = '20'; // default
    } else {
        input.disabled = true;
        if (colorPicker) colorPicker.disabled = true;
        container.style.opacity = '0.5';
    }
    window.updateOverlayFromDropdown(input);
};

window.updateOverlayFromDropdown = (elem) => {
    if (typeof event !== 'undefined' && event && event.stopPropagation) {
        event.stopPropagation();
    }
    
    const rowDivForData = elem.closest('.layer-item') || elem.closest('div').parentElement;
    const dataInput = rowDivForData.querySelector('.overlay-period-input') || elem;
    
    const stockSymbol = dataInput.dataset.stock;
    const panelId = dataInput.dataset.panel;
    const container = document.getElementById(`chart-${stockSymbol}-${panelId}`);
    if (!container || !container._chartInstance || !container._mainData) return;

    if (container._overlaySeriesGroup) {
        container._overlaySeriesGroup.forEach(grp => {
            try { container._chartInstance.removeSeries(grp.series); } catch (e) { console.warn('Could not remove series', e); }
        });
        container._overlaySeriesGroup = [];
    } else {
        container._overlaySeriesGroup = [];
    }

    const dropdown = elem.closest('.layer-content') || elem.closest('.dropdown-menu');
    if (!dropdown) return;
    const checkedBoxes = dropdown.querySelectorAll('.overlay-checkbox:checked');
    
    // We do NOT return early if length is 0, because we need to save the empty array to state!

    const data = container._mainData;
    const COLORS = ['#fbc02d', '#ff5252', '#448aff', '#69f0ae', '#e040fb', '#1de9b6'];
    let colorIdx = 0;

    checkedBoxes.forEach(box => {
        const type = box.value;
        const rowDiv = box.closest('.layer-item') || box.closest('div');
        const containerDiv = rowDiv.querySelector('.layer-controls') || rowDiv.querySelector('.overlay-period-container');
        if (!containerDiv) return;
        const input = containerDiv.querySelector('.overlay-period-input');
        const colorPicker = containerDiv.querySelector('.overlay-color-picker');
        if (!input || !input.value) return;

        const baseColor = colorPicker ? colorPicker.value : COLORS[colorIdx % COLORS.length];
        const periods = input.value.split(',').map(p => parseInt(p.trim())).filter(p => !isNaN(p) && p > 0);

        periods.forEach((period, pIdx) => {
            let overlayData = [];

            if (type === 'sma') {
                for (let i = 0; i < data.length; i++) {
                    if (i < period - 1) {
                        overlayData.push({ time: data[i].time, value: null });
                        continue;
                    }
                    let sum = 0;
                    for (let j = i - period + 1; j <= i; j++) {
                        sum += data[j].close !== undefined ? data[j].close : data[j].value;
                    }
                    overlayData.push({ time: data[i].time, value: sum / period });
                }
            } else if (type === 'wma') {
                const weightSum = (period * (period + 1)) / 2;
                for (let i = 0; i < data.length; i++) {
                    if (i < period - 1) {
                        overlayData.push({ time: data[i].time, value: null });
                        continue;
                    }
                    let sum = 0;
                    let w = 1;
                    for (let j = i - period + 1; j <= i; j++) {
                        const val = data[j].close !== undefined ? data[j].close : data[j].value;
                        sum += val * w;
                        w++;
                    }
                    overlayData.push({ time: data[i].time, value: sum / weightSum });
                }
            } else if (type === 'linreg') {
                for (let i = 0; i < data.length; i++) {
                    if (i < period - 1) {
                        overlayData.push({ time: data[i].time, value: null });
                        continue;
                    }
                    let sumX = 0, sumY = 0, sumXY = 0, sumX2 = 0;
                    for (let j = 0; j < period; j++) {
                        const idxData = i - period + 1 + j;
                        const y = data[idxData].close !== undefined ? data[idxData].close : data[idxData].value;
                        const x = j;
                        sumX += x;
                        sumY += y;
                        sumXY += x * y;
                        sumX2 += x * x;
                    }
                    const slope = (period * sumXY - sumX * sumY) / (period * sumX2 - sumX * sumX);
                    const intercept = (sumY - slope * sumX) / period;
                    const endPoint = slope * (period - 1) + intercept;
                    overlayData.push({ time: data[i].time, value: endPoint });
                }
            }

            overlayData = overlayData.filter(d => d.value !== null && !isNaN(d.value));

            if (overlayData.length > 0) {
                // First period gets the dropdown color, subsequent periods get auto-colors so they don't blend together
                const seriesColor = (pIdx === 0) ? baseColor : COLORS[colorIdx % COLORS.length];
                
                const series = container._chartInstance.addSeries(LightweightCharts.LineSeries, {
                    color: seriesColor,
                    lineWidth: 2,
                    priceScaleId: 'left',
                    lineStyle: 0
                });
                series.setData(overlayData);
                container._overlaySeriesGroup.push({ series, name: `${type.toUpperCase()} ${period}` });
                colorIdx++;
            }
        });
    });

    // Save to state
    const state = loadState();
    state.overlays = state.overlays || {};
    state.overlays[stockSymbol] = state.overlays[stockSymbol] || {};
    state.overlays[stockSymbol][panelId] = [];
    
    checkedBoxes.forEach(box => {
        const type = box.value;
        const rowDiv = box.closest('div');
        const containerDiv = rowDiv.querySelector('.overlay-period-container');
        const input = containerDiv.querySelector('.overlay-period-input');
        const colorPicker = containerDiv.querySelector('.overlay-color-picker');
        if (!input.value) return;
        state.overlays[stockSymbol][panelId].push({ type, period: input.value, color: colorPicker ? colorPicker.value : undefined });
    });
    
    saveState(state);
};

window.toggleColorMenu = (btn, stockSymbol, panelId) => {
    let menu = document.getElementById(`color-menu-${stockSymbol}-${panelId}`);
    if (!menu) {
        menu = document.createElement('div');
        menu.id = `color-menu-${stockSymbol}-${panelId}`;
        menu.className = 'dropdown-menu';
        menu.style.position = 'absolute';
        menu.style.top = '100%';
        menu.style.right = '0';
        menu.style.padding = '12px';
        menu.style.width = 'max-content';
        menu.style.minWidth = '150px';
        menu.style.zIndex = '300';
        btn.parentElement.appendChild(menu);
    }

    if (menu.style.display === 'block') {
        menu.style.display = 'none';
        return;
    }
    
    // Close other open color menus
    document.querySelectorAll('.dropdown-menu[id^="color-menu-"]').forEach(m => m.style.display = 'none');
    
    const container = document.getElementById(`chart-${stockSymbol}-${panelId}`);
    if (!container) return;

    let html = '<h4 style="margin:0 0 10px 0; font-size:12px; color:var(--text-muted);">Line Colors</h4>';

    if (container._mainSeries && container._mainSeries.options().color) {
        html += `<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <label style="font-size:11px; margin-right:10px;">Line Plot</label>
            <input type="color" value="${container._mainSeries.options().color}" onchange="window.updateSeriesColor('${stockSymbol}', '${panelId}', 'main', 0, this.value)" style="cursor:pointer; width:24px; height:24px; padding:0; border:none; border-radius:4px;">
        </div>`;
    }

    if (container._derivSeriesGroup) {
        container._derivSeriesGroup.forEach((grp, i) => {
            html += `<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <label style="font-size:11px; margin-right:10px;">${grp.name}</label>
                <input type="color" value="${grp.series.options().color}" onchange="window.updateSeriesColor('${stockSymbol}', '${panelId}', 'deriv', ${i}, this.value)" style="cursor:pointer; width:24px; height:24px; padding:0; border:none; border-radius:4px;">
            </div>`;
        });
    }

    if (container._overlaySeriesGroup) {
        container._overlaySeriesGroup.forEach((grp, i) => {
            html += `<div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <label style="font-size:11px; margin-right:10px;">${grp.name}</label>
                <input type="color" value="${grp.series.options().color}" onchange="window.updateSeriesColor('${stockSymbol}', '${panelId}', 'overlay', ${i}, this.value)" style="cursor:pointer; width:24px; height:24px; padding:0; border:none; border-radius:4px;">
            </div>`;
        });
    }

    if (html === '<h4 style="margin:0 0 10px 0; font-size:12px; color:var(--text-muted);">Line Colors</h4>') {
        html += '<span style="font-size:11px; color:var(--text-muted);">No customizable lines active</span>';
    }

    menu.innerHTML = html;
    menu.style.display = 'block';
};

window.updateSeriesColor = (stockSymbol, panelId, type, idx, color) => {
    const container = document.getElementById(`chart-${stockSymbol}-${panelId}`);
    if (!container) return;

    if (type === 'main' && container._mainSeries) {
        container._mainSeries.applyOptions({ color });
    } else if (type === 'deriv' && container._derivSeriesGroup && container._derivSeriesGroup[idx]) {
        container._derivSeriesGroup[idx].series.applyOptions({ color });
    } else if (type === 'overlay' && container._overlaySeriesGroup && container._overlaySeriesGroup[idx]) {
        container._overlaySeriesGroup[idx].series.applyOptions({ color });
    }
};

// --- INITIALIZATION ---
document.addEventListener('DOMContentLoaded', async () => {
    // Populate UI options
    const tickerContainer = document.getElementById('ticker-list-container');
    const tickerFrag = document.createDocumentFragment();
    TICKERS.forEach(stock => {
        const label = document.createElement('label');
        label.innerHTML = `<input type="checkbox" name="stock" value="${stock.symbol}"> ${stock.name}`;
        tickerFrag.appendChild(label);
    });
    tickerContainer.appendChild(tickerFrag);

    const derivForm = document.getElementById('dropdown-derivatives');
    
    // Inject Group Header for 1st Order
    const header1 = document.createElement('div');
    header1.style.cssText = 'padding: 4px 12px; font-weight: bold; background: var(--bg-surface); font-size: 10px; color: var(--text-muted); margin-top: 4px;';
    header1.textContent = '1ST ORDER';
    derivForm.appendChild(header1);
    
    DERIVATIVES_CONFIG.filter(d => d.category === '1st_order').forEach(deriv => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'drawer-btn';
        btn.style.cssText = 'width: 100%; text-align: left; padding: 6px 12px; margin-bottom: 2px; background: none; border: none; color: var(--text-color); cursor: pointer; border-radius: 4px;';
        btn.title = `${deriv.what_is_it}

Calc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
        btn.innerHTML = `+ Add ${deriv.name}`;
        btn.onclick = () => window.addPanelInstance(deriv.id);
        
        btn.addEventListener('mouseenter', () => btn.style.background = 'var(--bg-surface)');
        btn.addEventListener('mouseleave', () => btn.style.background = 'none');
        
        derivForm.appendChild(btn);
    });

    // Inject Group Header for 2nd Order
    const header2 = document.createElement('div');
    header2.style.cssText = 'padding: 4px 12px; font-weight: bold; background: var(--bg-surface); font-size: 10px; color: var(--text-muted); margin-top: 4px;';
    header2.textContent = '2ND ORDER';
    derivForm.appendChild(header2);
    
    DERIVATIVES_CONFIG.filter(d => d.category === '2nd_order').forEach(deriv => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'drawer-btn';
        btn.style.cssText = 'width: 100%; text-align: left; padding: 6px 12px; margin-bottom: 2px; background: none; border: none; color: var(--text-color); cursor: pointer; border-radius: 4px;';
        btn.title = `${deriv.what_is_it}

Calc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
        btn.innerHTML = `+ Add ${deriv.name}`;
        btn.onclick = () => window.addPanelInstance(deriv.id);
        
        btn.addEventListener('mouseenter', () => btn.style.background = 'var(--bg-surface)');
        btn.addEventListener('mouseleave', () => btn.style.background = 'none');
        
        derivForm.appendChild(btn);
    });

    // Inject Group Header for 3rd Order
    const header3 = document.createElement('div');
    header3.style.cssText = 'padding: 4px 12px; font-weight: bold; background: var(--bg-surface); font-size: 10px; color: var(--text-muted); margin-top: 4px;';
    header3.textContent = '3RD ORDER';
    derivForm.appendChild(header3);
    
    DERIVATIVES_CONFIG.filter(d => d.category === '3rd_order').forEach(deriv => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'drawer-btn';
        btn.style.cssText = 'width: 100%; text-align: left; padding: 6px 12px; margin-bottom: 2px; background: none; border: none; color: var(--text-color); cursor: pointer; border-radius: 4px;';
        btn.title = `${deriv.what_is_it}

Calc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
        btn.innerHTML = `+ Add ${deriv.name}`;
        btn.onclick = () => window.addPanelInstance(deriv.id);
        
        btn.addEventListener('mouseenter', () => btn.style.background = 'var(--bg-surface)');
        btn.addEventListener('mouseleave', () => btn.style.background = 'none');
        
        derivForm.appendChild(btn);
    });

    // Inject Group Header for Profile
    const headerProfile = document.createElement('div');
    headerProfile.style.cssText = 'padding: 4px 12px; font-weight: bold; background: var(--bg-surface); font-size: 10px; color: var(--text-muted); margin-top: 4px;';
    headerProfile.textContent = 'PROFILE';
    derivForm.appendChild(headerProfile);
    
    DERIVATIVES_CONFIG.filter(d => d.category === 'profile').forEach(deriv => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'drawer-btn';
        btn.style.cssText = 'width: 100%; text-align: left; padding: 6px 12px; margin-bottom: 2px; background: none; border: none; color: var(--text-color); cursor: pointer; border-radius: 4px;';
        btn.title = `${deriv.what_is_it}

Calc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
        btn.innerHTML = `+ Add ${deriv.name}`;
        btn.onclick = () => window.addPanelInstance(deriv.id);
        
        btn.addEventListener('mouseenter', () => btn.style.background = 'var(--bg-surface)');
        btn.addEventListener('mouseleave', () => btn.style.background = 'none');
        
        derivForm.appendChild(btn);
    });

    const triggerUpdate = async () => {
        const scrollPos = window.scrollY;
        const newState = gatherStateFromUI();
        saveState(newState);
        await renderCharts(newState);
        window.scrollTo(0, scrollPos);
    };
    
    window.triggerUpdate = triggerUpdate;
    window.addPanelInstance = async (derivId) => {
        const state = loadState();
        state.panels = state.panels || [];
        state.panels.push({ instanceId: derivId + '_' + Math.floor(Math.random() * 1000000), derivId });
        saveState(state);
        await renderCharts(state);
    };

    wireBulkActions(triggerUpdate);

    // Auto-update on any selection change
    document.querySelectorAll('header form').forEach(form => {
        form.addEventListener('change', triggerUpdate);
    });

    document.getElementById('main-chart-container').addEventListener('change', async (e) => {
        if (e.target.classList.contains('lookback-input')) {
            const derivId = e.target.getAttribute('data-deriv');
            const stockSymbol = e.target.getAttribute('data-stock');
            const vals = e.target.value.split(',').map(v => {
                const trimmed = v.trim();
                if (trimmed.includes(':')) return trimmed;
                return parseInt(trimmed);
            }).filter(v => typeof v === 'string' || !isNaN(v));
            if (vals.length > 0) {
                const state = loadState();
                state.lookbacks = state.lookbacks || {};
                state.lookbacks[stockSymbol] = state.lookbacks[stockSymbol] || {};
                state.lookbacks[stockSymbol][derivId] = vals;
                saveState(state);
                await renderCharts(state);
            }
        } else if (e.target.classList.contains('plot-input')) {
            const stock = e.target.getAttribute('data-stock');
            const state = loadState();
            state.plots = state.plots || {};
            state.plots[stock] = e.target.value;
            saveState(state);
            await renderCharts(state);
        } else if (e.target.classList.contains('timeframe-input')) {
            const stock = e.target.getAttribute('data-stock');
            const state = loadState();
            state.timeframes = state.timeframes || {};
            state.timeframes[stock] = e.target.value;
            saveState(state);
            await renderCharts(state);
        }
    });

    // Drawer Logic
    const brandToggle = document.getElementById('brand-toggle');
    const closeDrawerBtn = document.getElementById('close-drawer');
    const drawerBackdrop = document.getElementById('drawer-backdrop');

    const openDrawer = () => document.body.classList.add('drawer-open');
    const closeDrawer = () => document.body.classList.remove('drawer-open');

    if (brandToggle) brandToggle.addEventListener('click', openDrawer);
    if (closeDrawerBtn) closeDrawerBtn.addEventListener('click', closeDrawer);
    if (drawerBackdrop) drawerBackdrop.addEventListener('click', closeDrawer);

    // Workspace Management Logic
    const loadTemplates = async () => {
        try {
            const res = await fetch('/api/workspaces');
            const files = await res.json();
            const container = document.getElementById('template-list-container');
            if (!container) return;
            container.innerHTML = files.filter(f => f !== 'autosave').map(f => `
                <li style="display:flex; justify-content:space-between; align-items:center;">
                    <button class="workspace-btn" data-file="${f}" style="flex-grow:1; text-align:left; background:transparent; border:none; color:inherit; cursor:pointer;">${f}</button>
                    <button data-delete="${f}" class="btn-icon danger delete-workspace" style="display:none; padding: 2px 6px; font-size:10px;">✕</button>
                </li>
            `).join('');
            
            // Hover effects
            container.querySelectorAll('li').forEach(li => {
                li.addEventListener('mouseenter', () => li.querySelector('.delete-workspace').style.display = 'block');
                li.addEventListener('mouseleave', () => li.querySelector('.delete-workspace').style.display = 'none');
            });
            
            // Delete handler
            container.querySelectorAll('.delete-workspace').forEach(btn => {
                btn.addEventListener('click', async (e) => {
                    const file = e.target.getAttribute('data-delete');
                    if(confirm('Delete workspace: ' + file + '?')) {
                        await fetch('/api/workspaces?name=' + file, { method: 'DELETE' });
                        loadTemplates(); // reload UI
                    }
                });
            });

            container.querySelectorAll('.workspace-btn').forEach(btn => {
                btn.addEventListener('click', async (e) => {
                    const file = e.target.getAttribute('data-file');
                    const res = await fetch(`/api/workspaces?name=${file}`);
                    const state = await res.json();
                    sessionStorage.setItem(STATE_KEY, JSON.stringify(state));
                    window.ACTIVE_WORKSPACE = file;
                    sessionStorage.setItem('active_workspace', file);
                    switchAppMode('charting');
                    applyStateToUI(state);
                    renderCharts(state);
                    closeDrawer();
                });
            });
        } catch (err) {
            console.error('Error loading templates', err);
        }
    };

    document.getElementById('btn-workspace-new')?.addEventListener('click', async () => {
        // Calculate next Untitled index
        let nextIndex = 1;
        try {
            const res = await fetch('/api/workspaces');
            const files = await res.json();
            const untitledFiles = files.filter(f => f.startsWith(window.APP_CONFIG.DEFAULT_WORKSPACE_NAME + '_'));
            if (untitledFiles.length > 0) {
                const indices = untitledFiles.map(f => parseInt(f.replace(window.APP_CONFIG.DEFAULT_WORKSPACE_NAME + '_', ''))).filter(n => !isNaN(n));
                if (indices.length > 0) nextIndex = Math.max(...indices) + 1;
            }
        } catch (e) {}

        const suggestedName = `${window.APP_CONFIG.DEFAULT_WORKSPACE_NAME}_${nextIndex}`;
        const name = prompt('Create new workspace:', suggestedName);
        
        if (name) {
            window.ACTIVE_WORKSPACE = name;
            sessionStorage.setItem('active_workspace', name);
            const pId1 = 'profile_direction_' + Math.floor(Math.random() * 1000000);
            const pId2 = 'profile_amplitude_' + Math.floor(Math.random() * 1000000);
            const pId3 = 'profile_rhythm_' + Math.floor(Math.random() * 1000000);
            const pId4 = 'profile_regularity_' + Math.floor(Math.random() * 1000000);
            const emptyState = { 
                timeframes: { 'TCS': 'daily' }, 
                stocks: ['TCS'], 
                panels: [], 
                lookbacks: { 'TCS': { [pId1]: [20], [pId2]: [20], [pId3]: [20], [pId4]: [20] } },
                plots: { 'TCS': 'line' },
                overlays: {},
                markers: {}
            };
            sessionStorage.setItem(STATE_KEY, JSON.stringify(emptyState));
            // Save to server immediately to create the file
            await fetch(`/api/workspaces?name=${name}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(emptyState)
            });
            
            applyStateToUI(emptyState);
            renderCharts(emptyState);
            loadTemplates();
            closeDrawer();
        }
    });

    document.getElementById('btn-workspace-export')?.addEventListener('click', async () => {
        const name = prompt('Enter a name for this workspace template:');
        if (name) {
            const state = loadState();
            await fetch(`/api/workspaces?name=${name}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(state)
            });
            loadTemplates();
            alert(`Workspace "${name}" saved successfully!`);
        }
    });

    // Load initial state from server and render
    try {
        const response = await fetch(`/api/workspaces?name=${window.ACTIVE_WORKSPACE}`);
        if (response.ok) {
            const serverState = await response.json();
            sessionStorage.setItem(STATE_KEY, JSON.stringify(serverState));
        }
    } catch (err) {
        console.warn('Could not load autosave from server, falling back to local defaults.');
    }

    const initialState = loadState();
    applyStateToUI(initialState);
    renderCharts(initialState);
    loadTemplates();
});

// --- MARKERS SYSTEM ---
window.buildUnifiedInspector = function(stockSymbol, state) {
    const tf = (state.timeframes && state.timeframes[stockSymbol]) || 'weekly';
    const plotType = (state.plots && state.plots[stockSymbol]) || 'candle';
    const markers = (state.markers && state.markers[stockSymbol]) || [];
    
    let html = `
    <aside class="sidebar" style="width:100%; border:none; padding:0; display:flex; flex-direction:column; height:100%;">
      <section class="panel" id="panel-${stockSymbol}" aria-label="${stockSymbol} panel" style="flex:1; overflow-y:auto;">
        <header class="panel-header" onclick="togglePanel('panel-${stockSymbol}')" style="background:var(--panel-header-bg); padding:0.5rem; display:flex; justify-content:space-between; align-items:center; cursor:pointer;">
          <h2 style="font-size:0.8rem; font-weight:600; color:var(--text-light); margin:0;">${stockSymbol} Settings</h2>
          <button type="button" aria-label="Collapse panel" style="background:none; border:none; color:inherit; font-size:0.6rem; cursor:pointer;" onclick="event.stopPropagation(); togglePanel('panel-${stockSymbol}')">▼</button>
        </header>
        <nav class="layer-tree" aria-label="Layer tree for ${stockSymbol}">
          <ul style="list-style:none; padding:0; margin:0;">
            
            <!-- Price Layer -->
            <li data-type="layer" class="layer-item" onclick="window.toggleLayerClass(this)">Price layer</li>
            
            <li data-type="plot" class="child-of-layer">
              Timeframe 
              <select class="inspector-input timeframe-input compact" data-stock="${stockSymbol}" style="margin-left:auto; width:80px; font-size:0.65rem;">
                  <option value="daily" ${tf === 'daily' ? 'selected' : ''}>Daily</option>
                  <option value="weekly" ${tf === 'weekly' ? 'selected' : ''}>Weekly</option>
                  <option value="monthly" ${tf === 'monthly' ? 'selected' : ''}>Monthly</option>
              </select>
            </li>
            <li data-type="plot" class="child-of-layer">
              Plot Type 
              <select class="inspector-input plot-input compact" data-stock="${stockSymbol}" style="margin-left:auto; width:80px; font-size:0.65rem;">
                  <option value="candle" ${plotType === 'candle' ? 'selected' : ''}>Candle</option>
                  <option value="line" ${plotType === 'line' ? 'selected' : ''}>Line</option>
              </select>
            </li>
            
            <!-- Overlays within Price Layer -->
    `;
    
    ['sma', 'wma', 'linreg'].forEach(type => {
        const colors = { sma: '#fbc02d', wma: '#ff5252', linreg: '#448aff' };
        const names = { sma: 'SMA', wma: 'WMA', linreg: 'LinReg' };
        const existing = (state.overlays && state.overlays[stockSymbol] && state.overlays[stockSymbol]['price']) ? state.overlays[stockSymbol]['price'].find(o => o.type === type) : null;
        const isChecked = existing ? 'checked' : '';
        const val = existing ? existing.period : '';
        
        html += `
            <li data-type="overlay" class="child-of-layer">
              ${names[type]}
              <div style="display:flex; gap:4px; margin-left:auto; align-items:center;">
                  <input type="checkbox" class="overlay-checkbox" value="${type}" onchange="window.toggleOverlayInput(this)" ${isChecked} aria-label="Toggle ${names[type]}">
                  <input type="color" class="overlay-color-picker" value="${existing && existing.color ? existing.color : colors[type]}" onchange="window.updateOverlayFromDropdown(this)" style="width:16px;height:16px;border:none;padding:0;cursor:pointer;">
                  <input type="number" class="inspector-input overlay-period-input" data-stock="${stockSymbol}" data-panel="price" data-type="${type}" value="${val}" placeholder="Per" onchange="window.updateOverlayFromDropdown(this)" style="width:40px; font-size:0.65rem; padding:1px;">
              </div>
            </li>
        `;
    });
    
    html += `
            <!-- Market Structure Layer -->
            <li data-type="layer" class="layer-item" onclick="window.toggleLayerClass(this)" style="margin-top:4px;">Market Structure layer</li>
            
            <li data-type="marker" class="child-of-layer" style="padding:4px 8px; justify-content:center;">
              <select class="inspector-input compact" style="width:100%; font-size:0.65rem;" onchange="window.applyMarkerTemplate(this, '${stockSymbol}', 'price')">
                  <option value="">+ Add Template...</option>
                  <option value='{"derivId":"pivot_zigzag", "operator":">", "val":0, "shape":"arrowDown", "overrideLookback":"1:1:0"}'>Pivot ZigZag - Minor (1:1)</option>
                  <option value='{"derivId":"pivot_zigzag", "operator":">", "val":0, "shape":"arrowDown", "overrideLookback":"5:5:0"}'>Pivot ZigZag - Major (5:5)</option>
                  <option value='{"derivId":"swing_trendlines", "operator":"bounce", "val":3, "shape":"arrowUp"}'>Swing Trendlines (Bounce)</option>
                  <option value='{"derivId":"swing_trendlines", "operator":"breakout", "val":3, "shape":"arrowDown"}'>Swing Trendlines (Breakout)</option>
              </select>
            </li>
    `;
    
    markers.forEach((r, idx) => {
        const isPivot = r.derivId === 'pivot_zigzag';
        const isTrendline = r.derivId === 'swing_trendlines';
        
        const opId = `m-upd-op-${stockSymbol}-${r.index !== undefined ? r.index : idx}`;
        const valId = `m-upd-val-${stockSymbol}-${r.index !== undefined ? r.index : idx}`;
        const shapeId = `m-upd-shape-${stockSymbol}-${r.index !== undefined ? r.index : idx}`;
        const lbId = `m-upd-lb-${stockSymbol}-${r.index !== undefined ? r.index : idx}`;
        const trueIdx = r.index !== undefined ? r.index : idx;
        
        if (isPivot) {
            let parsedLbL = 5, parsedLbR = 5;
            if (r.overrideLookback) {
                const parts = String(r.overrideLookback).split(':');
                parsedLbL = parseInt(parts[0]) || 5;
                parsedLbR = parseInt(parts[1]) || parsedLbL;
            }
            html += `
                <li data-type="marker" class="child-of-layer" style="font-weight:bold; color:var(--text-light); border-top:1px dashed #2d3748; margin-top:2px;">
                  Pivot ZigZag
                  <button onclick="window.removeMarkerRule('${stockSymbol}', ${trueIdx})" style="background:none; border:none; color:#ef4444; cursor:pointer; margin-left:auto;">✖</button>
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  Mode
                  <select id="${opId}" style="margin-left:auto; font-size:0.65rem;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                      <option value=">" ${r.operator === '>' ? 'selected' : ''}>Highs</option>
                      <option value="<" ${r.operator === '<' ? 'selected' : ''}>Lows</option>
                      <option value="both" ${r.operator === 'both' ? 'selected' : ''}>Both</option>
                  </select>
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  Left Bars
                  <input type="number" id="${lbId}-L" value="${parsedLbL}" style="margin-left:auto; width:40px; font-size:0.65rem;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  Right Bars
                  <input type="number" id="${lbId}-R" value="${parsedLbR}" style="margin-left:auto; width:40px; font-size:0.65rem;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  ZigZag Line
                  <input type="checkbox" id="m-upd-zz-${stockSymbol}-${trueIdx}" ${r.drawZigZag ? 'checked' : ''} style="margin-left:auto;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                </li>
                <input type="hidden" id="${valId}" value="0">
                <input type="hidden" id="${shapeId}" value="arrowDown">
            `;
        } else if (isTrendline) {
            html += `
                <li data-type="marker" class="child-of-layer" style="font-weight:bold; color:var(--text-light); border-top:1px dashed #2d3748; margin-top:2px;">
                  Swing Trendlines
                  <button onclick="window.removeMarkerRule('${stockSymbol}', ${trueIdx})" style="background:none; border:none; color:#ef4444; cursor:pointer; margin-left:auto;">✖</button>
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  Mode
                  <select id="${opId}" style="margin-left:auto; font-size:0.65rem;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                      <option value="bounce" ${r.operator === 'bounce' ? 'selected' : ''}>Bounce</option>
                      <option value="breakout" ${r.operator === 'breakout' ? 'selected' : ''}>Breakout</option>
                  </select>
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  Fractal Size
                  <input type="number" id="${valId}" value="${r.val || 3}" style="margin-left:auto; width:40px; font-size:0.65rem;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                </li>
                <input type="hidden" id="${lbId}" value="">
                <input type="hidden" id="${shapeId}" value="arrowDown">
            `;
        } else {
            html += `
                <li data-type="marker" class="child-of-layer" style="font-weight:bold; color:var(--text-light); border-top:1px dashed #2d3748; margin-top:2px;">
                  Condition: ${r.derivId}
                  <button onclick="window.removeMarkerRule('${stockSymbol}', ${trueIdx})" style="background:none; border:none; color:#ef4444; cursor:pointer; margin-left:auto;">✖</button>
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  Logic
                  <select id="${opId}" style="margin-left:auto; font-size:0.65rem;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                      <option value=">" ${r.operator === '>' ? 'selected' : ''}>&gt;</option>
                      <option value="<" ${r.operator === '<' ? 'selected' : ''}>&lt;</option>
                  </select>
                </li>
                <li data-type="overlay" class="child-of-layer" style="padding-left:1.5rem;">
                  Threshold
                  <input type="number" id="${valId}" value="${r.val !== undefined ? r.val : r.threshold}" step="0.1" style="margin-left:auto; width:40px; font-size:0.65rem;" onchange="window.updateMarkerRule('${stockSymbol}', ${trueIdx}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                </li>
                <input type="hidden" id="${lbId}" value="">
                <input type="hidden" id="${shapeId}" value="arrowDown">
            `;
        }
    });
    
    html += `
          </ul>
        </nav>
      </section>
    </aside>
    `;
    
    window.toggleLayerClass = function(el) {
        el.classList.toggle('collapsed');
        let next = el.nextElementSibling;
        while(next && next.classList.contains('child-of-layer')) {
            next.style.display = el.classList.contains('collapsed') ? 'none' : 'flex';
            next = next.nextElementSibling;
        }
    };
    
    return html;
};


window.addNestedMarker = function(stockSymbol, panelId) {
    const builder = document.getElementById('condition-builder-' + stockSymbol + '-' + panelId);
    if (!builder) return;
    const rows = builder.querySelectorAll('.condition-row');
    const conditions = [];
    rows.forEach(r => {
        const dId = r.querySelector('.cond-deriv').value;
        const op = r.querySelector('.cond-op').value;
        const val = parseFloat(r.querySelector('.cond-val').value);
        if (!isNaN(val)) {
            conditions.push({ derivId: dId, operator: op, threshold: val });
        }
    });
    if (conditions.length === 0) {
        alert('Please add at least one valid condition.');
        return;
    }
    const shape = document.getElementById('marker-shape-' + stockSymbol + '-' + panelId).value;

    const state = loadState();
    if (!state.markers) state.markers = {};
    if (!state.markers[stockSymbol]) state.markers[stockSymbol] = [];
    
    state.markers[stockSymbol].push({
        isNested: true,
        originPanelId: panelId,
        shape: shape,
        conditions: conditions
    });
    
    saveState(state);
    window.applyStateToUI();
    window.refreshMarkers(stockSymbol);
};

window.addMarkerRule = function(stockSymbol, derivId) {
    const op = document.getElementById('marker-op-' + stockSymbol + '-' + derivId).value;
    const val = parseFloat(document.getElementById('marker-val-' + stockSymbol + '-' + derivId).value);
    const shape = document.getElementById('marker-shape-' + stockSymbol + '-' + derivId).value;
    
    if (isNaN(val)) {
        alert('Please enter a valid number for the threshold.');
        return;
    }

    const state = loadState();
    if (!state.markers) state.markers = {};
    if (!state.markers[stockSymbol]) state.markers[stockSymbol] = [];
    
    state.markers[stockSymbol].push({
        derivId: derivId,
        originPanelId: derivId,
        operator: op,
        threshold: val,
        shape: shape
    });
    
    saveState(state);
    window.applyStateToUI();
    window.refreshMarkers(stockSymbol);
};

window.addPivotMarker = function(stockSymbol, panelId = 'price') {
    const idSuffix = (panelId === 'price') ? stockSymbol : (stockSymbol + '-' + panelId);
    const type = document.getElementById('pivot-type-' + idSuffix).value;
    const lb = document.getElementById('pivot-lb-' + idSuffix).value || "5:2:0";
    
    const state = loadState();
    if (!state.markers) state.markers = {};
    if (!state.markers[stockSymbol]) state.markers[stockSymbol] = [];
    
    state.markers[stockSymbol].push({
        derivId: type,
        originPanelId: panelId,
        operator: type === 'pivot_high' ? '>' : '<', // High plots arrowDown natively
        threshold: 0, // Pivot thresholds are 0 relative, not price relative!
        shape: type === 'pivot_high' ? 'arrowDown' : 'arrowUp',
        overrideLookback: lb
    });
    
    saveState(state);
    window.triggerUpdate();
};

window.clearAllMarkers = function(stockSymbol) {
    const state = loadState();
    if (state.markers) {
        state.markers[stockSymbol] = [];
    }
    saveState(state);
    window.applyStateToUI();
    window.refreshMarkers(stockSymbol);
};

window.removeMarkerRule = function(stockSymbol, index) {
    const state = loadState();
    if (state.markers && state.markers[stockSymbol]) {
        state.markers[stockSymbol].splice(index, 1);
        saveState(state);
        window.applyStateToUI();
    window.refreshMarkers(stockSymbol);
    }
};

window.updateMarkerRule = function(stockSymbol, index, opId, valId, shapeId, lbId) {
    const state = loadState();
    if (state.markers && state.markers[stockSymbol] && state.markers[stockSymbol][index]) {
        const rule = state.markers[stockSymbol][index];
        const opSelect = document.getElementById(opId);
        if (opSelect) {
            rule.operator = opSelect.value;
        }
        
        const valInput = document.getElementById(valId);
        if (valInput) {
            const newVal = parseFloat(valInput.value) || 0;
            if (rule.val !== undefined) rule.val = newVal;
            else rule.threshold = newVal;
        }

        const shapeSelect = document.getElementById(shapeId);
        if (shapeSelect) {
            rule.shape = shapeSelect.value;
        }

        if (rule.derivId === 'pivot_zigzag') {
            const lbL = parseInt(document.getElementById(`${lbId}-L`)?.value) || 5;
            const lbR = parseInt(document.getElementById(`${lbId}-R`)?.value) || 5;
            rule.overrideLookback = `${lbL}:${lbR}:0`;
            rule.drawZigZag = document.getElementById(`m-upd-zz-${stockSymbol}-${index}`)?.checked || false;
            rule.showLabels = document.getElementById(`m-upd-lbl-${stockSymbol}-${index}`)?.checked || false;
        } else {
            const lbInput = document.getElementById(lbId);
            if (lbInput) {
                rule.overrideLookback = lbInput.value;
            }
        }

        const tolInput = document.getElementById(`m-upd-tol-${stockSymbol}-${index}`);
        if (tolInput) rule.tol = parseFloat(tolInput.value) || 0.5;

        const expInput = document.getElementById(`m-upd-exp-${stockSymbol}-${index}`);
        if (expInput) rule.maxBars = parseInt(expInput.value) || 100;
        
        saveState(state);
        window.applyStateToUI();
        window.refreshMarkers(stockSymbol);
    }
};

window.clearMarkers = function(stockSymbol, derivId) {
    const state = loadState();
    if (state.markers && state.markers[stockSymbol]) {
        state.markers[stockSymbol] = state.markers[stockSymbol].filter(m => {
            const safeDerivId = m.derivId || '';
            const mPanelId = m.originPanelId || (safeDerivId.startsWith('pivot') ? 'price' : safeDerivId) || 'price';
            return mPanelId !== derivId;
        });
        saveState(state);
        window.applyStateToUI();
    window.refreshMarkers(stockSymbol);
    }
};

window.applyMarkerTemplate = function(selectElement, stockSymbol, derivId) {
    if (!selectElement.value) return;
    const template = JSON.parse(selectElement.value);
    
    const state = loadState();
    if (!state.markers) state.markers = {};
    if (!state.markers[stockSymbol]) state.markers[stockSymbol] = [];
    
    template.originPanelId = derivId;
    state.markers[stockSymbol].push(template);
    
    saveState(state);
    window.applyStateToUI();
    window.refreshMarkers(stockSymbol);
    selectElement.value = ""; 
};

window.renderActiveMarkers = function(stockSymbol) { return; // Replaced by applyStateToUI 

    try {
        const state = loadState();
        const rules = (state.markers && state.markers[stockSymbol]) || [];

        document.querySelectorAll(`[id^="markers-list-${stockSymbol}-"]`).forEach(el => el.innerHTML = '');
        const grouped = {};
        rules.forEach((r, i) => {
            const safeDerivId = r.derivId || '';
            const panelId = r.originPanelId || (safeDerivId.startsWith('pivot') ? 'price' : safeDerivId) || 'price';
            if (!grouped[panelId]) grouped[panelId] = [];
            grouped[panelId].push({ ...r, index: i });
        });
        
        Object.keys(grouped).forEach(panelId => {
            const listDiv = document.getElementById('markers-list-' + stockSymbol + '-' + panelId);
            if (listDiv) {
                const listHtml = grouped[panelId].map(r => {
                    if (r.isNested) return ''; 

                    const opId = `m-upd-op-${stockSymbol}-${r.index}`;
                    const valId = `m-upd-val-${stockSymbol}-${r.index}`;
                    const shapeId = `m-upd-shape-${stockSymbol}-${r.index}`;
                    const lbId = `m-upd-lb-${stockSymbol}-${r.index}`;
                    
                    const isPivot = r.derivId === 'pivot_zigzag';
                    const isTrendline = r.derivId === 'swing_trendlines';

                    const childLiStyle = "padding: 4px 8px 4px 24px; font-size: 11px; color: var(--text-muted, #8b9bb4); display: flex; align-items: center; justify-content: space-between; border-left: 2px solid var(--border-color, #2d3748); margin-left: 8px;";
                    const inputStyle = "background: transparent; border: 1px solid var(--border-color, #2d3748); color: inherit; padding: 2px; font-size: 10px; width: 50px; text-align: right;";
                    const selectStyle = "background: transparent; border: 1px solid var(--border-color, #2d3748); color: inherit; padding: 2px; font-size: 10px; text-align: right;";

                    if (isPivot) {
                        let parsedLbL = 5;
                        let parsedLbR = 5;
                        if (r.overrideLookback) {
                            const parts = String(r.overrideLookback).split(':');
                            parsedLbL = parseInt(parts[0]) || 5;
                            parsedLbR = parseInt(parts[1]) || parsedLbL;
                        }
                        
                        return `
                        <div>
                            <div class="layer-item" style="padding-left:12px; margin-left:8px; border-left: 2px solid #5a9cf8; display:flex; justify-content:space-between; align-items:center;">
                                <span>Pivot Layer</span>
                                <button onclick="window.removeMarkerRule('${stockSymbol}', ${r.index})" style="background:none; border:none; color:#ef4444; cursor:pointer; padding:0 4px;">✖</button>
                            </div>
                            <div style="${childLiStyle}">
                                <span>Mode</span>
                                <select id="${opId}" style="${selectStyle}" onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                                    <option value=">" ${r.operator === '>' ? 'selected' : ''}>Highs</option>
                                    <option value="<" ${r.operator === '<' ? 'selected' : ''}>Lows</option>
                                    <option value="both" ${r.operator === 'both' ? 'selected' : ''}>Both</option>
                                </select>
                            </div>
                            <div style="${childLiStyle}">
                                <span>Left Bars</span>
                                <input type="number" id="${lbId}-L" style="${inputStyle}" value="${parsedLbL}" onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                            </div>
                            <div style="${childLiStyle}">
                                <span>Right Bars</span>
                                <input type="number" id="${lbId}-R" style="${inputStyle}" value="${parsedLbR}" onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                            </div>
                            <div style="${childLiStyle}">
                                <span>ZigZag Line</span>
                                <input type="checkbox" id="m-upd-zz-${stockSymbol}-${r.index}" ${r.drawZigZag ? 'checked' : ''} onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                            </div>
                            <input type="hidden" id="${valId}" value="0">
                            <input type="hidden" id="${shapeId}" value="arrowDown">
                        </div>`;
                    }

                    if (isTrendline) {
                        return `
                        <div>
                            <div class="layer-item" style="padding-left:12px; margin-left:8px; border-left: 2px solid #5a9cf8; display:flex; justify-content:space-between; align-items:center;">
                                <span>Trendlines Layer</span>
                                <button onclick="window.removeMarkerRule('${stockSymbol}', ${r.index})" style="background:none; border:none; color:#ef4444; cursor:pointer; padding:0 4px;">✖</button>
                            </div>
                            <div style="${childLiStyle}">
                                <span>Mode</span>
                                <select id="${opId}" style="${selectStyle}" onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                                    <option value="bounce" ${r.operator === 'bounce' ? 'selected' : ''}>Bounce</option>
                                    <option value="breakout" ${r.operator === 'breakout' ? 'selected' : ''}>Breakout</option>
                                </select>
                            </div>
                            <div style="${childLiStyle}">
                                <span>Fractal Size</span>
                                <input type="number" id="${valId}" style="${inputStyle}" value="${r.val || 3}" onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                            </div>
                            <input type="hidden" id="${lbId}" value="">
                            <input type="hidden" id="${shapeId}" value="arrowDown">
                        </div>`;
                    }
                    
                    return `
                    <div>
                        <div class="layer-item" style="padding-left:12px; margin-left:8px; border-left: 2px solid #5a9cf8; display:flex; justify-content:space-between; align-items:center;">
                            <span>Condition: ${r.derivId}</span>
                            <button onclick="window.removeMarkerRule('${stockSymbol}', ${r.index})" style="background:none; border:none; color:#ef4444; cursor:pointer; padding:0 4px;">✖</button>
                        </div>
                        <div style="${childLiStyle}">
                            <span>Logic</span>
                            <select id="${opId}" style="${selectStyle}" onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                                <option value=">" ${r.operator === '>' ? 'selected' : ''}>&gt;</option>
                                <option value="<" ${r.operator === '<' ? 'selected' : ''}>&lt;</option>
                                <option value="=" ${r.operator === '=' ? 'selected' : ''}>=</option>
                            </select>
                        </div>
                        <div style="${childLiStyle}">
                            <span>Threshold</span>
                            <input type="number" id="${valId}" style="${inputStyle}" value="${r.val !== undefined ? r.val : r.threshold}" step="0.1" onchange="window.updateMarkerRule('${stockSymbol}', ${r.index}, '${opId}', '${valId}', '${shapeId}', '${lbId}')">
                        </div>
                        <input type="hidden" id="${lbId}" value="">
                        <input type="hidden" id="${shapeId}" value="arrowDown">
                    </div>`;

                }).join('');
                
                listDiv.innerHTML = `<div style="display:flex; flex-direction:column; gap:0;">${listHtml}</div>`;
            }
        });
    } catch (err) {
        alert('renderActiveMarkers error: ' + err.message);
    }
};
window.refreshMarkers = function(stockSymbol) {
    try {
        const state = loadState();
        const dataset = window.APP_PRELOADED_DATA ? window.APP_PRELOADED_DATA[stockSymbol] : null;
        const stockCharts = (window.appChartsDict && window.appChartsDict[stockSymbol]) || [];
        
        if (!dataset || stockCharts.length === 0) {
            return;
        }
        
        if (!window._trendlineData) window._trendlineData = {};
        window._trendlineData[stockSymbol] = {};
        
        const markersByPanel = {};
        if (state.markers && state.markers[stockSymbol]) {
            state.markers[stockSymbol].forEach(rule => {
                window.LAST_OP = rule.operator;
                window.LAST_DERIV = rule.derivId;
                let dData = [];
                const targetPanel = rule.originPanelId || 'price';
                
                if (targetPanel === 'price') {
                    dData = dataset.data;
                } else {
                    const derivDataSets = dataset.derivData[targetPanel];
                    if (!derivDataSets || derivDataSets.length === 0) return;
                    let targetDataset = derivDataSets[0];
                    if (rule.overrideLookback && !(rule.derivId && rule.derivId.startsWith('pivot'))) {
                        targetDataset = derivDataSets.find(ds => ds.lookback === rule.overrideLookback) || targetDataset;
                    }
                    dData = targetDataset.data;
                }
                
                if (rule.derivId === 'swing_trendlines') {
                    const lookback = rule.val || 3;
                    const tolPct = (rule.tol || 0.5) / 100.0;
                    const maxBars = rule.maxBars || 100;
                    const breakMode = rule.breakMode || 'close';
                    const slopeFilter = rule.slopeFilter || 'all';

                    let rawPivots = [];
                    for (let i = lookback; i < dData.length - lookback; i++) {
                        let hVal = targetPanel === 'price' ? dData[i].high : dData[i].value;
                        let lVal = targetPanel === 'price' ? dData[i].low : dData[i].value;
                        if (hVal === null || hVal === undefined || lVal === null || lVal === undefined) continue;
                        
                        let isHigh = true, isLow = true;
                        for (let j = 1; j <= lookback; j++) {
                            let compH1 = targetPanel === 'price' ? dData[i-j].high : dData[i-j].value;
                            let compH2 = targetPanel === 'price' ? dData[i+j].high : dData[i+j].value;
                            let compL1 = targetPanel === 'price' ? dData[i-j].low : dData[i-j].value;
                            let compL2 = targetPanel === 'price' ? dData[i+j].low : dData[i+j].value;
                            
                            if (compH1 >= hVal || compH2 >= hVal) isHigh = false;
                            if (compL1 <= lVal || compL2 <= lVal) isLow = false;
                        }
                        if (isHigh) rawPivots.push({ time: dData[i].time, val: hVal, type: 'H', idx: i });
                        if (isLow) rawPivots.push({ time: dData[i].time, val: lVal, type: 'L', idx: i });
                    }
                    
                    let activeLines = [];
                    let finishedLines = [];
                    
                    let lastH = null, prevH = null;
                    let lastL = null, prevL = null;
                    
                    let pivotIdx = 0;
                    for (let i = 0; i < dData.length; i++) {
                        const currentBar = dData[i];
                        
                        // Invalidate expired lines
                        activeLines = activeLines.filter(line => {
                            if (i - line.p2.idx > maxBars) {
                                line.endIdx = i;
                                finishedLines.push(line);
                                return false;
                            }
                            return true;
                        });
                        
                        while (pivotIdx < rawPivots.length && rawPivots[pivotIdx].idx <= i - lookback) {
                            const p = rawPivots[pivotIdx];
                            if (p.type === 'H') {
                                if (lastH && lastH.idx !== p.idx) prevH = lastH;
                                lastH = p;
                                if (prevH && lastH) {
                                    const slope = (lastH.val - prevH.val) / (lastH.idx - prevH.idx);
                                    if (slopeFilter === 'all' || (slopeFilter === 'down' && slope < 0) || (slopeFilter === 'up' && slope > 0)) {
                                        activeLines.push({ type: 'Resistance', p1: prevH, p2: lastH, slope, intercept: prevH.val - slope * prevH.idx, invalidated: false });
                                    }
                                }
                            } else if (p.type === 'L') {
                                if (lastL && lastL.idx !== p.idx) prevL = lastL;
                                lastL = p;
                                if (prevL && lastL) {
                                    const slope = (lastL.val - prevL.val) / (lastL.idx - prevL.idx);
                                    if (slopeFilter === 'all' || (slopeFilter === 'up' && slope > 0) || (slopeFilter === 'down' && slope < 0)) {
                                        activeLines.push({ type: 'Support', p1: prevL, p2: lastL, slope, intercept: prevL.val - slope * prevL.idx, invalidated: false });
                                    }
                                }
                            }
                            pivotIdx++;
                        }
                        
                        for (let j = activeLines.length - 1; j >= 0; j--) {
                            const line = activeLines[j];
                            if (i <= line.p2.idx) continue;
                            
                            const projectedY = line.slope * i + line.intercept;
                            const cClose = targetPanel === 'price' ? currentBar.close : currentBar.value;
                            const cHigh = targetPanel === 'price' ? currentBar.high : currentBar.value;
                            const cLow = targetPanel === 'price' ? currentBar.low : currentBar.value;
                            
                            let isBreakout = false;
                            if (breakMode === 'close') {
                                if (line.type === 'Resistance' && cClose > projectedY) isBreakout = true;
                                if (line.type === 'Support' && cClose < projectedY) isBreakout = true;
                            } else {
                                if (line.type === 'Resistance' && cHigh > projectedY) isBreakout = true;
                                if (line.type === 'Support' && cLow < projectedY) isBreakout = true;
                            }
                            
                            let isBounce = false;
                            if (!isBreakout) {
                                const diffPct = line.type === 'Resistance' ? (projectedY - cHigh)/projectedY : (cLow - projectedY)/projectedY;
                                if (diffPct > 0 && diffPct <= tolPct) isBounce = true;
                            }
                            
                            if (isBreakout && rule.operator === 'breakout') {
                                if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                                markersByPanel[targetPanel].push({ time: currentBar.time, position: line.type === 'Resistance' ? 'belowBar' : 'aboveBar', color: line.type === 'Resistance' ? '#00e676' : '#ff1744', shape: line.type === 'Resistance' ? 'arrowUp' : 'arrowDown', text: 'BREAK' });
                                line.invalidated = true;
                                line.endIdx = i;
                                finishedLines.push(line);
                                activeLines.splice(j, 1);
                                continue;
                            }
                            
                            if (isBounce && rule.operator === 'bounce') {
                                if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                                markersByPanel[targetPanel].push({ time: currentBar.time, position: line.type === 'Support' ? 'belowBar' : 'aboveBar', color: line.type === 'Support' ? '#00e676' : '#ff1744', shape: line.type === 'Support' ? 'arrowUp' : 'arrowDown', text: 'BOUNCE' });
                            }
                            
                            // Default break invalidation even if not looking for breakouts
                            if (isBreakout) {
                                line.invalidated = true;
                                line.endIdx = i;
                                finishedLines.push(line);
                                activeLines.splice(j, 1);
                            }
                        }
                    }
                    
                    activeLines.forEach(line => { line.endIdx = dData.length - 1; finishedLines.push(line); });
                    window._trendlineData[stockSymbol][targetPanel] = finishedLines;
                } else if (rule.derivId && rule.derivId.startsWith('pivot')) {
                    let lookback = 5;
                    let lookahead = 5;
                    let threshold = 0;
                    if (rule.overrideLookback) {
                        const parts = String(rule.overrideLookback).split(':');
                        lookback = parseInt(parts[0]) || 5;
                        lookahead = parseInt(parts[1]) || lookback;
                        threshold = parseFloat(parts[2]) || 0;
                    }

                    let rawPivots = [];
                    for (let i = lookback; i < dData.length - lookahead; i++) {
                        let hVal = targetPanel === 'price' ? dData[i].high : dData[i].value;
                        let lVal = targetPanel === 'price' ? dData[i].low : dData[i].value;
                        if (rule.derivId.includes('close') || rule.derivId === 'pivot_zigzag') {
                            hVal = targetPanel === 'price' ? dData[i].close : dData[i].value;
                            lVal = hVal;
                        }

                        let isHigh = true;
                        let isLow = true;
                        for (let j = 1; j <= lookback; j++) {
                            let compH = targetPanel === 'price' ? dData[i-j].high : dData[i-j].value;
                            let compL = targetPanel === 'price' ? dData[i-j].low : dData[i-j].value;
                            if (rule.derivId.includes('close') || rule.derivId === 'pivot_zigzag') {
                                compH = targetPanel === 'price' ? dData[i-j].close : dData[i-j].value;
                                compL = compH;
                            }
                            if (compH >= hVal) isHigh = false;
                            if (compL <= lVal) isLow = false;
                        }
                        for (let j = 1; j <= lookahead; j++) {
                            let compH = targetPanel === 'price' ? dData[i+j].high : dData[i+j].value;
                            let compL = targetPanel === 'price' ? dData[i+j].low : dData[i+j].value;
                            if (rule.derivId.includes('close') || rule.derivId === 'pivot_zigzag') {
                                compH = targetPanel === 'price' ? dData[i+j].close : dData[i+j].value;
                                compL = compH;
                            }
                            if (compH >= hVal) isHigh = false;
                            if (compL <= lVal) isLow = false;
                        }

                        const lblH = rule.showLabels ? hVal.toFixed(2) : 'H';
                        const lblL = rule.showLabels ? lVal.toFixed(2) : 'L';
                        const shapeH = rule.shape === 'circle' ? 'circle' : 'arrowDown';
                        const shapeL = rule.shape === 'circle' ? 'circle' : 'arrowUp';

                        if (isHigh && (rule.operator === '>' || rule.operator === 'both')) {
                            if (!window.DEBUG_PIVOTS) window.DEBUG_PIVOTS = 0;
                            window.DEBUG_PIVOTS++;
                            if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                            markersByPanel[targetPanel].push({ time: dData[i].time, position: 'aboveBar', color: '#ff1744', shape: shapeH, text: lblH });
                            if (rule.drawZigZag) rawPivots.push({ time: dData[i].time, val: hVal, idx: i, type: 'H' });
                        }
                        if (isLow && (rule.operator === '<' || rule.operator === 'both')) {
                            if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                            markersByPanel[targetPanel].push({ time: dData[i].time, position: 'belowBar', color: '#00e676', shape: shapeL, text: lblL });
                            if (rule.drawZigZag) rawPivots.push({ time: dData[i].time, val: lVal, idx: i, type: 'L' });
                        }
                    }
                    
                    if (rawPivots.length > 0 && rule.drawZigZag) {
                        rawPivots.sort((a, b) => a.idx - b.idx);
                        const points = rawPivots.map(p => ({time: p.time, value: p.val}));
                        if (!window._trendlineData[stockSymbol]) window._trendlineData[stockSymbol] = {};
                        if (!window._trendlineData[stockSymbol][targetPanel]) window._trendlineData[stockSymbol][targetPanel] = [];
                        window._trendlineData[stockSymbol][targetPanel].push({
                            type: 'ZigZag',
                            points: points
                        });
                    }
                } else if (rule.derivId) {
                    for (let i = 0; i < dData.length; i++) {
                        const val = dData[i].value !== undefined ? dData[i].value : (targetPanel === 'price' ? dData[i].close : null);
                        if (val === null) continue;
                        const thresh = rule.threshold !== undefined ? rule.threshold : (rule.val !== undefined ? rule.val : 0);
                        let matched = false;
                        if (rule.operator === '>' && val > thresh) matched = true;
                        if (rule.operator === '<' && val < thresh) matched = true;
                        if (rule.operator === '=' && val === thresh) matched = true;
                        if (matched) {
                            if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                            markersByPanel[targetPanel].push({ time: dData[i].time, position: rule.operator === '>' ? 'aboveBar' : 'belowBar', color: rule.operator === '>' ? '#ff1744' : '#00e676', shape: rule.shape || 'arrowDown' });
                        }
                    }
                }
            });
        }
        

        let alertMsg = 'Markers collected: ';
        Object.keys(markersByPanel).forEach(p => alertMsg += p + '=' + markersByPanel[p].length + ', ');
        console.log('REFRESH MARKERS for ' + stockSymbol + ': ', alertMsg);
        if (state.markers && state.markers[stockSymbol]) {
            console.log('Active rules for ' + stockSymbol + ':', JSON.stringify(state.markers[stockSymbol]));
        } else {
            console.log('No rules found for ' + stockSymbol);
        }
        


        const allPanelsToUpdate = new Set();
        stockCharts.forEach(c => allPanelsToUpdate.add(c.isPrice ? 'price' : c.panelId));
        
        allPanelsToUpdate.forEach(panelId => {
            let targetSeries = null;
            if (panelId === 'price') {
                const chartObj = stockCharts.find(c => c.isPrice);
                if (chartObj) targetSeries = chartObj.series;
            } else {
                const chartObj = stockCharts.find(c => c.panelId === panelId);
                if (chartObj && chartObj.seriesGroup && chartObj.seriesGroup.length > 0) {
                    targetSeries = chartObj.seriesGroup[0].series;
                }
            }
            
            if (targetSeries) {
                const markers = markersByPanel[panelId] || [];
                markers.sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime());
                
                const uniqueMarkers = {};
                markers.forEach(m => { uniqueMarkers[m.time] = m; });
                const uniqueMarkersArray = Object.values(uniqueMarkers);
                if (dataset && dataset.data) {
                    const timeToIndex = {};
                    dataset.data.forEach((d, idx) => timeToIndex[d.time] = idx);
                    uniqueMarkersArray.sort((a, b) => (timeToIndex[a.time] || 0) - (timeToIndex[b.time] || 0));
                }
                
                try {
                    if (typeof LightweightCharts.createSeriesMarkers !== 'undefined') {
                        LightweightCharts.createSeriesMarkers(targetSeries, uniqueMarkersArray);
                    } else if (targetSeries.setMarkers) {
                        if (panelId === 'price' && dataset.data && dataset.data.length > 50) {
                            uniqueMarkersArray.push({
                                time: dataset.data[dataset.data.length - 10].time,
                                position: 'aboveBar',
                                color: '#ff00ff',
                                shape: 'arrowDown',
                                text: 'H'
                            });
                        }
                        targetSeries.setMarkers(uniqueMarkersArray);
                        if (panelId === 'price' && uniqueMarkersArray.length > 0) {
                            // alert('Set ' + uniqueMarkersArray.length + ' markers on price!');
                        }
                        
                        uniqueMarkersArray.forEach(m => {
                            if (m.drawLine && m.val !== undefined) {
                                targetSeries.createPriceLine({
                                    price: m.val,
                                    color: m.color,
                                    lineWidth: 1,
                                    lineStyle: 2,
                                    axisLabelVisible: false,
                                });
                            }
                        });
                    }
                    
                    const chartObj = stockCharts.find(c => c.panelId === panelId || (panelId === 'price' && c.isPrice));
                    if (chartObj && chartObj.chart) {
                        if (chartObj._dynamicTrendlines) {
                            chartObj._dynamicTrendlines.forEach(s => chartObj.chart.removeSeries(s));
                        }
                        chartObj._dynamicTrendlines = [];
                        
                        if (window._trendlineData && window._trendlineData[stockSymbol] && window._trendlineData[stockSymbol][panelId]) {
                            const tLines = window._trendlineData[stockSymbol][panelId];
                            tLines.forEach(line => {
                                const lSeries = chartObj.chart.addSeries(LightweightCharts.LineSeries, {
                                    color: line.type === 'Resistance' ? 'rgba(255, 0, 0, 0.7)' : 'rgba(0, 255, 0, 0.7)',
                                    lineWidth: 2,
                                    lineStyle: line.invalidated ? 2 : 0,
                                    crosshairMarkerVisible: false,
                                    priceLineVisible: false,
                                    autoscaleInfoProvider: () => null
                                });
                                
                                const lineData = [];
                                let dData = dataset.data;
                                if (panelId !== 'price' && dataset.derivData[panelId]) {
                                    dData = dataset.derivData[panelId][0].data;
                                }
                                for (let i = line.p1.idx; i <= line.endIdx; i++) {
                                    lineData.push({ time: dData[i].time, value: line.slope * i + line.intercept });
                                }
                                if (lineData.length > 0) lSeries.setData(lineData);
                                chartObj._dynamicTrendlines.push(lSeries);
                            });
                        }
                    }
                } catch (err) {
                    console.error(`Panel [${panelId}] ERROR: ${err.message}`);
                }
            }
        });
    } catch (globalErr) {
        console.error('refreshMarkers global error:', globalErr);
    }
};
