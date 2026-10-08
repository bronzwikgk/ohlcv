document.addEventListener('DOMContentLoaded', () => {
    const btnBacktests = document.querySelector('button[data-mode="backtests"]');
    const btnCharting = document.querySelector('button[data-mode="charting"]');
    const btnScreener = document.querySelector('button[data-mode="screener"]');
    
    const sectionBacktests = document.getElementById('section-backtests');
    const reportListContainer = document.getElementById('report-list-container');
    const modeToggle = document.getElementById('app-mode-toggle');

    if (btnBacktests) {
        btnBacktests.addEventListener('click', async () => {
            // Update active button
            Array.from(modeToggle.children).forEach(btn => btn.classList.remove('active'));
            btnBacktests.classList.add('active');
            
            // Show backtest section
            document.querySelectorAll('.drawer-section').forEach(s => {
                if(s.querySelector('.mode-toggle')) return; // keep mode toggle visible
                s.style.display = 'none';
            });
            sectionBacktests.style.display = 'block';

            // Fetch reports
            const res = await fetch('/api/reports');
            if (res.ok) {
                const reports = await res.json();
                reportListContainer.innerHTML = '';
                
                // Sort to show latest first based on timestamp in filename
                reports.sort().reverse().forEach(reportName => {
                    const li = document.createElement('li');
                    
                    // Clean up the name for the UI
                    let displayName = reportName.replace('market_structure_adjusted_', '');
                    displayName = displayName.replace(/_2016_2020/g, '');
                    
                    li.textContent = '📊 ' + displayName;
                    li.style.cursor = 'pointer';
                    li.style.padding = '12px';
                    li.style.borderBottom = '1px solid var(--border-color)';
                    li.style.fontSize = '12px';
                    li.style.color = 'var(--text-light)';
                    
                    li.onmouseover = () => li.style.background = 'var(--hover-bg)';
                    li.onmouseout = () => li.style.background = 'transparent';
                    
                    li.onclick = async () => {
                        const rRes = await fetch(`/api/reports?name=${reportName}`);
                        if (rRes.ok) {
                            const data = await rRes.json();
                            
                            // 1. Tell the massive app_v2.js engine to load these markers!
                            window.STRATEGY_TRADES = data.trade_log;
                            
                            // 2. Select the top 15 stocks with the most trades
                            const stocks = Object.keys(data.trade_log)
                                .sort((a,b) => data.trade_log[b].length - data.trade_log[a].length)
                                .slice(0, 15);
                            
                            // 3. Create a temporary workspace to force app_v2 to chart them
                            const tempWorkspace = {
                                stocks: stocks,
                                derivatives: [{ id: 'rsi_5', type: 'line', panelId: 'rsi_panel' }], // Add RSI 5 dynamically
                                timeframes: {},
                                lookbacks: {}
                            };
                            
                            await fetch('/api/workspaces?name=__temp_backtest', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify(tempWorkspace)
                            });
                            
                            // 4. Inject Summary Dashboard Header
                            const headerHTML = `
                                <div style="padding: 15px 25px; background: rgba(30,30,40,0.9); border-bottom: 1px solid var(--accent); color: #fff; display: flex; justify-content: space-between; align-items: center;">
                                    <h2 style="margin:0; font-size:16px; color: var(--accent);">${data.strategy_name}</h2>
                                    <div style="display:flex; gap:30px; font-size: 14px;">
                                        <div><strong>Win Rate:</strong> <span style="color:#00e676">${data.results_summary.win_rate}%</span></div>
                                        <div><strong>Trades:</strong> ${data.results_summary.total_trades}</div>
                                        <div><strong>Avg Return:</strong> ${data.results_summary.avg_return_percent}%</div>
                                    </div>
                                </div>
                            `;
                            
                            let summaryContainer = document.getElementById('backtest-summary');
                            if (!summaryContainer) {
                                summaryContainer = document.createElement('div');
                                summaryContainer.id = 'backtest-summary';
                                document.querySelector('main').insertBefore(summaryContainer, document.getElementById('main-chart-container'));
                            }
                            summaryContainer.innerHTML = headerHTML;
                            
                            // 5. Trigger app_v2.js to render
                            window.ACTIVE_WORKSPACE = '__temp_backtest';
                            if (window.triggerUpdate) {
                                window.triggerUpdate();
                            }
                            
                            // Hide drawer
                            document.getElementById('app-drawer').classList.remove('open');
                            document.getElementById('drawer-backdrop').classList.remove('show');
                        }
                    };
                    
                    reportListContainer.appendChild(li);
                });
            }
        });
        
        // Restore normal Charting mode
        if (btnCharting) {
            btnCharting.addEventListener('click', () => {
                Array.from(modeToggle.children).forEach(btn => btn.classList.remove('active'));
                btnCharting.classList.add('active');
                
                document.querySelectorAll('.drawer-section').forEach(s => s.style.display = 'block');
                sectionBacktests.style.display = 'none';
                
                const summary = document.getElementById('backtest-summary');
                if(summary) summary.remove();
                window.STRATEGY_TRADES = null;
            });
        }
    }
});
