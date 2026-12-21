import { io } from "./lib/socket.io/socket.io.esm.min.js";

const getElement = (id) => document.getElementById(id);

let deviceToken = localStorage.getItem("device-token") || "";
let selectedSpotId = null;
let selectedQso = null;

function setStatus(message, isError = false) {
    const status = getElement("status");
    status.textContent = message;
    status.classList.toggle("error", isError);
}

function updateAuthenticationView() {
    getElement("auth").classList.toggle("hidden", Boolean(deviceToken));
}

function getSigIcon(sig) {
    if (sig === 'SOTA')
        return '<i class="fa-solid fa-mountain sota"></i>';
    else if (sig === 'POTA')
        return '<i class="fa-solid fa-tree pota"></i>';
    else if (sig === 'WWFF')
        return '<i class="fa-solid fa-leaf wwff"></i>';
    else if (sig === 'WWBOTA')
        return '<i class="fa-solid fa-explosion wwbota"></i>';
    else if (sig === 'WHOTA')
        return '<i class="fa-solid fa-stroopwafel whota"></i>';
    return sig;
}

async function apiRequest(path, options = {}) {
    let deviceToken = localStorage.getItem("device-token") || "";

    const headers = {
        ...options.headers,
        Authorization: `Bearer ${deviceToken}`,
    };
    const response = await fetch(path, { ...options, headers });
    const data = await response.json();

    if (response.status === 401) {
        deviceToken = "";
        localStorage.removeItem("device-token");
        updateAuthenticationView();
    }

    if (!response.ok) {
        throw new Error(data.message || "Request failed");
    }

    return data;
}

// called from templated spot button click
// eslint-disable-next-line @typescript-eslint/no-unused-vars
export async function selectSpot(element) {
    // console.log(element, element.dataset);
    const spotJson = element.dataset.row;
    // console.log(spotJson);

    sessionStorage.setItem('selectedSpot', spotJson);

    const obj = JSON.parse(spotJson);

    await parseSpotToForm({ spot: obj });

    await qsyToSpot({ freq: obj.frequency, mode: obj.mode });
}

async function getLatestSpot(spotJson) {

    const spot = JSON.parse(spotJson);

    if (spot === null) {
        return null;
    }

    const result = await apiRequest("/api/spot/query", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ activator: spot.activator, reference: spot.reference }),
    });

    console.log('queried result', result);

    if (Object.keys(result).length === 0) {
        console.log('returned spot is empty spot not found');
        return "";
    }
    return { spotId: result.spot_id, activator: result.activator };
}

async function parseSpotToForm({ spot }) {
    const activator = spot.activator;
    const spotId = spot.spotId;

    setStatus(`Preparing ${activator}…`);
    try {
        const result = await apiRequest(
            `/api/spot/${encodeURIComponent(spotId)}/qso`,
        );
        selectedSpotId = spotId;
        selectedQso = JSON.parse(result.qso);

        getElement("editor")?.classList.remove("hidden");

        getElement("qso-title").innerHTML =
            `${selectedQso.call} @ ${getSigIcon(selectedQso.sig)} ${selectedQso.sig_info} - ${spot.name}`;

        for (const field of [
            "call",
            "freq",
            "mode",
            "rst_sent",
            "rst_recv",
            "comment",
        ]) {
            getElement(field).value = selectedQso[field] || "";
        }

        if (spot["park_hunts"] > 0) {
            // hide the static atno badge
            getElement("atno-badge").classList.add("hidden");
        } else {
            getElement("atno-badge").classList.remove("hidden");
        }

        const opHunts = spot["op_hunts"];
        getElement("op-hunt-badge").textContent = `${opHunts} qsos with ${activator}`;
        if (opHunts > 0) {
            getElement("op-hunt-badge").classList.add("badge-success");
            getElement("op-hunt-badge").classList.remove("badge-warning");
        } else {
            getElement("op-hunt-badge").classList.remove("badge-success");
            getElement("op-hunt-badge").classList.add("badge-warning");
        }

        // todo this should probably be UTC
        const now = new Date();
        const localTime = new Date(
            now.getTime() - now.getTimezoneOffset() * 60_000,
        ).toISOString().slice(0, 16);
        getElement("time_on").value = localTime;

        setStatus("Review the contact details, then log the QSO.");
        window.scrollTo({ top: 0, behavior: "smooth" });

        sessionStorage.setItem('current-spot-id', selectedSpotId);
    } catch (error) {
        setStatus(error.message, true);
    }
}

async function qsyToSpot({ freq, mode }) {
    try {
        const result = await apiRequest("/api/qsy", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ freq: freq, mode: mode }),
        });
        if (result?.message)
            setStatus(result?.message, false);
    } catch (error) {
        setStatus(error.message, true);
    }
}

