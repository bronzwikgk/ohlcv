    state.stocks.forEach(stockSymbol => {
        let stockName = TICKERS.find(t => t.symbol === stockSymbol)?.name || stockSymbol;
        if (stateManager.virtualBlocks && stateManager.virtualBlocks[stockSymbol]) {
            stockName = stockSymbol.replace('_BLK_', ' Block ');
        }
        
        const tf = (state.timeframes && state.timeframes[stockSymbol]) || 'weekly';
        
        html += `
        <ul class="stock-card">
            <details ${window.CURRENT_APP_MODE === 'profiles' ? '' : 'open'}>
                <summary class="stock-header">
                    <span class="stock-title">${stockName}</span>
                    <button class="btn-icon danger" title="Close Stock" onclick="window.removeStock(this, '${stockSymbol}')">✕</button>
                </summary>
                
                        <ohlcv-price-panel id=\"price-panel-${stockSymbol}\"></ohlcv-price-panel>\n`;

        if (state.panels) {
            state.panels.forEach(panel => {
                const d = DERIVATIVES_CONFIG.find(c => c.id === panel.derivId);
                if (!d) return;
                const instanceId = panel.instanceId;
            if (d.id === 'returns_profile') {
                html += `
                <li class="chart-panel deriv-panel">
                    <header class="panel-header">
                        <div class="title-and-legend">
                            <span class="panel-title">Returns Profile</span>
                        </div>
                        <div class="panel-controls">
                            <button class="btn-icon" title="Toggle Documentation" onclick="window.toggleDocs(this, '${stockSymbol}', '${instanceId}')">ℹ️</button>
                            <button class="btn-icon" title="Settings" onclick="this.closest('.chart-panel').querySelector('.panel-inspector-layer').classList.toggle('hidden')"><i data-lucide="settings" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon" title="Minimize" onclick="this.closest('li').classList.toggle('minimized')"><i data-lucide="minus" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon" title="Maximize" onclick="this.closest('li').classList.toggle('maximized')"><i data-lucide="maximize" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon danger" title="Close" onclick="window.removePanel(this)"><i data-lucide="x" style="width:14px;height:14px;pointer-events:none;"></i></button>
                        </div>
                    
                    </header>
                    <div class="panel-inspector-layer hidden">
                            <div style="font-size: 14px; font-weight: bold; margin-bottom: 12px; border-bottom: 1px solid var(--border-color); padding-bottom: 8px; display: flex; justify-content: space-between; align-items: center;">Properties <i data-lucide="chevrons-up-down" style="width:14px; height:14px; cursor:pointer; color:var(--text-muted);" onclick="Array.from(this.closest('.panel-inspector-layer').querySelectorAll('details')).forEach(d => d.open = !d.open)" title="Toggle All Folders"></i></div>
                            
                            <details class="layer-folder" open>
                                <summary><i data-lucide="sliders" class="layer-icon"></i> Calculation</summary>
                                <div class="layer-content">
                            ${(() => {
                                let valStr = (state.lookbacks[stockSymbol] && state.lookbacks[stockSymbol][instanceId]) ? state.lookbacks[stockSymbol][instanceId].join(', ') : (d.config.lookback_options ? d.config.lookback_options.join(', ') : d.config.default_lookback);
                                
                                let htmlStr = '';
                                if (d.id.startsWith('pivots')) {
                                    let back = valStr, ahead = valStr, thresh = '0';
                                    if (typeof valStr === 'string' && valStr.includes(':')) {
                                        const parts = valStr.split(':');
                                        back = parts[0] || '5'; ahead = parts[1] || back; thresh = parts[2] || '0';
                                    }
                                    htmlStr += `
                                    <div class="layer-item"><span>L-Back</span><input type="text" class="inspector-input compact pivot-input-back" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${back}" onchange="window.updatePivotLookback(this)"></div>
                                    <div class="layer-item"><span>L-Ahead</span><input type="text" class="inspector-input compact pivot-input-ahead" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${ahead}" onchange="window.updatePivotLookback(this)"></div>
                                    <div class="layer-item"><span>Thresh%</span><input type="text" class="inspector-input compact pivot-input-thresh" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${thresh}" onchange="window.updatePivotLookback(this)"></div>`;
                                } else {
                                    if (d.config.allow_custom_source) {
                                        const currentSource = (state.sources && state.sources[stockSymbol] && state.sources[stockSymbol][instanceId]) ? state.sources[stockSymbol][instanceId].type : 'close';
                                        const currentSourceParam = (state.sources && state.sources[stockSymbol] && state.sources[stockSymbol][instanceId]) ? state.sources[stockSymbol][instanceId].param : '20';
                                        htmlStr += `
                                        <div class="layer-item">
                                            <span>Source</span>
                                            <div class="layer-controls">
                                                <select class="inspector-input compact source-select" data-deriv="${instanceId}" data-stock="${stockSymbol}" onchange="window.updateSource(this)">
                                                    <option value="close" ${currentSource==='close'?'selected':''}>Close</option>
                                                    <option value="high" ${currentSource==='high'?'selected':''}>High</option>
                                                    <option value="low" ${currentSource==='low'?'selected':''}>Low</option>
                                                    <option value="open" ${currentSource==='open'?'selected':''}>Open</option>
                                                    <option value="linreg" ${currentSource==='linreg'?'selected':''}>LinReg</option>
                                                </select>
                                                <input type="text" class="inspector-input compact source-param" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${currentSourceParam}" style="width:35px !important; display:${currentSource==='linreg'?'inline-block':'none'};" onchange="window.updateSource(this)">
                                            </div>
                                        </div>`;
                                    }
                                    htmlStr += `
                                    <div class="layer-item">
                                        <span>Lookback</span>
                                        <input type="text" class="inspector-input compact lookback-input" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${valStr}" placeholder="e.g. 20, 60">
                                    </div>`;
                                }
                                
                                const currentNorm = (state.normalizations && state.normalizations[stockSymbol] && state.normalizations[stockSymbol][instanceId]) ? state.normalizations[stockSymbol][instanceId].type : 'none';
                                const currentNormPeriod = (state.normalizations && state.normalizations[stockSymbol] && state.normalizations[stockSymbol][instanceId]) ? state.normalizations[stockSymbol][instanceId].period : '100';
                                htmlStr += `
                                <div class="layer-item">
                                    <span>Norm</span>
                                    <div class="layer-controls">
                                        <select class="inspector-input compact norm-select" data-deriv="${instanceId}" data-stock="${stockSymbol}" onchange="window.updateNormalization(this)">
                                            <option value="none" ${currentNorm==='none'?'selected':''}>None</option>
                                            <option value="zscore" ${currentNorm==='zscore'?'selected':''}>Z-Score</option>
                                            <option value="minmax" ${currentNorm==='minmax'?'selected':''}>Min-Max</option>
                                            <option value="percentile" ${currentNorm==='percentile'?'selected':''}>PercentRank</option>
                                        </select>
                                        <input type="text" class="inspector-input compact norm-period" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${currentNormPeriod}" style="width:35px !important; display:${currentNorm!=='none'?'inline-block':'none'};" onchange="window.updateNormalization(this)" placeholder="LB">
                                    </div>
                                </div>`;
                                return htmlStr;
                            })()}
                                </div>
                            </details>
                            

                            <!-- TREE: Overlays & Markers -->
                            <nav class="tree" aria-label="Layer tree" style="padding-top: 0; margin-left: -8px;">
                                <div class="tree-node" data-type="panel">
                                    <div class="tree-children" id="deriv-panel-children-${stockSymbol}-${instanceId}">
                                        
                                        <!-- OVERLAYS GROUP -->
                                        <div class="tree-node" data-type="group">
                                            <div class="tree-row" data-depth="1">
                                                <button class="tree-toggle" aria-expanded="true" aria-controls="deriv-overlays-children-${stockSymbol}-${instanceId}">
                                                    <span class="chevron">▶</span>
                                                </button>
                                                <span class="tree-icon" aria-hidden="true">📁</span>
                                                <span class="tree-label">Overlays</span>
                                            </div>
                                            <div class="tree-children" id="deriv-overlays-children-${stockSymbol}-${instanceId}">
                                                ${['sma', 'wma', 'linreg'].map(type => {
                                                    const colors = { sma: '#fbc02d', wma: '#ff5252', linreg: '#448aff' };
                                                    const names = { sma: 'SMA', wma: 'WMA', linreg: 'LinReg' };
                                                    const existing = (state.overlays && state.overlays[stockSymbol] && state.overlays[stockSymbol][instanceId]) 
                                                        ? state.overlays[stockSymbol][instanceId].find(o => o.type === type) 
                                                        : null;
                                                    const isChecked = existing ? 'checked' : '';
                                                    const val = existing ? existing.period : '';
                                                    const isDisabled = existing ? '' : 'disabled';
                                                    const opacity = existing ? '1' : '0.5';
                                                    
                                                    return `
                                                    <div class="tree-node" data-type="overlay">
                                                        <div class="tree-row" data-depth="2" style="padding-right: 12px;">
                                                            <label style="display:flex; align-items:center; gap:4px; font-size:11px; flex:1;">
                                                                <input type="checkbox" class="overlay-checkbox" value="${type}" onchange="window.toggleOverlayInput(this)" ${isChecked}> 
                                                                ${names[type]}
                                                            </label>
                                                            <div style="display:flex; gap:4px; opacity:${opacity}; transition: opacity 0.2s;">
                                                                <input type="color" class="overlay-color-picker" value="${existing && existing.color ? existing.color : colors[type]}" onchange="window.updateOverlayFromDropdown(this)" ${isDisabled} style="width:18px;height:18px;border:none;padding:0;cursor:pointer;">
                                                                <input type="text" class="inspector-input overlay-period-input" data-stock="${stockSymbol}" data-panel="${instanceId}" data-type="${type}" value="${val}" placeholder="Period" onchange="window.updateOverlayFromDropdown(this)" ${isDisabled} style="width:50px!important;">
                                                            </div>
                                                        </div>
                                                    </div>`;
                                                }).join('')}
                                            </div>
                                        </div>

                                        <!-- MARKERS GROUP -->
                                        <div class="tree-node" data-type="group">
                                            <div class="tree-row" data-depth="1">
                                                <button class="tree-toggle" aria-expanded="true" aria-controls="deriv-markers-children-${stockSymbol}-${instanceId}">
                                                    <span class="chevron">▶</span>
                                                </button>
                                                <span class="tree-icon" aria-hidden="true">📁</span>
                                                <span class="tree-label">Markers</span>
                                            </div>
                                            <div class="tree-children" id="deriv-markers-children-${stockSymbol}-${instanceId}" style="padding: 0 12px 12px 28px;">
                                                <div style="display:flex; flex-direction: column; gap: 8px; margin-top:4px;">
                                                    <div class="marker-panel-section-title">QUICK TEMPLATES</div>
                                                    <select class="inspector-input compact" style="width: 100% !important;" onchange="window.applyMarkerTemplate(this, '${stockSymbol}', '${instanceId}')">
                                                        <option value="">-- Select Template --</option>
                                                        <option value='{"derivId":"pivot_zigzag", "operator":">", "val":0, "shape":"arrowDown", "overrideLookback":"1:1:0"}'>Market Structure Pivot (1:1)</option>
                                                        <option value='{"derivId":"pivot_zigzag", "operator":">", "val":0, "shape":"arrowDown", "overrideLookback":"5:5:0"}'>Major Swing Pivot (5:5)</option>
                                                    </select>
                                                    
                                                    <div class="marker-panel-section-title">
                                                        <span>CONDITIONS (AND)</span>
                                                        <button class="btn-icon-small" onclick="const r = this.parentElement.nextElementSibling.children[0].cloneNode(true); r.querySelector('input').value=''; this.parentElement.nextElementSibling.appendChild(r);" title="Add Condition">
                                                            <i data-lucide="plus" style="width: 12px; height: 12px;"></i>
                                                        </button>
                                                    </div>
                                                    <div id="condition-builder-${stockSymbol}-${instanceId}" style="display:flex; flex-direction: column; gap: 4px;">
                                                        <div class="condition-row">
                                                            <select class="inspector-input compact cond-deriv" style="flex:1;">
                                                                <option value="${instanceId}">This</option>
                                                                <option value="price">Price</option>
                                                                <option value="sma_20">SMA 20</option>
                                                            </select>
                                                            <select class="inspector-input compact cond-op" style="width:36px!important;"><option value=">">&gt;</option><option value="<">&lt;</option></select>
                                                            <input type="text" class="inspector-input compact cond-val" placeholder="Val" style="width:50px!important;">
                                                        </div>
                                                    </div>
                                                    <div style="display: flex; gap: 4px; margin-top: 4px;">
                                                        <select class="inspector-input compact marker-shape" id="marker-shape-${stockSymbol}-${instanceId}" style="flex:1;">
                                                            <option value="arrowUp">Up</option>
                                                            <option value="arrowDown">Down</option>
                                                        </select>
                                                        <button onclick="window.addNestedMarker('${stockSymbol}', '${instanceId}')" class="btn compact primary" style="flex:1;">Add</button>
                                                        <button onclick="window.clearMarkers('${stockSymbol}', '${instanceId}')" class="btn danger compact" style="flex:1;">Clear</button>
                                                    </div>
                                                </div>
                                                
                                                <div id="markers-list-${stockSymbol}-${instanceId}" style="margin-top: 8px;"></div>
                                            </div>
                                        </div>

                                    </div>
                                </div>
                            </nav>
                            <div class="inspector__footer">
                                <span onclick="Array.from(this.closest('.inspector').querySelectorAll('.tree-toggle')).forEach(t => t.click())" style="cursor:pointer; text-decoration:underline;">Toggle All</span>
                            </div>
                        </div>
                    <section id="chart-${stockSymbol}-${instanceId}" class="chart-canvas" style="padding: 20px; background: var(--bg-surface); height: auto; min-height: 240px; position: relative;">
                        <div id="returns-content-${stockSymbol}">Loading profile...</div>
                    </section>
                    <section id="docs-${stockSymbol}-${instanceId}" class="docs-canvas" style="display:none; padding: 20px; background: var(--bg-surface); height: 100%; overflow-y: auto;">
                        <h3 style="margin-top: 0;">${d.name}</h3>
                        <p><strong>What is it?</strong><br>${d.what_is_it}</p>
                        <p><strong>Calculation:</strong><br>${d.calculation}</p>
                        <p><strong>Interpretation:</strong><br>${d.interpretation}</p>
                        <p><strong>Usage:</strong><br>${d.usage}</p>
                    </section>
                </li>`;
                return;
            }

            html += `
                <li class="chart-panel deriv-panel">
                    <header class="panel-header">
                        <div class="title-and-legend">
                            <span class="panel-title">${d.name}</span>
                            <span class="chart-legend" id="legend-${stockSymbol}-${instanceId}"></span>
                        </div>
                        <div class="panel-controls" style="position: relative;">
                            <button class="btn-icon" title="Colors" onclick="window.toggleColorMenu(this, '${stockSymbol}', '${instanceId}')"><i data-lucide="palette" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon" title="Toggle Documentation" onclick="window.toggleDocs(this, '${stockSymbol}', '${instanceId}')">ℹ️</button>
                            <button class="btn-icon" title="Settings" onclick="this.closest('.chart-panel').querySelector('.panel-inspector-layer').classList.toggle('hidden')"><i data-lucide="settings" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon" title="Minimize" onclick="this.closest('li').classList.toggle('minimized')"><i data-lucide="minus" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon" title="Maximize" onclick="this.closest('li').classList.toggle('maximized')"><i data-lucide="maximize" style="width:14px;height:14px;pointer-events:none;"></i></button>
                            <button class="btn-icon danger" title="Close" onclick="window.removePanel(this)"><i data-lucide="x" style="width:14px;height:14px;pointer-events:none;"></i></button>
                        </div>
                    
                    </header>
                    <div class="panel-inspector-layer hidden" style="background:var(--bg-surface); padding:8px 12px; border-bottom:1px solid var(--border-color); display:flex; flex-wrap:wrap; gap:12px;">
                            ${(() => {
                                let valStr = (state.lookbacks[stockSymbol] && state.lookbacks[stockSymbol][instanceId]) ? state.lookbacks[stockSymbol][instanceId].join(', ') : (d.config.lookback_options ? d.config.lookback_options.join(', ') : d.config.default_lookback);
                                
                                if (d.id.startsWith('pivots')) {
                                    let back = valStr;
                                    let ahead = valStr;
                                    let thresh = '0';
                                    if (typeof valStr === 'string' && valStr.includes(':')) {
                                        const parts = valStr.split(':');
                                        back = parts[0] || '5';
                                        ahead = parts[1] || back;
                                        thresh = parts[2] || '0';
                                    }
                                    return `
                                    <div class="inspector-group" style="display:flex; align-items:center;">
                                        <label class="inspector-label" style="margin-right:4px;">L-Back:</label>
                                        <input type="text" class="inspector-input lookback pivot-input-back" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${back}" style="width: 35px;" onchange="window.updatePivotLookback(this)">
                                        <label class="inspector-label" style="margin-left:8px; margin-right:4px;">L-Ahead:</label>
                                        <input type="text" class="inspector-input lookback pivot-input-ahead" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${ahead}" style="width: 35px;" onchange="window.updatePivotLookback(this)">
                                        <label class="inspector-label" style="margin-left:8px; margin-right:4px;">Thresh%:</label>
                                        <input type="text" class="inspector-input lookback pivot-input-thresh" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${thresh}" style="width: 35px;" onchange="window.updatePivotLookback(this)">
                                    </div>`;
                                } else {
                                    let htmlStr = '';
                                    if (d.config.allow_custom_source) {
                                        const currentSource = (state.sources && state.sources[stockSymbol] && state.sources[stockSymbol][instanceId]) ? state.sources[stockSymbol][instanceId].type : 'close';
                                        const currentSourceParam = (state.sources && state.sources[stockSymbol] && state.sources[stockSymbol][instanceId]) ? state.sources[stockSymbol][instanceId].param : '20';
                                        htmlStr += `
                                        <div class="inspector-group" style="margin-right: 12px; display: flex; align-items: center;">
                                            <label class="inspector-label">Src:</label>
                                            <select class="inspector-input source-select" data-deriv="${instanceId}" data-stock="${stockSymbol}" onchange="window.updateSource(this)">
                                                <option value="close" ${currentSource==='close'?'selected':''}>Close</option>
                                                <option value="high" ${currentSource==='high'?'selected':''}>High</option>
                                                <option value="low" ${currentSource==='low'?'selected':''}>Low</option>
                                                <option value="open" ${currentSource==='open'?'selected':''}>Open</option>
                                                <option value="linreg" ${currentSource==='linreg'?'selected':''}>LinReg</option>
                                            </select>
                                            <input type="text" class="inspector-input source-param" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${currentSourceParam}" style="width: 35px; margin-left: 4px; display: ${currentSource==='linreg' ? 'inline-block' : 'none'};" onchange="window.updateSource(this)">
                                        </div>`;
                                    }
                                    
                                    htmlStr += `
                                    <div class="inspector-group">
                                        <label class="inspector-label">Lookback:</label>
                                        <input type="text" class="inspector-input lookback lookback-input" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${valStr}" placeholder="e.g. 20, 60">
                                    </div>`;
                                    return htmlStr;
                                }
                            })()}
                            
                            <div class="inspector-group" style="margin-right: 12px; display: flex; align-items: center;">
                                ${(() => {
                                    const currentNorm = (state.normalizations && state.normalizations[stockSymbol] && state.normalizations[stockSymbol][instanceId]) ? state.normalizations[stockSymbol][instanceId].type : 'none';
                                    const currentNormPeriod = (state.normalizations && state.normalizations[stockSymbol] && state.normalizations[stockSymbol][instanceId]) ? state.normalizations[stockSymbol][instanceId].period : '100';
                                    return `
                                        <label class="inspector-label">Norm:</label>
                                        <select class="inspector-input norm-select" data-deriv="${instanceId}" data-stock="${stockSymbol}" onchange="window.updateNormalization(this)">
                                            <option value="none" ${currentNorm==='none'?'selected':''}>None</option>
                                            <option value="zscore" ${currentNorm==='zscore'?'selected':''}>Z-Score</option>
                                            <option value="minmax" ${currentNorm==='minmax'?'selected':''}>Min-Max</option>
                                            <option value="percentile" ${currentNorm==='percentile'?'selected':''}>Percentile Rank</option>
                                        </select>
                                        <input type="text" class="inspector-input norm-period" data-deriv="${instanceId}" data-stock="${stockSymbol}" value="${currentNormPeriod}" style="width: 35px; margin-left: 4px; display: ${currentNorm!=='none' ? 'inline-block' : 'none'};" onchange="window.updateNormalization(this)" placeholder="LBack">
                                    `;
                                })()}
                            </div>
                            
                            <div class="inspector-group">
                                <details class="overlay-dropdown" style="position: relative;">
                                    <summary class="inspector-input" style="cursor: pointer; user-select: none; border-radius: 4px; padding: 2px 6px;">Overlays ▼</summary>
                                    <div class="dropdown-menu" style="padding: 12px; width: 220px; z-index: 200;">
                                        ${['sma', 'wma', 'linreg'].map(type => {
                                            const colors = { sma: '#fbc02d', wma: '#ff5252', linreg: '#448aff' };
                                            const names = { sma: 'SMA', wma: 'WMA', linreg: 'LinReg' };
                                            const existing = (state.overlays && state.overlays[stockSymbol] && state.overlays[stockSymbol][instanceId]) 
                                                ? state.overlays[stockSymbol][instanceId].find(o => o.type === type) 
                                                : null;
                                            
                                            const isChecked = existing ? 'checked' : '';
                                            const val = existing ? existing.period : '';
                                            const isDisabled = existing ? '' : 'disabled';
                                            const opacity = existing ? '1' : '0.5';
                                            
                                            return `
                                            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                                                <label style="display:flex; align-items:center;"><input type="checkbox" class="overlay-checkbox" value="${type}" onchange="window.toggleOverlayInput(this)" ${isChecked}> <span style="margin-left:4px;">${names[type]}</span></label>
                                                <div style="display:flex; align-items:center; opacity:${opacity}; transition: opacity 0.2s;" class="overlay-period-container">
                                                    <input type="color" class="overlay-color-picker" value="${existing && existing.color ? existing.color : colors[type]}" style="width:20px; height:20px; padding:0; border:none; margin-right:4px;" oninput="window.updateOverlayFromDropdown(this)" onchange="window.updateOverlayFromDropdown(this)" ${isDisabled}>
                                                    <input type="text" class="inspector-input overlay-period-input" data-stock="${stockSymbol}" data-panel="${instanceId}" data-type="${type}" value="${val}" placeholder="20, 50" style="width: 80px;" onchange="window.updateOverlayFromDropdown(this)" ${isDisabled}>
                                                </div>
                                            </div>`;
                                        }).join('')}
                                    </div>
                                </details>
                            </div>
                            
                            <div class="inspector-group">
                                <details class="overlay-dropdown" style="position: relative; margin-left: 8px;">
                                    <summary class="inspector-input" style="cursor: pointer; user-select: none; border-radius: 4px; padding: 2px 6px;">Markers ▼</summary>
                                    <div class="dropdown-menu" style="padding: 12px; width: 280px; z-index: 200;">
                                        <div style="font-size:10px; margin-bottom:8px; color:var(--text-muted); font-weight:bold;">ADD MARKER TO PRICE CHART</div>
                                        <div style="margin-bottom: 8px;">
                                            <select class="inspector-input" style="width: 100%;" onchange="window.applyMarkerTemplate(this, '${stockSymbol}', '${instanceId}')">
                                                <option value="">-- Quick Templates --</option>
                                                <option value='{"op":">","val":0,"shape":"arrowDown","overrideDerivId":"pivot_zigzag", "overrideLookback": "1:1:0"}'>ZigZag Structure (1:1)</option>
                                            </select>
                                        </div>
                                        <div style="display: flex; gap: 4px; margin-bottom: 8px;">
                                            <select class="inspector-input marker-operator" id="marker-op-${stockSymbol}-${instanceId}" style="width: 45px;"><option value=">">&gt;</option><option value="<">&lt;</option></select>
                                            <input type="text" class="inspector-input marker-threshold" id="marker-val-${stockSymbol}-${instanceId}" placeholder="Value" style="width: 60px;">
                                            <select class="inspector-input marker-shape" id="marker-shape-${stockSymbol}-${instanceId}" style="width: 80px;">
                                                <option value="arrowUp">Up Arrow</option>
                                                <option value="arrowDown">Down Arrow</option>
                                            </select>
                                            <button onclick="window.addMarkerRule('${stockSymbol}', '${instanceId}')" class="btn" style="padding: 2px 8px;">Add</button>
                                            <button onclick="window.clearMarkers('${stockSymbol}', '${instanceId}')" class="btn danger" style="padding: 2px 8px; margin-left: 4px;">Clear</button>
                                        </div>
                                        <div style="font-size:10px; margin-top:12px; margin-bottom:8px; color:var(--text-muted); font-weight:bold;">CUSTOM PIVOT MARKER</div>
                                        <div style="display: flex; gap: 4px; margin-bottom: 8px;">
                                            <select class="inspector-input" id="pivot-type-${stockSymbol}-${instanceId}" style="width: 80px;">
                                                <option value="pivot_zigzag">ZigZag</option>
                                            </select>
                                            <input type="text" class="inspector-input" id="pivot-lb-${stockSymbol}-${instanceId}" placeholder="1:1:0" style="width: 65px;" value="1:1:0">
                                            <button onclick="window.addPivotMarker('${stockSymbol}', '${instanceId}')" class="btn" style="padding: 2px 8px;">Add Pivot</button>
                                        </div>
                                        <div id="markers-list-${stockSymbol}-${instanceId}" style="font-size:11px;"></div>
                                    </div>
                                </details>
                            </div>
                            </div>
                    <section id="chart-${stockSymbol}-${instanceId}" class="chart-canvas deriv-chart"></section>
                    <section id="docs-${stockSymbol}-${instanceId}" class="docs-canvas" style="display:none; padding: 20px; background: var(--bg-surface); height: 100%; overflow-y: auto;">
                        <h3 style="margin-top: 0;">${d.name}</h3>
                        <p><strong>What is it?</strong><br>${d.what_is_it}</p>
                        <p><strong>Calculation:</strong><br>${d.calculation}</p>
                        <p><strong>Interpretation:</strong><br>${d.interpretation}</p>
                        <p><strong>Usage:</strong><br>${d.usage}</p>
                    </section>
                </li>`;
            });
        }

        html += `
            </details>
        </ul>`;
    });


    // Pre-fetch all data before touching the DOM to prevent UI flashing
    const preloadedData = {};
    for (const stockSymbol of state.stocks) {
        const stockLookbacks = state.lookbacks[stockSymbol] || {};
        const tf = (state.timeframes && state.timeframes[stockSymbol]) || 'weekly';
        preloadedData[stockSymbol] = await fetchRealData(stockSymbol, tf, stockLookbacks, state);
    }

