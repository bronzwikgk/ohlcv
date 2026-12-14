/**
 * uiComponents.js
 * Contains native Web Components for the OHLCV application.
 */

export class OhlcvPricePanel extends HTMLElement {
    constructor() {
        super();
    }

    connectedCallback() {}

    render(stockSymbol, tf, state) {
        this.innerHTML = `
<li class="chart-panel price-panel">
    <header class="panel-header">
        <div class="title-and-legend">
            <span class="panel-title">Price Action</span>
            <span class="chart-legend" id="legend-${stockSymbol}-price"></span>
        </div>
        <div class="panel-controls" style="position: relative;">
            <button class="btn-icon" title="Colors" onclick="window.toggleColorMenu(this, '${stockSymbol}', 'price')"><i data-lucide="palette" style="width:14px;height:14px;pointer-events:none;"></i></button>
            <button class="btn-icon" title="Settings" onclick="this.closest('.chart-panel').querySelector('.panel-inspector-layer').classList.toggle('hidden')"><i data-lucide="settings" style="width:14px;height:14px;pointer-events:none;"></i></button>
            <button class="btn-icon" title="Minimize" onclick="this.closest('li').classList.toggle('minimized')"><i data-lucide="minus" style="width:14px;height:14px;pointer-events:none;"></i></button>
            <button class="btn-icon" title="Maximize" onclick="this.closest('li').classList.toggle('maximized')"><i data-lucide="maximize" style="width:14px;height:14px;pointer-events:none;"></i></button>
            <button class="btn-icon danger" title="Close" onclick="window.removePanel(this)"><i data-lucide="x" style="width:14px;height:14px;pointer-events:none;"></i></button>
        </div>
    </header>

    <section id="chart-${stockSymbol}-price" class="chart-canvas price-chart"></section>
</li>`;
        if (typeof lucide !== "undefined") lucide.createIcons({ root: this });
    }
}

customElements.define('ohlcv-price-panel', OhlcvPricePanel);
