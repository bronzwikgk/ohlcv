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
    
    '''
    content = content[:start_idx] + new_html + content[end_idx:]

# Update the panel logic to append to details instead of listContainer
panel_replace_start = content.find("listContainer.appendChild(li);", start_idx)
if panel_replace_start != -1:
    content = content[:panel_replace_start] + "details.appendChild(li);" + content[panel_replace_start+len("listContainer.appendChild(li);"):]

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated Profile Studio to use <ul class='stock-card'> wrapper")
