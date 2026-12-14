export function computeMarkers(data, markersState, targetPanel = 'price') {
  let markersByPanel = {};
  let trendlineData = {};

  if (!markersState || markersState.length === 0) return { markersByPanel, trendlineData };

  const dData = data;
  if (!dData || dData.length === 0) return { markersByPanel, trendlineData };

  markersState.forEach(rule => {
    const rPanelId = rule.originPanelId || (rule.derivId?.startsWith('pivot') ? 'price' : rule.derivId) || 'price';
    if (rPanelId !== targetPanel) return;

    if (rule.derivId === 'swing_trendlines') {
      let lookback = 3;
      let tolerance = 0.5;
      let isBreakout = rule.operator === 'breakout';
      let maxBars = rule.maxBars || 100;
      let breakMode = rule.breakMode || 'close';

      let activeLines = [];
      let finishedLines = [];

      for (let i = lookback; i < dData.length - lookback; i++) {
        let isHigh = true;
        let isLow = true;
        for (let j = 1; j <= lookback; j++) {
          if (dData[i-j].high >= dData[i].high) isHigh = false;
          if (dData[i+j].high >= dData[i].high) isHigh = false;
          if (dData[i-j].low <= dData[i].low) isLow = false;
          if (dData[i+j].low <= dData[i].low) isLow = false;
        }

        if (isHigh) {
          activeLines.push({ startIdx: i, val: dData[i].high, type: 'Resistance', time: dData[i].time, invalidated: false });
        }
        if (isLow) {
          activeLines.push({ startIdx: i, val: dData[i].low, type: 'Support', time: dData[i].time, invalidated: false });
        }

        for (let j = activeLines.length - 1; j >= 0; j--) {
          const line = activeLines[j];
          if (i <= line.startIdx) continue;

          let maxVal = line.val * (1 + (tolerance/100));
          let minVal = line.val * (1 - (tolerance/100));
          
          let h = dData[i].high;
          let l = dData[i].low;
          let c = dData[i].close;

          let brokeSupport = false;
          let brokeResist = false;
          
          if (breakMode === 'close') {
             brokeResist = line.type === 'Resistance' && c > maxVal;
             brokeSupport = line.type === 'Support' && c < minVal;
          } else {
             brokeResist = line.type === 'Resistance' && h > maxVal;
             brokeSupport = line.type === 'Support' && l < minVal;
          }

          if (isBreakout && (brokeSupport || brokeResist)) {
            if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
            markersByPanel[targetPanel].push({ time: dData[i].time, position: line.type === 'Resistance' ? 'aboveBar' : 'belowBar', color: line.type === 'Resistance' ? '#ff1744' : '#00e676', shape: line.type === 'Resistance' ? 'arrowDown' : 'arrowUp', text: 'BRK' });
            line.invalidated = true;
            line.endIdx = i;
            finishedLines.push(line);
            activeLines.splice(j, 1);
            continue;
          }
          
          let bouncedSupport = line.type === 'Support' && l <= maxVal && l >= minVal && c > line.val;
          let bouncedResist = line.type === 'Resistance' && h >= minVal && h <= maxVal && c < line.val;

          if (!isBreakout && (bouncedSupport || bouncedResist)) {
            if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
            markersByPanel[targetPanel].push({ time: dData[i].time, position: line.type === 'Resistance' ? 'aboveBar' : 'belowBar', color: line.type === 'Resistance' ? '#ff1744' : '#00e676', shape: line.type === 'Resistance' ? 'arrowDown' : 'arrowUp', text: 'BNC' });
          }

          if (i - line.startIdx >= maxBars) {
            line.invalidated = true;
            line.endIdx = i;
            finishedLines.push(line);
            activeLines.splice(j, 1);
            continue;
          }

          if (isBreakout || (!isBreakout && (brokeSupport || brokeResist))) {
             line.invalidated = true;
             line.endIdx = i;
             finishedLines.push(line);
             activeLines.splice(j, 1);
          }
        }
      }
      activeLines.forEach(line => { line.endIdx = dData.length - 1; finishedLines.push(line); });
      if (!trendlineData[targetPanel]) trendlineData[targetPanel] = [];
      trendlineData[targetPanel] = trendlineData[targetPanel].concat(finishedLines);

    } else if (rule.derivId?.startsWith('pivot')) {
      let lookback = 5;
      let lookahead = 5;
      if (rule.overrideLookback) {
        const parts = String(rule.overrideLookback).split(':');
        lookback = parseInt(parts[0]) || 5;
        lookahead = parseInt(parts[1]) || lookback;
      }

      let rawPivots = [];
      for (let i = lookback; i < dData.length - lookahead; i++) {
        let hVal = dData[i].high;
        let lVal = dData[i].low;
        if (rule.derivId === 'pivot_zigzag') {
          hVal = dData[i].close;
          lVal = hVal;
        }

        let isHigh = true;
        let isLow = true;
        for (let j = 1; j <= lookback; j++) {
          let compH = rule.derivId === 'pivot_zigzag' ? dData[i-j].close : dData[i-j].high;
          let compL = rule.derivId === 'pivot_zigzag' ? dData[i-j].close : dData[i-j].low;
          if (compH >= hVal) isHigh = false;
          if (compL <= lVal) isLow = false;
        }
        for (let j = 1; j <= lookahead; j++) {
          let compH = rule.derivId === 'pivot_zigzag' ? dData[i+j].close : dData[i+j].high;
          let compL = rule.derivId === 'pivot_zigzag' ? dData[i+j].close : dData[i+j].low;
          if (compH >= hVal) isHigh = false;
          if (compL <= lVal) isLow = false;
        }

        const lblH = rule.showLabels ? hVal.toFixed(2) : 'H';
        const lblL = rule.showLabels ? lVal.toFixed(2) : 'L';
        const shapeH = rule.shape === 'circle' ? 'circle' : 'arrowDown';
        const shapeL = rule.shape === 'circle' ? 'circle' : 'arrowUp';

        if (isHigh && (rule.operator === '>' || rule.operator === 'both')) {
          if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
          markersByPanel[targetPanel].push({ time: dData[i].time, position: 'aboveBar', color: '#ff1744', shape: shapeH, text: lblH });
          if (rule.drawZigZag) rawPivots.push({ time: dData[i].time, val: hVal, idx: i, type: 'H' });
        }
        if (isLow && (rule.operator === '<' || rule.operator === 'both')) {
          if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
          markersByPanel[targetPanel].push({ time: dData[i].time, position: 'belowBar', color: '#00e676', shape: shapeL, text: lblL });
          if (rule.drawZigZag) rawPivots.push({ time: dData[i].time, val: lVal, idx: i, type: 'L' });
        }
      }
      if (rawPivots.length > 0 && rule.drawZigZag) {
        rawPivots.sort((a, b) => a.idx - b.idx);
        const points = rawPivots.map(p => ({time: p.time, value: p.val}));
        if (!trendlineData[targetPanel]) trendlineData[targetPanel] = [];
        trendlineData[targetPanel].push({ type: 'ZigZag', points });
      }
    } else {
      for (let i = 0; i < dData.length; i++) {
        const val = dData[i].close; // simplify for now, real app uses deriv data
        const thresh = rule.threshold !== undefined ? rule.threshold : (rule.val || 0);
        let matched = false;
        if (rule.operator === '>' && val > thresh) matched = true;
        if (rule.operator === '<' && val < thresh) matched = true;
        if (matched) {
          if (!markersByPanel[targetPanel]) markersByPanel[targetPanel] = [];
          markersByPanel[targetPanel].push({ time: dData[i].time, position: rule.operator === '>' ? 'aboveBar' : 'belowBar', color: rule.operator === '>' ? '#ff1744' : '#00e676', shape: rule.shape || 'arrowDown' });
        }
      }
    }
  });

  return { markersByPanel, trendlineData };
}
