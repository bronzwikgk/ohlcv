/**
 * chartRenderer.js
 * Encapsulates the configuration and creation of Lightweight Charts.
 */

export const commonChartConfig = {
    layout: { background: { color: '#ffffff' }, textColor: '#111111' },
    grid: { vertLines: { color: '#e5e5e5' }, horzLines: { color: '#e5e5e5' } },
    crosshair: { mode: LightweightCharts.CrosshairMode.Normal },
    timeScale: { 
        borderColor: '#b0b0b0', 
        fixLeftEdge: window.CURRENT_APP_MODE === 'profiles', 
        fixRightEdge: window.CURRENT_APP_MODE === 'profiles', 
        rightOffset: window.CURRENT_APP_MODE === 'profiles' ? 0 : 12 
    },
    rightPriceScale: { visible: false },
    leftPriceScale: { visible: true, borderColor: '#b0b0b0', minimumWidth: 60 }
};

export function createStockChart(container, options = {}) {
    const config = { ...commonChartConfig, ...options };
    return LightweightCharts.createChart(container, {
        width: container.clientWidth,
        height: container.clientHeight,
        ...config
    });
}

export function applyMarkers(series, markersData) {
    if (!series || !markersData || markersData.length === 0) return;
    
    // Sort markers by time as required by LightweightCharts
    const sortedMarkers = markersData.slice().sort((a, b) => {
        const timeA = new Date(a.time).getTime();
        const timeB = new Date(b.time).getTime();
        return timeA - timeB;
    });

    try {
        series.setMarkers(sortedMarkers);
    } catch (e) {
        console.error('Error applying markers', e);
    }
}
