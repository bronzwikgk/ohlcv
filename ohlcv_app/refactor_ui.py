import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Price Panel Fix
price_pattern = re.compile(r'(<span class="panel-title">Price Action</span>)(.*?)(<span class="chart-legend" id="legend-\$\{stockSymbol\}-price"></span>\s*</div>\s*<div class="panel-controls" style="position: relative;">.*?)</header>', re.DOTALL)

def price_repl(m):
    title = m.group(1)
    inspectors = m.group(2)
    rest = m.group(3)
    
    # Insert Settings button
    rest = rest.replace('<button class="btn-icon" title="Minimize"', '<button class="btn-icon" title="Settings" onclick="this.closest(\'.chart-panel\').querySelector(\'.panel-inspector-layer\').classList.toggle(\'hidden\')">⚙️</button>\n                            <button class="btn-icon" title="Minimize"')
    
    return f'{title}\n                            {rest}\n                    </header>\n                    <div class="panel-inspector-layer hidden" style="background:var(--bg-surface); padding:8px 12px; border-bottom:1px solid var(--border-color); display:flex; flex-wrap:wrap; gap:12px;">{inspectors}</div>'

content = price_pattern.sub(price_repl, content)

# 2. Returns Profile Panel Fix
ret_pattern = re.compile(r'(<span class="panel-title">Returns Profile</span>)(.*?)(</div>\s*<div class="panel-controls">.*?)</header>', re.DOTALL)
def ret_repl(m):
    title = m.group(1)
    inspectors = m.group(2)
    rest = m.group(3)
    rest = rest.replace('<button class="btn-icon" title="Minimize"', '<button class="btn-icon" title="Settings" onclick="this.closest(\'.chart-panel\').querySelector(\'.panel-inspector-layer\').classList.toggle(\'hidden\')">⚙️</button>\n                            <button class="btn-icon" title="Minimize"')
    return f'{title}\n                        {rest}\n                    </header>\n                    <div class="panel-inspector-layer hidden" style="background:var(--bg-surface); padding:8px 12px; border-bottom:1px solid var(--border-color); display:flex; flex-wrap:wrap; gap:12px;">{inspectors}</div>'

content = ret_pattern.sub(ret_repl, content)

# 3. Deriv Panel Fix
deriv_pattern = re.compile(r'(<span class="panel-title">\$\{d\.name\}</span>)(.*?)(<span class="chart-legend" id="legend-\$\{stockSymbol\}-\$\{instanceId\}"></span>\s*</div>\s*<div class="panel-controls" style="position: relative;">.*?)</header>', re.DOTALL)
def deriv_repl(m):
    title = m.group(1)
    inspectors = m.group(2)
    rest = m.group(3)
    rest = rest.replace('<button class="btn-icon" title="Minimize"', '<button class="btn-icon" title="Settings" onclick="this.closest(\'.chart-panel\').querySelector(\'.panel-inspector-layer\').classList.toggle(\'hidden\')">⚙️</button>\n                            <button class="btn-icon" title="Minimize"')
    return f'{title}\n                            {rest}\n                    </header>\n                    <div class="panel-inspector-layer hidden" style="background:var(--bg-surface); padding:8px 12px; border-bottom:1px solid var(--border-color); display:flex; flex-wrap:wrap; gap:12px;">{inspectors}</div>'

content = deriv_pattern.sub(deriv_repl, content)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("UI Refactored successfully.")
