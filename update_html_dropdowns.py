import os

file_path = 'E:/github/ohlcv/ohlcv_app/index.html'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Add Index and Sector dropdowns before Tickers
if '<summary>Index</summary>' not in content:
    header_additions = '''
        <details>
            <summary>Index</summary>
            <form id="dropdown-index" class="dropdown-menu">
                <div style="padding: 8px; color: var(--text-muted); font-size: 12px; text-align: center;">Requires metadata mapping</div>
                <label class="dropdown-item"><input type="checkbox" value="NIFTY50" disabled> Nifty 50</label>
                <label class="dropdown-item"><input type="checkbox" value="NIFTYMID150" disabled> Nifty Midcap 150</label>
            </form>
        </details>

        <details>
            <summary>Sector</summary>
            <form id="dropdown-sector" class="dropdown-menu">
                <div style="padding: 8px; color: var(--text-muted); font-size: 12px; text-align: center;">Requires metadata mapping</div>
                <label class="dropdown-item"><input type="checkbox" value="IT" disabled> IT</label>
                <label class="dropdown-item"><input type="checkbox" value="FINANCE" disabled> Finance</label>
                <label class="dropdown-item"><input type="checkbox" value="AUTO" disabled> Auto</label>
            </form>
        </details>
'''
    content = content.replace('<details>\n            <summary>Tickers</summary>', header_additions + '        <details>\n            <summary>Tickers</summary>')

# 2. Remove the Stocks text input from the Profile Studio
target = '''<div>
                        <label style="display:block; font-size:11px; color:var(--text-muted); margin-bottom:4px;">Stocks (Comma separated)</label>
                        <input type="text" id="profile-stocks" class="inspector-input" style="width: 250px;" value="DIXON,KPITTECH,POLYCAB,TRENT,ASTRAL">
                    </div>'''
content = content.replace(target, '')

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('index.html updated')
