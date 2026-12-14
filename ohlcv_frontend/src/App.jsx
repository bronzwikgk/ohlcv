import React, { useState, useEffect } from 'react';
import './App.css';
import { loadState, saveState, fetchStockData } from './api';
import ChartContainer from './ChartContainer';
import PropertyInspector from './PropertyInspector';

function App() {
  const [loading, setLoading] = useState(true);
  const [state, setState] = useState(null);
  const [chartData, setChartData] = useState({});

  useEffect(() => {
    const initialState = loadState();
    setState(initialState);
    
    const loadData = async () => {
      const dataMap = {};
      const stocks = initialState.stocks.length > 0 ? initialState.stocks : ['AAPL'];
      for (const symbol of stocks) {
        const res = await fetchStockData(symbol, initialState.timeframes[symbol] || 'daily');
        dataMap[symbol] = res.data;
      }
      setChartData(dataMap);
      setLoading(false);
    };
    
    loadData();
  }, []);

  // Sync state to local storage when it changes
  useEffect(() => {
    if (state) saveState(state);
  }, [state]);

  if (loading || !state) return <div style={{padding: '20px'}}>Loading OHLCV React Studio...</div>;

  const mainStock = state.stocks.length > 0 ? state.stocks[0] : 'AAPL';
  const data = chartData[mainStock] || [];
  const markersState = (state.markers && state.markers[mainStock]) || [];

  return (
    <main>
      

      <section className="canvas-area">
        <header className="app-header">
          <h1>Chart Studio</h1>
        </header>
        <div className="plot-container">
           <article className="plot-panel" style={{height: '500px'}}>
               <header style={{display:'flex', justifyContent:'space-between', paddingBottom:'8px', borderBottom:'1px solid #eee', marginBottom:'8px'}}>
                 <span style={{fontWeight:'bold'}}>{mainStock} · Price Action</span>
               </header>
               <ChartContainer data={data} markersState={markersState} />
           </article>
        </div>
      </section>
    </main>
  );
}

export default App;
