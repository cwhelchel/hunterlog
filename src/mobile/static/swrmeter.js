export class SwrMeter {
    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    constructor(container, options = {}) {
        this.container = typeof container === 'string'
            ? document.querySelector(container)
            : container;

        if (!this.container) {
            throw new Error('SwrMeter: Container element not found.');
        }

        const style = document.createElement('style');
        style.textContent = `
            .swrmeter-container {
                width: 150px;
                background: #1e1e1e;
                padding: 2px;
                border-radius: 6px;
                font-family: monospace;
                color: #ddd;
            }

            .swrmeter-container.disabled {
                filter: grayscale(75%);
                opacity: 0.5;
            }

            .swrmeter-header {
                display: flex;
                justify-content: space-between;
                font-size: 12px;
                margin-bottom: 3px;
            }

            .swrmeter-track {
                position: relative;
                height: 10px;
                background: #111;
                border-radius: 3px;
                overflow: hidden;
                border: 1px solid #333;
            }

            .swrmeter-fill {
                height: 100%;
                width: 47.3%;
                background: linear-gradient(90deg, #2ecc71 0%, #2ecc71 75.3%, #e74c3c 75.3%, #e74c3c 100%);
                transition: width 0.5s ease-out;
            }

            .s9-marker {
                position: absolute;
                left: 47.3%;
                top: 0;
                bottom: 0;
                width: 2px;
                background: #fff;
                opacity: 0.7;
            }

            .swrmeter-scale {
                display: flex;
                justify-content: space-between;
                font-size: 11px;
                margin-top: 4px;
                color: #888;
            }

            .s9-label {
                color: #e74c3c;
                font-weight: bold;
            }
        `;
        document.head.appendChild(style);

        const htmlSnippet = `
            <div class="swrmeter-header">
                <span>SWR</span>
                <span id="swrmeter-text">1.0</span>
            </div>
            <div class="swrmeter-track">
                <div id="swrmeter-fill" class="swrmeter-fill"></div>
                <div class="s9-marker" title="S9 (-73 dBm)"></div>
            </div>
            <div class="swrmeter-scale">
                <span>1.0</span>
                <span>1.5</span>
                <span>2.0</span>
                <span>2.5</span>
                <span class="s9-label">3.0</span>
            </div>
        `;

        this.container.classList.add('swrmeter-container');
        this.container.innerHTML = htmlSnippet;
    }

    setSwrMeter(dbm) {
        const minSwr = 1.0;
        const maxSwr = 3.0;
        const clamped = Math.max(minSwr, Math.min(maxSwr, dbm));

        // Calculate percentage across total span
        const pct = ((clamped - minSwr) / (maxSwr - minSwr)) * 100;
        document.getElementById('swrmeter-fill').style.width = `${pct}%`;

        const sText = dbm >= maxSwr
            ? 'HI SWR'
            : `${clamped}:1`;

        document.getElementById('swrmeter-text').textContent = `(${sText})`;
    }

    setEnabled(enabled) {
        this.container.classList.toggle("disabled", !enabled);
        if (!enabled) 
            document.getElementById('swrmeter-text').textContent = 'Off';
    }
}
