const markersByPanel = {};
        if (!state.hideMarkers && state.markers && state.markers[stockSymbol]) {
            
            state.markers[stockSymbol].forEach(rule => {
                let dData = [];
                const targetPanel = rule.originPanelId || 'price';
                
                // Get the base data to evaluate against
                if (targetPanel === 'price') {
                    dData = dataset.data; // Use raw OHLC dataset
                } else {
                    const derivDataSets = dataset.derivData[targetPanel];
                    if (!derivDataSets || derivDataSets.length === 0) return;
                    let targetDataset = derivDataSets[0]; // Use primary lookback
                    if (rule.overrideLookback && !(rule.derivId && rule.derivId.startsWith('pivot'))) {
                        targetDataset = derivDataSets.find(ds => ds.lookback === rule.overrideLookback) || targetDataset;
                    }
                    dData = targetDataset.data;
                }
                
                // If rule is a pivot, compute it dynamically over dData
                if (rule.derivId && rule.derivId.startsWith('pivot')) {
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
                        
                        if (hVal === null || hVal === undefined || lVal === null || lVal === undefined) continue;
                        
                        let isHigh = true;
                        let isLow = true;
                        
                        const threshValH = Math.abs(hVal * (threshold / 100));
                        const threshValL = Math.abs(lVal * (threshold / 100));
                        
                        // Check Highs
                        if (rule.derivId.includes('high') || rule.derivId === 'pivot_zigzag' || rule.derivId.includes('close')) {
                            for (let j = 1; j <= Math.max(lookback, lookahead); j++) {
                                if (j <= lookback) {
                                    let compH = targetPanel === 'price' ? ((rule.derivId.includes('close') || rule.derivId === 'pivot_zigzag') ? dData[i-j].close : dData[i-j].high) : dData[i-j].value;
                                    if (compH !== null && compH !== undefined && hVal <= compH + threshValH) isHigh = false;
                                }
                                if (j <= lookahead) {
                                    let compH = targetPanel === 'price' ? ((rule.derivId.includes('close') || rule.derivId === 'pivot_zigzag') ? dData[i+j].close : dData[i+j].high) : dData[i+j].value;
                                    if (compH !== null && compH !== undefined && hVal <= compH + threshValH) isHigh = false;
                                }
                            }
                        } else { isHigh = false; }
                        
                        // Check Lows
                        if (rule.derivId.includes('low') || rule.derivId === 'pivot_zigzag' || rule.derivId.includes('close')) {
                            for (let j = 1; j <= Math.max(lookback, lookahead); j++) {
                                if (j <= lookback) {
                                    let compL = targetPanel === 'price' ? ((rule.derivId.includes('close') || rule.derivId === 'pivot_zigzag') ? dData[i-j].close : dData[i-j].low) : dData[i-j].value;
                                    if (compL !== null && compL !== undefined && lVal >= compL - threshValL) isLow = false;
                                }
                                if (j <= lookahead) {
                                    let compL = targetPanel === 'price' ? ((rule.derivId.includes('close') || rule.derivId === 'pivot_zigzag') ? dData[i+j].close : dData[i+j].low) : dData[i+j].value;
                                    if (compL !== null && compL !== undefined && lVal >= compL - threshValL) isLow = false;
                                }
                            }
                        } else { isLow = false; }
                        
                        if (isHigh) rawPivots.push({ time: dData[i].time, val: hVal, type: 'H' });
                        if (isLow) rawPivots.push({ time: dData[i].time, val: lVal, type: 'L' });
                    }
                    
                    let finalPivots = rawPivots;
                    
                    // Filter for ZigZag paired market structure
                    if (rule.derivId === 'pivot_zigzag' && rawPivots.length > 0) {
                        finalPivots = [];
                        let currentExtreme = rawPivots[0];
                        
                        for (let k = 1; k < rawPivots.length; k++) {
                            let curr = rawPivots[k];
                            
                            // Prevent same-candle H and L collision
                            if (curr.time === currentExtreme.time) {
                                // If same candle has both, prefer the one that continues the alternating structure, 
                                // or just skip the conflicting one if we can't determine.
                                continue; 
                            }
                            
                            if (curr.type === currentExtreme.type) {
                                // If we see consecutive Highs (or Lows) without a flip in between:
                                // We MUST keep only the most extreme one.
                                if (curr.type === 'H' && curr.val >= currentExtreme.val) {
                                    currentExtreme = curr;
                                } else if (curr.type === 'L' && curr.val <= currentExtreme.val) {
                                    currentExtreme = curr;
                                }
                                // If the current is LESS extreme, we simply ignore it and keep looking for a flip.
                            } else {
                                // Type flipped! The previous extreme is confirmed as a structural pivot.
                                finalPivots.push(currentExtreme);
                                currentExtreme = curr;
                            }
                        }
                        finalPivots.push(currentExtreme);
                    }
                    
                    finalPivots.forEach(p => {
                        if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                        markersByPanel[targetPanel].push({
                            time: p.time,
                            position: p.type === 'H' ? 'aboveBar' : 'belowBar',
                            color: p.type === 'H' ? '#ff1744' : '#00e676',
                            shape: p.type === 'H' ? 'arrowDown' : 'arrowUp',
                            text: p.type,
                            val: p.val,
                            drawLine: rule.drawLine
                        });
                    });
                } else if (rule.isNested) {
                    const priceByTime = {};
                    dataset.data.forEach(d => priceByTime[d.time] = d.close);
                    
                    const lookup = (time, derivId) => {
                        if (derivId === 'price') return priceByTime[time];
                        const derivDataSets = dataset.derivData[derivId];
                        if (!derivDataSets || derivDataSets.length === 0) return null;
                        const ds = derivDataSets[0].data.find(d => d.time === time);
                        return ds ? ds.value : null;
                    };
                    
                    dataset.data.forEach((point) => {
                         let allTrue = true;
                         for(let i=0; i<rule.conditions.length; i++) {
                             let cond = rule.conditions[i];
                             let evalVal = lookup(point.time, cond.derivId);
                             if (evalVal === null || evalVal === undefined) { allTrue = false; break; }
                             if (cond.operator === '>' && !(evalVal > cond.threshold)) { allTrue = false; break; }
                             if (cond.operator === '<' && !(evalVal < cond.threshold)) { allTrue = false; break; }
                         }
                         if (allTrue) {
                             if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                             markersByPanel[targetPanel].push({
                                time: point.time,
                                position: rule.shape === 'arrowUp' ? 'belowBar' : 'aboveBar',
                                color: rule.shape === 'arrowUp' ? '#00e676' : '#ff1744',
                                shape: rule.shape,
                                text: rule.shape === 'arrowUp' ? '▲' : '▼'
                             });
                         }
                    });
                } else {
                    // Standard threshold evaluation
                    dData.forEach((point) => {
                        let evalVal = targetPanel === 'price' ? point.close : point.value;
                        if (evalVal === null || evalVal === undefined) return;
                        
                        let triggered = false;
                        if (rule.operator === '>' && evalVal > rule.threshold) triggered = true;
                        if (rule.operator === '<' && evalVal < rule.threshold) triggered = true;
                        
                        if (triggered) {
                            if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
                            markersByPanel[targetPanel].push({
                                time: point.time,
                                position: rule.shape === 'arrowUp' ? 'belowBar' : 'aboveBar',
                                color: rule.shape === 'arrowUp' ? '#00e676' : '#ff1744',
                                shape: rule.shape,
                                text: rule.shape === 'arrowUp' ? '▲' : '▼'
                            });
                        }
                    });
                }
            });
        }
            
        // Add custom backtest trades if they exist for this stock
            if (window.STRATEGY_TRADES && window.STRATEGY_TRADES[stockSymbol]) {
                const trades = window.STRATEGY_TRADES[stockSymbol];
                const activePanels = stockCharts.map(c => c.panelId);
                
                activePanels.forEach(pId => {
                    if (!markersByPanel[pId]) markersByPanel[pId] = [];
                    trades.forEach(t => {
                        // Entry Marker
                        markersByPanel[pId].push({
                            time: t.entry_time, position: 'belowBar', color: '#00e676', shape: 'arrowUp', text: 'BUY'
                        });
                        // Exit Marker
                        markersByPanel[pId].push({
                            time: t.exit_time, position: 'aboveBar', color: t.profit > 0 ? '#ff1744' : '#ff9100', shape: 'arrowDown', text: `SELL ${(t.profit * 100).toFixed(1)}%`
                        });
                    });
                });
            }
            
            // Attach markers to the correct charts
            let debugMsg = `STRATEGY_TRADES Loaded? ${!!window.STRATEGY_TRADES}\n`;
            if (window.STRATEGY_TRADES) debugMsg += `Has ${stockSymbol}? ${!!window.STRATEGY_TRADES[stockSymbol]}\n`;
            
            Object.keys(markersByPanel).forEach(panelId => {
                let targetSeries = null;
                if (panelId === 'price') {
                    targetSeries = currentPriceSeries;
                } else {
                    const chartObj = stockCharts.find(c => c.panelId === panelId);
                    if (chartObj && chartObj.seriesGroup && chartObj.seriesGroup.length > 0) {
                        targetSeries = chartObj.seriesGroup[0].series;
                    }
                }
                
                if (targetSeries) {
                    const markers = markersByPanel[panelId];
                    markers.sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime());
                    
                    const uniqueMarkers = {};
                    markers.forEach(m => { uniqueMarkers[m.time] = m; });
                    const uniqueMarkersArray = Object.values(uniqueMarkers);
                    
                    debugMsg += `Panel [${panelId}] trying to attach ${uniqueMarkersArray.length} markers.\n`;
                    
                    try {
                        if (targetSeries.setMarkers) {
                            targetSeries.setMarkers(uniqueMarkersArray);
                            debugMsg += `Panel [${panelId}] setMarkers SUCCESS\n`;
                            
                            // Draw horizontal lines for structural pivots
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
                        } else if (LightweightCharts.createSeriesMarkers) {
                            const markersPrimitive = LightweightCharts.createSeriesMarkers(targetSeries, uniqueMarkersArray);
                            if (targetSeries.attachPrimitive) {
                                targetSeries.attachPrimitive(markersPrimitive);
                                debugMsg += `Panel [${panelId}] attachPrimitive SUCCESS\n`;
                            }
                        }
                    } catch (err) {
                        debugMsg += `Panel [${panelId}] ERROR: ${err.message}\n`;
                    }
                }
            });
            updateDebugInfo(debugMsg);

        // Sync logic for this stock's charts
        stockCharts.forEach((source) => {
            // Restore previous zoom state if available
            if (window.ACTIVE_RANGES && window.ACTIVE_RANGES[stockSymbol]) {
                setTimeout(() => {
                    source.chart.timeScale().setVisibleLogicalRange(window.ACTIVE_RANGES[stockSymbol]);
                }, 10);
            }

            source.chart.timeScale().subscribeVisibleLogicalRangeChange((range) => {
                if (!range) return;
                window.ACTIVE_RANGES[stockSymbol] = range;
                if (window.debouncedUpdateReturnsProfile) {
                    window.debouncedUpdateReturnsProfile(stockSymbol);
                }
                stockCharts.forEach(target => {
                    if (target.chart !== source.chart) target.chart.timeScale().setVisibleLogicalRange(range);
                });
            });

            source.chart.subscribeCrosshairMove((param) => {
                // Determine if crosshair is actually on chart
                const isOnChart = param.point && param.time && param.point.x >= 0 && param.point.x <= source.container.clientWidth;
                
                if (isOnChart) {
                        if (source.isPrice) {
                            const srcCandle = param.seriesData.get(source.series);
                            if (srcCandle) {
                            // Find current index to get previous close for return calculation
                            const targetData = dataset.data;
                            const idx = targetData.findIndex(d => d.time === param.time);
                            let retStr = '';
                            if (idx > 0 && targetData[idx - 1]) {
                                const prevClose = targetData[idx - 1].close;
                                const currClose = srcCandle.close || srcCandle.value;
                                const ret = ((currClose - prevClose) / prevClose * 100).toFixed(2);
                                const retColor = ret >= 0 ? '#26a69a' : '#ef5350';
                                retStr = ` <span style="color: ${retColor}">Ret: ${ret > 0 ? '+' : ''}${ret}%</span>`;
                            }

                            if (srcCandle.open !== undefined) {
                                source.legend.innerHTML = `O: ${srcCandle.open} H: ${srcCandle.high} L: ${srcCandle.low} C: ${srcCandle.close}${retStr}`;
                            } else {
                                source.legend.innerHTML = `C: ${srcCandle.value}${retStr}`;
                            }
                        }
                    } else {
                        let legStr = '';
                            source.seriesGroup.forEach(grp => {
                                const candle = param.seriesData.get(grp.series);
                                if (candle) legStr += `L${grp.lookback}: ${candle.value.toFixed(2)}  `;
                            });
                            source.legend.innerHTML = legStr || 'No Data';
                        }
                    }
                stockCharts.forEach(target => {
                    if (target.chart !== source.chart) {
                        if (!isOnChart) {
                            if (target.chart.clearCrosshairPosition) target.chart.clearCrosshairPosition();
                        } else {
                            const targetData = target.isPrice ? dataset.data : target.dataRef;
                            const targetPoint = targetData.find(dt => dt.time === param.time);
                            if (targetPoint && target.chart.setCrosshairPosition) {
                                const price = targetPoint.value !== undefined ? targetPoint.value : targetPoint.close;
                                const mainSeries = target.isPrice ? target.series : (target.seriesGroup && target.seriesGroup[0]?.series);
                                if (mainSeries) target.chart.setCrosshairPosition(price, param.time, mainSeries);
                            }
                        }
                    }
                });
            });
        });
        // Restore zoom state
    window.appCharts = stockCharts;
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
                window.renderActiveMarkers(stockSymbol);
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
        btn.title = `${deriv.what_is_it}\n\nCalc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
        btn.innerHTML = `+ Add ${deriv.name}`;
        btn.onclick = () => window.addPanelInstance(deriv.id);
        
        btn.addEventListener('mouseenter', () => btn.style.background = 'var(--bg-surface)');
        btn.addEventListener('mouseleave', () => btn.style.background = 'none');
        
        derivForm.appendChild(btn);
    });

    // Inject Group Header for 2nd Order
    const header2 = document.createElement('div');
    header2.style.cssText = 'padding: 4px 12px; font-weight: bold; background: var(--bg-surface); font-size: 10px; color: var(--text-muted); margin-top: 8px;';
    header2.textContent = '2ND ORDER';
    derivForm.appendChild(header2);
    
    DERIVATIVES_CONFIG.filter(d => d.category === '2nd_order').forEach(deriv => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'drawer-btn';
        btn.style.cssText = 'width: 100%; text-align: left; padding: 6px 12px; margin-bottom: 2px; background: none; border: none; color: var(--text-color); cursor: pointer; border-radius: 4px;';
        btn.title = `${deriv.what_is_it}\n\nCalc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
        btn.innerHTML = `+ Add ${deriv.name}`;
        btn.onclick = () => window.addPanelInstance(deriv.id);
        
        btn.addEventListener('mouseenter', () => btn.style.background = 'var(--bg-surface)');
        btn.addEventListener('mouseleave', () => btn.style.background = 'none');
        
        derivForm.appendChild(btn);
    });

    // Inject Group Header for 3rd Order
    const header3 = document.createElement('div');
    header3.style.cssText = 'padding: 4px 12px; font-weight: bold; background: var(--bg-surface); font-size: 10px; color: var(--text-muted); margin-top: 8px;';
    header3.textContent = '3RD ORDER';
    derivForm.appendChild(header3);
    
    DERIVATIVES_CONFIG.filter(d => d.category === '3rd_order').forEach(deriv => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'drawer-btn';
        btn.style.cssText = 'width: 100%; text-align: left; padding: 6px 12px; margin-bottom: 2px; background: none; border: none; color: var(--text-color); cursor: pointer; border-radius: 4px;';
        btn.title = `${deriv.what_is_it}\n\nCalc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
        btn.innerHTML = `+ Add ${deriv.name}`;
        btn.onclick = () => window.addPanelInstance(deriv.id);
        
        btn.addEventListener('mouseenter', () => btn.style.background = 'var(--bg-surface)');
        btn.addEventListener('mouseleave', () => btn.style.background = 'none');
        
        derivForm.appendChild(btn);
    });

    // Inject Group Header for Profile
    const headerProfile = document.createElement('div');
    headerProfile.style.cssText = 'padding: 4px 12px; font-weight: bold; background: var(--bg-surface); font-size: 10px; color: var(--text-muted); margin-top: 8px;';
    headerProfile.textContent = 'PROFILE';
    derivForm.appendChild(headerProfile);
    
    DERIVATIVES_CONFIG.filter(d => d.category === 'profile').forEach(deriv => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'drawer-btn';
        btn.style.cssText = 'width: 100%; text-align: left; padding: 6px 12px; margin-bottom: 2px; background: none; border: none; color: var(--text-color); cursor: pointer; border-radius: 4px;';
        btn.title = `${deriv.what_is_it}\n\nCalc: ${deriv.calculation}\nUsage: ${deriv.usage}`;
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
    window.triggerUpdate();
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
    window.triggerUpdate();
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

window.removeMarkerRule = function(stockSymbol, index) {
    const state = loadState();
    if (!state.hideMarkers && state.markers && state.markers[stockSymbol]) {
        state.markers[stockSymbol].splice(index, 1);
        saveState(state);
        window.triggerUpdate();
    }
};

window.updateMarkerRule = function(stockSymbol, index, opId, valId, shapeId, lbId) {
    const state = loadState();
    if (!state.hideMarkers && state.markers && state.markers[stockSymbol]) {
        const rule = state.markers[stockSymbol][index];
        if (rule) {
            rule.operator = document.getElementById(opId).value;
            rule.threshold = parseFloat(document.getElementById(valId).value) || 0;
            rule.shape = document.getElementById(shapeId).value;
            const lbElem = document.getElementById(lbId);
            if (lbElem) rule.overrideLookback = lbElem.value;
            saveState(state);
            window.triggerUpdate();
        }
    }
};

window.clearMarkers = function(stockSymbol, derivId) {
    const state = loadState();
    if (!state.hideMarkers && state.markers && state.markers[stockSymbol]) {
        state.markers[stockSymbol] = state.markers[stockSymbol].filter(m => {
            const safeDerivId = m.derivId || '';
            const mPanelId = m.originPanelId || (safeDerivId.startsWith('pivot') ? 'price' : safeDerivId) || 'price';
            return mPanelId !== derivId;
        });
        saveState(state);
        window.triggerUpdate();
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
    window.triggerUpdate();
    selectElement.value = ""; 
};

window.renderActiveMarkers = function(stockSymbol) {
    const state = loadState();
    const rules = (state.markers && state.markers[stockSymbol]) || [];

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
            listDiv.innerHTML = grouped[panelId].map(r => {
                if (r.isNested) {
                    const condText = r.conditions.map(c => c.derivId + ' ' + c.operator + ' ' + c.threshold).join(' AND ');
                    return '<div class="tree-node" data-type="marker">' +
                        '<div class="tree-row" data-depth="2" style="padding-right: 12px;">' +
                            '<label style="display:flex; align-items:center; gap:4px; font-size:11px; flex:1;" title="' + condText + '">' +
                                '<input type="checkbox" checked disabled> Nested (' + r.conditions.length + ')' +
                            '</label>' +
                            '<div style="display:flex; gap:4px;">' +
                                `<button class="btn-icon-small" onclick="window.removeMarkerRule('${stockSymbol}', ${r.index})" style="color:var(--danger-color);" title="Delete"><i data-lucide="trash-2" style="width:12px;height:12px;"></i></button>` +
                            '</div>' +
                        '</div>' +
                    '</div>';
                }

                const prefix = (r.derivId && r.derivId !== panelId) ? r.derivId : '';
                const opId = `m-upd-op-${stockSymbol}-${r.index}`;
                const valId = `m-upd-val-${stockSymbol}-${r.index}`;
                const shapeId = `m-upd-shape-${stockSymbol}-${r.index}`;
                const lbId = `m-upd-lb-${stockSymbol}-${r.index}`;
                
                let lbHtml = '';
                if (r.overrideLookback || (r.derivId && r.derivId.startsWith('pivot'))) {
                    lbHtml = ` <span style="color:var(--accent);">(${r.overrideLookback || '5:2:0'})</span>`;
                }
                
                const ruleName = (prefix ? prefix + ' ' : '') + r.operator + ' ' + (r.threshold !== undefined ? r.threshold : (r.val !== undefined ? r.val : '')) + lbHtml;

                return '<div class="tree-node" data-type="marker">' +
                    '<div class="tree-row" data-depth="2" style="padding-right: 12px;">' +
                        '<label style="display:flex; align-items:center; gap:4px; font-size:11px; flex:1;">' +
                            '<input type="checkbox" checked disabled> ' +
                            ruleName +
                        '</label>' +
                        '<div style="display:flex; gap:4px;">' +
                            `<button class="btn-icon-small" onclick="window.removeMarkerRule('${stockSymbol}', ${r.index})" style="color:var(--danger-color);" title="Delete"><i data-lucide="trash-2" style="width:12px;height:12px;"></i></button>` +
                        '</div>' +
                    '</div>' +
                '</div>';
            }).join('');
        }
    });
    
    if (typeof lucide !== 'undefined') {
        lucide.createIcons();
    }
};

window.updateSource = function(elem) {
    const stock = elem.dataset.stock;
    const derivId = elem.dataset.deriv;
    const container = elem.closest('.inspector-group');
    const select = container.querySelector('.source-select');
    const paramInput = container.querySelector('.source-param');
    
    if (select.value === 'linreg') {
        paramInput.style.display = 'inline-block';
    } else {
        paramInput.style.display = 'none';
    }
    
    const state = loadState();
    state.sources = state.sources || {};
    state.sources[stock] = state.sources[stock] || {};
    state.sources[stock][derivId] = {
        type: select.value,
        param: paramInput.value || '20'
    };
    saveState(state);
    
    // Refresh chart to apply new data
    renderCharts(state);
};

window.updateNormalization = function(elem) {
    const stock = elem.dataset.stock;
    const derivId = elem.dataset.deriv;
    const container = elem.closest('.inspector-group');
    const select = container.querySelector('.norm-select');
    const periodInput = container.querySelector('.norm-period');
    
    if (select.value !== 'none') {
        periodInput.style.display = 'inline-block';
    } else {
        periodInput.style.display = 'none';
    }
    
    const state = loadState();
    state.normalizations = state.normalizations || {};
    state.normalizations[stock] = state.normalizations[stock] || {};
    state.normalizations[stock][derivId] = {
        type: select.value,
        period: periodInput.value || '100'
    };
    saveState(state);
    
    renderCharts(state);
};

window.updatePivotLookback = function(inputEl) {
    const derivId = inputEl.getAttribute('data-deriv');
    const stockSymbol = inputEl.getAttribute('data-stock');
    
    const group = inputEl.closest('.inspector-group');
    const backEl = group.querySelector('.pivot-input-back');
    const aheadEl = group.querySelector('.pivot-input-ahead');
    const threshEl = group.querySelector('.pivot-input-thresh');
    
    const back = parseInt(backEl.value.trim()) || 5;
    const ahead = parseInt(aheadEl.value.trim()) || back;
    const thresh = parseFloat(threshEl.value.trim()) || 0;
    
    const val = back + ':' + ahead + ':' + thresh;
    
    const state = loadState();
    state.lookbacks = state.lookbacks || {};
    state.lookbacks[stockSymbol] = state.lookbacks[stockSymbol] || {};
    state.lookbacks[stockSymbol][derivId] = [val]; 
    saveState(state);
    window.triggerUpdate();
};


// --- SCREENER LOGIC ---
function switchAppMode(mode) {
    window.CURRENT_APP_MODE = mode; // Store mode globally for renderCharts
    document.querySelectorAll('.mode-toggle button').forEach(b => b.classList.remove('active'));
    document.querySelector(`.mode-toggle button[data-mode="${mode}"]`).classList.add('active');
    
    document.getElementById('main-chart-container').style.display = mode === 'charting' ? 'grid' : 'none';
    
    const screenerContainer = document.getElementById('screener-container');
    if (screenerContainer) screenerContainer.style.display = mode === 'screener' ? 'block' : 'none';
    
    const profileContainer = document.getElementById('profiles-container');
    if (profileContainer) profileContainer.style.display = mode === 'profiles' ? 'grid' : 'none';
    
    if (mode === 'screener' && document.getElementById('screener-deriv').children.length === 0) {
        initScreenerUI();
    }
    
    if (mode === 'profiles') {
        // Load a mock state with small cap stocks when opening Profile Studio
        const smallCaps = ['DIXON', 'KPITTECH', 'POLYCAB'];
        const mockState = {
            stocks: smallCaps,
            timeframes: { 'DIXON': 'daily', 'KPITTECH': 'daily', 'POLYCAB': 'daily' },
            lookbacks: { 'DIXON': {}, 'KPITTECH': {}, 'POLYCAB': {} },
            plots: { 'DIXON': 'line', 'KPITTECH': 'line', 'POLYCAB': 'line' },
            overlays: { 'DIXON': { 'price': [] }, 'KPITTECH': { 'price': [] }, 'POLYCAB': { 'price': [] } },
            markers: {},
            panels: [
                { instanceId: 'profile_log_price', derivId: 'log_price' },
                { instanceId: 'profile_roc', derivId: 'roc_log' },
                { instanceId: 'profile_roc_std', derivId: 'roc_std' },
                { instanceId: 'profile_roc_stderr', derivId: 'roc_stderr' }
            ]
        };
        renderCharts(mockState);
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


// --- PROFILE STUDIO LOGIC ---
let profileCharts = [];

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
    
    // HTML Wrapper for the block
    const wrapper = document.createElement('ul');
    wrapper.className = 'stock-card';
    wrapper.style.marginBottom = '24px';
    
    const details = document.createElement('details');
    details.open = true;
    wrapper.appendChild(details);
    
    const header = document.createElement('summary');
    header.className = 'stock-header';
    header.innerHTML = `
        <div style="display:flex; align-items:center;">
            <span class="stock-title">Block #${index}</span>
            <span style="background:var(--accent); color:#fff; border-radius:4px; padding:2px 6px; font-size:11px; margin-left:8px;">${symbol}</span>
            <span style="font-size:12px; font-weight:normal; color:var(--text-muted); margin-left:12px;">${blockData[0].time} to ${blockData[blockData.length-1].time}</span>
        </div>
        <div style="display:flex; gap:15px; font-size:12px; font-weight:bold; margin-right:10px;">
            <div style="color: ${outcome >= 0 ? 'var(--up-color)' : 'var(--down-color)'}">Outcome: ${outcome.toFixed(2)}%</div>
            <div style="color:var(--text-main)">Amp: ${amplitude.toFixed(2)}%</div>
            <div style="color:var(--text-main)">Freq: ${reversals}</div>
        </div>
    `;
    details.appendChild(header);
    
    // Main UI list container for collapsible panels
    const listContainer = document.createElement('div'); // In main charts they append li directly to details, but we will append our li's to details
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
            <header class="panel-header">
                <div class="title-and-legend">
                    <span class="panel-title">${cfg.title}</span>
                </div>
                <div class="panel-controls" style="position: relative;">
                    <button class="btn-icon profile-panel-toggle" title="Minimize">_</button>
                    <button class="btn-icon" title="Maximize" onclick="this.closest('li').classList.toggle('maximized')"><i data-lucide="maximize" style="width:14px;height:14px;pointer-events:none;"></i></button>
                </div>
            </header>
            <div class="chart-container" style="height:150px; position:relative; width:100%;"></div>
        `;
        details.appendChild(li);
        
        const toggleBtn = li.querySelector('.profile-panel-toggle');
        toggleBtn.addEventListener('click', () => {
            li.classList.toggle('minimized');
            if (li.classList.contains('minimized')) {
                toggleBtn.textContent = '□';
            } else {
                toggleBtn.textContent = '_';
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
    
    