async function logSelectedQso() {
    if (!selectedQso || !selectedSpotId) {
        return;
    }

    const logButton = getElement("log");
    logButton.disabled = true;
    setStatus("Logging QSO…");

    try {
        const qso = { ...selectedQso };
        for (const field of [
            "call",
            "freq",
            "mode",
            "rst_sent",
            "rst_recv",
            "comment",
        ]) {
            qso[field] = getElement(field).value.trim();
        }

        qso.freq_rx = qso.freq;
        qso.time_on = new Date(getElement("time_on").value).toISOString();
        qso.qso_date = qso.time_on;

        const result = await apiRequest("/api/log", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ spot_id: selectedSpotId, qso }),
        });

        getElement("editor").classList.add("hidden");
        setStatus(result.message);

        sessionStorage.removeItem('selectedSpot');

        await refreshList();
    } catch (error) {
        setStatus(error.message, true);
    } finally {
        logButton.disabled = false;
    }
}

async function clearQso() {
    for (const field of [
        "call",
        "freq",
        "mode",
        "rst_sent",
        "rst_recv",
        "comment",
    ]) {
        getElement(field).value = "";
    }

    sessionStorage.removeItem('selectedSpot');
    getElement("editor").classList.add("hidden");

    setStatus("QSO cleared", false);
}

async function refreshList() {
    const deviceToken = localStorage.getItem("device-token");
    const options = {};

    setStatus("Loading spots…");

    if (deviceToken) {
        const headers = {
            ...options.headers,
            Authorization: `Bearer ${deviceToken}`,
        };

        try {
            const response = await fetch('/api/spots', { ...options, headers });
            if (response.status === 401) {
                localStorage.removeItem("device-token");
                updateAuthenticationView();
            }
            const html = await response.text();
            document.getElementById("spots").innerHTML = html;
        } catch (error) {
            setStatus(error.message, true);
        } finally {
            setStatus("");
        }
    }
}

async function changeFilter(evt) {
    console.log("changeModeFilter", evt);
    const filterName = evt.target.name;
    const val = evt.target.value.toUpperCase();
    const result = await apiRequest("/api/filter", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filter_type: filterName, filter_value: val }),
    });

    setStatus(result.message);
    await refreshList();
}

async function loadSessionData() {
    const spotJson = sessionStorage.getItem('selectedSpot');
    const latest = await getLatestSpot(spotJson);

    if (latest === null)
        return;

    if (Object.keys(latest).length !== 0) {
        // hydrate the old spotJson with new spotId
        const newSpot = JSON.parse(spotJson);
        newSpot.spotId = latest.spotId;
        await parseSpotToForm({ spot: newSpot });
    }
}

async function onSortChange(event) {
    if (event.target.name === 'sort') {
        console.log('Selected value:', event.target.value);
        const newVal = event.target.value;
        const _result = await apiRequest("/api/sort", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ sort_mode: newVal }),
        });

        refreshList();
    }
}

/*
*  html element event listener hookup
*/

getElement("refresh").addEventListener("click", refreshList);
getElement("log").addEventListener("click", logSelectedQso);
getElement("clear").addEventListener("click", clearQso);
getElement("mode_select").addEventListener("change", changeFilter);
getElement("band_select").addEventListener("change", changeFilter);
getElement("continent_select").addEventListener("change", changeFilter);
getElement('sort-form').addEventListener('change', onSortChange)

/*
*  Socket.IO events and listeners
*/

const token_for_socket_io = localStorage.getItem("device-token") || "";

var socket = io({
    auth: {
        token: token_for_socket_io
    }
});

socket.on("connect_error", (err) => {
  console.log("Connection rejected:", err.message);
});

socket.on('connect', function () {
    console.log('socket.io connected');

    socket.emit('handshake', { msg: 'connected' });

    // reset filters
    getElement("mode_select").value = "";
    getElement("band_select").value = "";
    getElement("continent_select").value = "";
    setStatus('Connected. Filters reset', false);

    // this was in main. add here b/c filters would get cleared after
    refreshList();
});

socket.on('handshake_resp', function (data) {
    console.log('the handshake response:', data);
});

socket.on('refresh_event', function (data) {
    console.log('refresh_event', data);
    refreshList();
});

socket.on('update_data', function (data) {
    console.log('update_data', data);
    getElement("rig-fx").textContent = data.freq;
    if (data.ptt) {
        getElement("tx-light").classList.add("is-on");
        getElement("tx-text").classList.add("is-on");
    } else {
        getElement("tx-light").classList.remove("is-on");
        getElement("tx-text").classList.remove("is-on");
    }

    getElement("s-meter").value = data.s_meter_dbm;
})


/*
 * main
 */

updateAuthenticationView();
loadSessionData();