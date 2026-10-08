/**
 * api.js
 * Handles all pure network requests for the OHLCV App.
 * Returns raw parsed data or throws clean errors.
 */

export async function fetchRawData(ticker) {
    const response = await fetch(`/api/data?ticker=${ticker}`);
    if (!response.ok) throw new Error(`Failed to fetch data for ${ticker}: ${response.status}`);
    const text = await response.text();
    
    const lines = text.trim().split('\n');
    const dailyData = [];
    for (let i = 1; i < lines.length; i++) {
        if (!lines[i]) continue;
        const cols = lines[i].split(',');
        const close = parseFloat(cols[5]) || parseFloat(cols[4]);
        dailyData.push({
            time: cols[0],
            open: parseFloat(cols[1]),
            high: parseFloat(cols[2]),
            low: parseFloat(cols[3]),
            close: close,
            value: close
        });
    }
    return dailyData;
}

export async function fetchWorkspaces() {
    const res = await fetch('/api/workspaces');
    if (!res.ok) throw new Error('Failed to fetch workspaces');
    return await res.json();
}

export async function saveWorkspace(name, state) {
    const res = await fetch(`/api/workspaces?name=${name}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(state)
    });
    if (!res.ok) throw new Error(`Failed to save workspace ${name}`);
    return await res.json();
}

export async function loadWorkspace(name) {
    const res = await fetch(`/api/workspaces?name=${name}`);
    if (!res.ok) throw new Error(`Failed to load workspace ${name}`);
    return await res.json();
}

export async function deleteWorkspace(name) {
    const res = await fetch('/api/workspaces?name=' + name, { method: 'DELETE' });
    if (!res.ok) throw new Error(`Failed to delete workspace ${name}`);
    return await res.json();
}
