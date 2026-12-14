import React, { useEffect, useRef } from 'react';
import { createChart, CandlestickSeries, LineSeries } from 'lightweight-charts';
import { computeMarkers } from './logic';

export default function ChartContainer({ data, markersState }) {
  const chartContainerRef = useRef(null);
  const chartInstanceRef = useRef(null);
  const seriesRef = useRef({});

  useEffect(() => {
    if (!chartContainerRef.current) return;

    const chart = createChart(chartContainerRef.current, {
      width: chartContainerRef.current.clientWidth,
      height: 500,
      layout: { background: { color: '#ffffff' }, textColor: '#111111' },
      grid: { vertLines: { color: '#e5e5e5' }, horzLines: { color: '#e5e5e5' } },
      timeScale: { borderColor: '#b0b0b0' },
    });
    
    chartInstanceRef.current = chart;

    const handleResize = () => {
      chart.applyOptions({ width: chartContainerRef.current.clientWidth });
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
    };
  }, []);

  useEffect(() => {
    if (!chartInstanceRef.current || !data || data.length === 0) return;
    const chart = chartInstanceRef.current;
    
    // Clear old series by rebuilding chart instance for simplicity or just tracking them.
    // Given the React lifecycle, tracking is better.
    if (!seriesRef.current.candle) {
        seriesRef.current.candle = chart.addSeries(CandlestickSeries, {
          upColor: '#26a69a', downColor: '#ef5350', borderVisible: false, wickUpColor: '#26a69a', wickDownColor: '#ef5350'
        });
    }
    
    seriesRef.current.candle.setData(data);

    // Compute markers
    const { markersByPanel, trendlineData } = computeMarkers(data, markersState, 'price');
    
    if (markersByPanel['price']) {
        seriesRef.current.candle.setMarkers(markersByPanel['price']);
    } else {
        seriesRef.current.candle.setMarkers([]);
    }

    // Handle trendlines/zigzag
    // In a real app we'd track dynamic series in an array and remove old ones
    if (seriesRef.current.dynamic) {
        seriesRef.current.dynamic.forEach(s => chart.removeSeries(s));
    }
    seriesRef.current.dynamic = [];

    if (trendlineData['price']) {
        trendlineData['price'].forEach(line => {
            const ls = chart.addSeries(LineSeries, {
                color: line.type === 'ZigZag' ? '#2196f3' : (line.type === 'Resistance' ? '#ff1744' : '#00e676'),
                lineWidth: 2, crosshairMarkerVisible: false, lastValueVisible: false, priceLineVisible: false
            });
            
            if (line.type === 'ZigZag') {
                ls.setData(line.points);
            } else {
                const points = data.slice(line.startIdx, line.endIdx + 1).map(d => ({ time: d.time, value: line.val }));
                ls.setData(points);
            }
            seriesRef.current.dynamic.push(ls);
        });
    }

  }, [data, markersState]);

  return (
    <div ref={chartContainerRef} style={{ width: '100%', height: '100%' }} />
  );
}
