import re

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

if '<article id="screener-container"' not in content:
    screener_html = '''
        <article id="screener-container" style="display:none; padding: 20px; color: var(--text-main); height: calc(100vh - 40px); overflow-y: auto;">
            <h2>Screener & Watchlists</h2>
            
            <div style="background: var(--bg-surface); padding: 16px; border-radius: 8px; margin-bottom: 20px; border: 1px solid var(--border-color);">
                <div style="display: flex; gap: 12px; align-items: flex-end; flex-wrap: wrap;">
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Sector / Index</label>
                        <select id="screener-universe" class="inspector-input" style="width: 200px;">
                            <option value="ALL">All Stocks (700+)</option>
                            <option value="NIFTY50" disabled>Nifty 50 (Coming Soon)</option>
                            <option value="IT" disabled>IT Sector (Coming Soon)</option>
                        </select>
                    </div>
                    
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Derivative Rule</label>
                        <select id="screener-deriv" class="inspector-input" style="width: 200px;">
                            <!-- Populated by JS -->
                        </select>
                    </div>
                    
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Lookback</label>
                        <input type="number" id="screener-lookback" class="inspector-input" style="width: 60px;" value="20">
                    </div>
                    
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Operator</label>
                        <select id="screener-op" class="inspector-input" style="width: 60px;">
                            <option value=">">&gt;</option>
                            <option value="<">&lt;</option>
                        </select>
                    </div>
                    
                    <div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Value</label>
                        <input type="number" id="screener-val" class="inspector-input" style="width: 80px;" step="0.1" value="0.8">
                    </div>
                    
                    <button id="btn-run-screener" class="drawer-btn" style="width:120px; background:var(--accent); color:#fff; border:none; padding:8px;">Run Scan</button>
                </div>
            </div>
            
            <div id="screener-progress" style="display:none; margin-bottom:20px; font-size:12px; color:var(--text-muted);">Scanning... <span id="screener-count">0</span> / <span id="screener-total">0</span></div>
            
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                <h3 style="margin:0;">Results (<span id="screener-results-count">0</span>)</h3>
                <button id="btn-load-screener-panels" class="drawer-btn" style="width:auto; padding:6px 12px; display:none;">Load All as Chart Panels</button>
            </div>
            
            <table id="screener-table" style="width:100%; border-collapse:collapse; background:var(--bg-surface); border-radius:8px; overflow:hidden;">
                <thead>
                    <tr style="background:rgba(255,255,255,0.05); text-align:left; font-size:12px; color:var(--text-muted);">
                        <th style="padding:12px; border-bottom:1px solid var(--border-color);">Symbol</th>
                        <th style="padding:12px; border-bottom:1px solid var(--border-color);">Name</th>
                        <th style="padding:12px; border-bottom:1px solid var(--border-color);">Metric Value</th>
                        <th style="padding:12px; border-bottom:1px solid var(--border-color);">Action</th>
                    </tr>
                </thead>
                <tbody id="screener-tbody">
                    <tr><td colspan="4" style="padding:20px; text-align:center; color:var(--text-muted);">Run a scan to see results.</td></tr>
                </tbody>
            </table>
        </article>
    '''
    content = content.replace('</main>', screener_html + '\n    </main>')
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("index.html updated.")
else:
    print("Already updated.")
