import React, { useState } from 'react';

// Reusable Layer Component
const Layer = ({ title, children, defaultCollapsed = false }) => {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);
  
  return (
    <>
      <li 
        data-type="layer" 
        className={`layer-item ${collapsed ? 'collapsed' : ''}`} 
        onClick={() => setCollapsed(!collapsed)}
      >
        {title}
      </li>
      {!collapsed && React.Children.map(children, child => {
        if (!React.isValidElement(child)) return child;
        return React.cloneElement(child, {
          className: `${child.props.className || ''} child-of-layer`
        });
      })}
    </>
  );
};

export default function PropertyInspector({ state, setState, stockSymbol }) {
  const markers = (state.markers && state.markers[stockSymbol]) || [];

  const updateMarker = (idx, field, val) => {
    const newState = { ...state };
    newState.markers[stockSymbol][idx][field] = val;
    setState(newState);
  };

  const removeMarker = (idx) => {
    const newState = { ...state };
    newState.markers[stockSymbol].splice(idx, 1);
    setState(newState);
  };

  const addMarker = (template) => {
    const newState = { ...state };
    if (!newState.markers) newState.markers = {};
    if (!newState.markers[stockSymbol]) newState.markers[stockSymbol] = [];
    newState.markers[stockSymbol].push(template);
    setState(newState);
  };

  return (
    <aside className="sidebar">
      <section className="panel" id="panel-main">
        <header className="panel-header">
          <h2>{stockSymbol} · Layers</h2>
          <button type="button" aria-label="Collapse panel">▼</button>
        </header>
        <nav className="layer-tree">
          <ul>
            <Layer title="Price Action">
              <li data-type="plot">
                Candlestick <input type="checkbox" defaultChecked aria-label="Toggle plot" />
              </li>
              <li data-type="overlay">
                SMA 20 <input type="range" min="5" max="50" defaultValue="20" aria-label="SMA 20 period" />
              </li>
            </Layer>

            <Layer title="Market Structure">
              {markers.map((r, idx) => {
                if (r.derivId === 'pivot_zigzag') {
                   let lbL = 5, lbR = 5;
                   if (r.overrideLookback) {
                       const parts = r.overrideLookback.split(':');
                       lbL = parseInt(parts[0]) || 5;
                       lbR = parseInt(parts[1]) || lbL;
                   }

                   return (
                     <React.Fragment key={idx}>
                       <li data-type="layer" className="layer-item sub-layer" style={{marginLeft:'0.5rem', background:'transparent', borderLeft:'2px solid #2d6a9f', color:'#203a53', fontSize:'0.7rem'}}>
                         Pivot ZigZag
                         <button onClick={(e) => { e.stopPropagation(); removeMarker(idx); }} style={{marginLeft:'auto', color:'#c44f4f', background:'none', border:'none', fontSize:'0.65rem'}}>✖</button>
                       </li>
                       <li data-type="overlay" style={{marginLeft:'1.5rem'}}>
                         Mode 
                         <select value={r.operator} onChange={e => updateMarker(idx, 'operator', e.target.value)}>
                           <option value=">">Highs</option>
                           <option value="<">Lows</option>
                           <option value="both">Both</option>
                         </select>
                       </li>
                       <li data-type="overlay" style={{marginLeft:'1.5rem'}}>
                         Left Bars
                         <input type="number" value={lbL} onChange={e => updateMarker(idx, 'overrideLookback', `${e.target.value}:${lbR}:0`)} />
                       </li>
                       <li data-type="overlay" style={{marginLeft:'1.5rem'}}>
                         Right Bars
                         <input type="number" value={lbR} onChange={e => updateMarker(idx, 'overrideLookback', `${lbL}:${e.target.value}:0`)} />
                       </li>
                       <li data-type="plot" style={{marginLeft:'1.5rem'}}>
                         ZigZag Line
                         <input type="checkbox" checked={r.drawZigZag || false} onChange={e => updateMarker(idx, 'drawZigZag', e.target.checked)} />
                       </li>
                     </React.Fragment>
                   );
                }

                if (r.derivId === 'swing_trendlines') {
                   return (
                     <React.Fragment key={idx}>
                       <li data-type="layer" className="layer-item sub-layer" style={{marginLeft:'0.5rem', background:'transparent', borderLeft:'2px solid #2d6a9f', color:'#203a53', fontSize:'0.7rem'}}>
                         Swing Trendlines
                         <button onClick={(e) => { e.stopPropagation(); removeMarker(idx); }} style={{marginLeft:'auto', color:'#c44f4f', background:'none', border:'none', fontSize:'0.65rem'}}>✖</button>
                       </li>
                       <li data-type="overlay" style={{marginLeft:'1.5rem'}}>
                         Mode 
                         <select value={r.operator} onChange={e => updateMarker(idx, 'operator', e.target.value)}>
                           <option value="bounce">Bounce</option>
                           <option value="breakout">Breakout</option>
                         </select>
                       </li>
                       <li data-type="overlay" style={{marginLeft:'1.5rem'}}>
                         Fractal
                         <input type="number" value={r.val || 3} onChange={e => updateMarker(idx, 'val', parseFloat(e.target.value))} />
                       </li>
                     </React.Fragment>
                   );
                }

                return (
                   <React.Fragment key={idx}>
                     <li data-type="layer" className="layer-item sub-layer" style={{marginLeft:'0.5rem', background:'transparent', borderLeft:'2px solid #2d6a9f', color:'#203a53', fontSize:'0.7rem'}}>
                       {r.derivId}
                       <button onClick={(e) => { e.stopPropagation(); removeMarker(idx); }} style={{marginLeft:'auto', color:'#c44f4f', background:'none', border:'none', fontSize:'0.65rem'}}>✖</button>
                     </li>
                     <li data-type="overlay" style={{marginLeft:'1.5rem'}}>
                       Logic 
                       <select value={r.operator} onChange={e => updateMarker(idx, 'operator', e.target.value)}>
                         <option value=">">&gt;</option>
                         <option value="<">&lt;</option>
                       </select>
                     </li>
                     <li data-type="overlay" style={{marginLeft:'1.5rem'}}>
                       Threshold
                       <input type="number" value={r.val || 0} onChange={e => updateMarker(idx, 'val', parseFloat(e.target.value))} />
                     </li>
                   </React.Fragment>
                );
              })}
            </Layer>
            
            <li style={{padding: '8px', borderTop: '1px solid #eef2f6', marginTop: '8px'}}>
               <select style={{width:'100%', maxWidth:'100%'}} onChange={(e) => { if(e.target.value) addMarker(JSON.parse(e.target.value)); e.target.value=''; }}>
                  <option value="">+ Add Layer...</option>
                  <option value='{"derivId":"pivot_zigzag", "operator":">", "val":0, "shape":"arrowDown", "overrideLookback":"5:5:0", "drawZigZag":true}'>Pivot ZigZag</option>
                  <option value='{"derivId":"swing_trendlines", "operator":"bounce", "val":3, "shape":"arrowUp"}'>Swing Trendline</option>
                  <option value='{"derivId":"rsi", "operator":">", "val":70}'>RSI Condition</option>
               </select>
            </li>
          </ul>
        </nav>
      </section>
    </aside>
  );
}
