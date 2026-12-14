/**
 * stateManager.js
 * Handles application state, sessionStorage persistence, and Virtual Block cache.
 */

const STATE_KEY = 'OHLCV_APP_STATE';

export class StateManager {
    constructor() {
        this.virtualBlocks = {};
        this.currentMode = 'charting';
        this.strategyFile = null;
        this.strategyTrades = {};
    }

    // --- Virtual Blocks ---
    setVirtualBlock(blockId, blockData) {
        this.virtualBlocks[blockId] = blockData;
        window.VIRTUAL_BLOCKS = this.virtualBlocks; // Legacy support
    }

    getVirtualBlock(blockId) {
        return this.virtualBlocks[blockId] || null;
    }

    clearVirtualBlocks() {
        this.virtualBlocks = {};
        window.VIRTUAL_BLOCKS = {};
    }

    // --- Session Persistence ---
    saveProfileState(state) {
        sessionStorage.setItem('PROFILE_STATE', JSON.stringify(state));
    }

    loadProfileState() {
        const saved = sessionStorage.getItem('PROFILE_STATE');
        if (!saved) return null;
        try {
            return JSON.parse(saved);
        } catch (e) {
            return null;
        }
    }

    saveWorkspaceState(name, state) {
        // Fallback or local save
        localStorage.setItem(`WS_${name}`, JSON.stringify(state));
    }

    // Extracted DOM-based saveState (To be refactored further later)
    captureCurrentStateFromDOM(activeWorkspace) {
        const state = {
            stocks: [],
            timeframes: {},
            lookbacks: {},
            plots: {},
            overlays: {},
            markers: {},
            panels: [],
            strategyFile: window.CURRENT_STRATEGY_FILE
        };

        const stockCards = document.querySelectorAll('.stock-card');
        stockCards.forEach(card => {
            const header = card.querySelector('.stock-title');
            if (!header) return;
            
            // Reconstruct symbol from name (this is fragile but mirrors current app logic)
            // Ideally we'd store the symbol as a data attribute on the card
            let symbol = header.textContent;
            if (symbol.includes(' Block ')) {
                symbol = symbol.replace(' Block ', '_BLK_');
            } else {
                // If the app has window.TICKERS
                if (window.TICKERS) {
                    const t = window.TICKERS.find(t => t.name === symbol);
                    if (t) symbol = t.symbol;
                }
            }
            
            state.stocks.push(symbol);
            
            const tfInput = card.querySelector('.timeframe-input');
            if (tfInput) state.timeframes[symbol] = tfInput.value;
            
            const plotInput = card.querySelector('.plot-input');
            if (plotInput) state.plots[symbol] = plotInput.value;
            
            state.lookbacks[symbol] = {};
            state.overlays[symbol] = {};
            state.markers[symbol] = {};
            
            const panels = card.querySelectorAll('.chart-panel');
            panels.forEach(panel => {
                const isPrice = panel.classList.contains('price-panel');
                const panelType = isPrice ? 'price' : panel.dataset.derivId; // Requires data attribute
                
                if (!panelType) return;
                
                if (isPrice && !state.panels.some(p => p.derivId === 'price')) {
                     // Price is implicit, usually not in panels array
                } else if (!isPrice) {
                    const instanceId = panel.dataset.instanceId;
                    if (instanceId && !state.panels.some(p => p.instanceId === instanceId)) {
                        state.panels.push({ instanceId, derivId: panelType });
                    }
                }
            });
        });
        
        return state;
    }
}

export const stateManager = new StateManager();
