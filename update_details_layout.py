import os
import re

file_path = 'E:/github/ohlcv/ohlcv_app/app_v2.js'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

start_str = "// HTML Wrapper for the block"
end_str = "const chartConfigs = ["

start_idx = content.find(start_str)
end_idx = content.find(end_str)

if start_idx != -1 and end_idx != -1:
    new_html = '''// HTML Wrapper for the block
    const wrapper = document.createElement('details');
    wrapper.open = true;
    wrapper.style.marginBottom = '24px';
    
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
    wrapper.appendChild(header);
    
    // Main UI list container for collapsible panels
    const listContainer = document.createElement('ul');
    listContainer.style.cssText = "list-style:none; padding:0; margin:0; display:flex; flex-direction:column;";
    wrapper.appendChild(listContainer);
    gallery.appendChild(wrapper);
    
    '''
    content = content[:start_idx] + new_html + content[end_idx:]

# Now replace the panel innerHTML inside the loop
panel_start_str = "li.innerHTML = `"
panel_end_str = "        `;"
start_idx_panel = content.find(panel_start_str, content.find('chartConfigs.forEach'))
end_idx_panel = content.find(panel_end_str, start_idx_panel) + len(panel_end_str)

if start_idx_panel != -1 and end_idx_panel != -1:
    new_panel_html = '''li.innerHTML = `
            <header class="panel-header">
                <div class="title-and-legend">
                    <span class="panel-title">${cfg.title}</span>
                </div>
                <div class="panel-controls" style="position: relative;">
                    <button class="btn-icon profile-panel-toggle" title="Minimize">_</button>
                    <button class="btn-icon" title="Maximize" onclick="this.closest('li').classList.toggle('maximized')">□</button>
                </div>
            </header>
            <div class="chart-container" style="height:150px; position:relative; width:100%;"></div>
        `;'''
    content = content[:start_idx_panel] + new_panel_html + content[end_idx_panel:]

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated Profile Studio to use <details> and <summary> stock-header")
