import os

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

start_str = "// HTML Wrapper for the block"
end_str = "const chartConfigs = ["

start_idx = content.find(start_str)
end_idx = content.find(end_str)

if start_idx != -1 and end_idx != -1:
    new_html = '''// HTML Wrapper for the block
    const wrapper = document.createElement('section');
    wrapper.className = 'ticker-column';
    wrapper.style.marginBottom = '24px';
    wrapper.style.padding = '0';
    wrapper.style.border = 'none';
    wrapper.style.background = 'transparent';
    
    const header = document.createElement('header');
    header.className = 'ticker-header';
    header.innerHTML = `
        <h2>Block #${index} <span class="badge">${symbol}</span> <span style="font-size:12px; font-weight:normal; color:var(--text-muted); margin-left:10px;">${blockData[0].time} to ${blockData[blockData.length-1].time}</span></h2>
        <div class="header-controls" style="display:flex; gap:15px; font-size:12px; font-weight:bold;">
            <div style="color: ${outcome >= 0 ? 'var(--up-color)' : 'var(--down-color)'}">Outcome: ${outcome.toFixed(2)}%</div>
            <div style="color:var(--text-main)">Amp: ${amplitude.toFixed(2)}%</div>
            <div style="color:var(--text-main)">Freq: ${reversals}</div>
        </div>
    `;
    wrapper.appendChild(header);
    
    // Main UI list container for collapsible panels
    const listContainer = document.createElement('ul');
    listContainer.className = 'panel-list';
    wrapper.appendChild(listContainer);
    gallery.appendChild(wrapper);
    
    '''
    
    content = content[:start_idx] + new_html + content[end_idx:]
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Updated HTML Wrapper to use CSS classes")
else:
    print("Could not find replacement block.")
