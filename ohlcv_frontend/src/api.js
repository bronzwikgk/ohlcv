export const loadState = () => {
  try {
    const s = localStorage.getItem('ohlcv_state_react');
    if (s) return JSON.parse(s);
  } catch (e) {}
  
  // Default state matches the backend defaults
  return {
    stocks: ['AAPL'], // Default placeholder
    timeframes: { 'AAPL': 'daily' },
    panels: [],
    lookbacks: {},
    plots: {},
    overlays: {},
    markers: {}
  };
};

export const saveState = (state) => {
  localStorage.setItem('ohlcv_state_react', JSON.stringify(state));
};

export const fetchStockData = async (symbol, tf = 'daily') => {
  try {
    const res = await fetch(`/api/data?stock=${symbol}&tf=${tf}`);
    if (!res.ok) throw new Error('Network error');
    return await res.json();
  } catch (err) {
    console.error(`Failed to fetch data for ${symbol}:`, err);
    return { data: [], derivData: {} };
  }
};
