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
async function selectSpot(element) {
    // console.log(element, element.dataset);
    const spotJson = element.dataset.row;
    // console.log(spotJson);

    sessionStorage.setItem('selectedSpot', spotJson);

    const obj = JSON.parse(spotJson);

    await parseSpotToForm({ spotId: obj.spotId, activator: obj.activator });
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

async function parseSpotToForm({ spotId, activator }) {
    setStatus(`Preparing ${activator}…`);
    try {
        const result = await apiRequest(
            `/api/spot/${encodeURIComponent(spotId)}/qso`,
        );
        selectedSpotId = spotId;
        selectedQso = JSON.parse(result.qso);

        getElement("qso-title").textContent =
            `${selectedQso.call} · ${selectedQso.sig} ${selectedQso.sig_info}`;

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

        // todo this should probably be UTC
        const now = new Date();
        const localTime = new Date(
            now.getTime() - now.getTimezoneOffset() * 60_000,
        ).toISOString().slice(0, 16);
        getElement("time_on").value = localTime;

        const editor = getElement("editor");
        editor.classList.remove("hidden");
        editor.scrollIntoView({ behavior: "smooth" });
        setStatus("Review the contact details, then log the QSO.");
        sessionStorage.setItem('current-spot-id', selectedSpotId);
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

    console.log(latest);
    if (Object.keys(latest).length !== 0)
        await parseSpotToForm({
            spotId: latest.spotId, 
            activator: latest.activator
        });
}

getElement("refresh").addEventListener("click", refreshList);
getElement("log").addEventListener("click", logSelectedQso);
getElement("clear").addEventListener("click", clearQso);
getElement("mode_select").addEventListener("change", changeFilter);
getElement("band_select").addEventListener("change", changeFilter);
getElement("continent_select").addEventListener("change", changeFilter);

updateAuthenticationView();

refreshList();
loadSessionData();

