export class SMeter {
    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    constructor(container, options = {}) {
        this.container = typeof container === 'string'
            ? document.querySelector(container)
            : container;

        if (!this.container) {
            throw new Error('SMeter: Container element not found.');
        }

        const style = document.createElement('style');
        style.textContent = `
            .smeter-container {
                width: 150px;
                background: #1e1e1e;
                padding: 2px;
                border-radius: 6px;
                font-family: monospace;
                color: #ddd;
            }

            .smeter-container.disabled {
                opacity: 0.5;
                filter: grayscale(75%);
            }

            .smeter-header {
                display: flex;
                justify-content: space-between;
                font-size: 12px;
                margin-bottom: 3px;
            }

            .smeter-track {
                position: relative;
                height: 10px;
                background: #111;
                border-radius: 3px;
                overflow: hidden;
                border: 1px solid #333;
            }

            .smeter-fill {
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

            .smeter-scale {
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
            <div class="smeter-header">
                <span>SIGNAL</span>
                <span id="smeter-text">-73 dBm (S9)</span>
            </div>
            <div class="smeter-track">
                <div id="smeter-fill" class="smeter-fill"></div>
                <div class="s9-marker" title="S9 (-73 dBm)"></div>
            </div>
            <div class="smeter-scale">
                <span>S1</span>
                <span>S3</span>
                <span>S5</span>
                <span>S7</span>
                <span class="s9-label">S9</span>
                <span>+20</span>
                <span>+40</span>
                <span>+60</span>
            </div>
        `;

        this.container.classList.add('smeter-container');
        this.container.innerHTML = htmlSnippet;
    }

    setSMeter(dbm) {
        const minDbm = -127; // S0
        const maxDbm = -13;  // S9+60
        const clamped = Math.max(minDbm, Math.min(maxDbm, dbm));

        // Calculate percentage across total 114 dB span (-127 to -13)
        // Note: S9 (-73 dBm) sits at (-73 - -127) / 114 = 47.3%
        const pct = ((clamped - minDbm) / (maxDbm - minDbm)) * 100;
        document.getElementById('smeter-fill').style.width = `${pct}%`;

        const sText = clamped >= -73
            ? (clamped === -73 ? 'S9' : `S9+${Math.round(clamped + 73)}`)
            : `S${Math.max(0, Math.round((clamped + 127) / 6))}`;

        document.getElementById('smeter-text').textContent = `${clamped} dBm (${sText})`;
    }

    setEnabled(enabled) {
        this.container.classList.toggle("disabled", !enabled);
        if (!enabled)
            document.getElementById('smeter-text').textContent = 'Off';
    }
}
