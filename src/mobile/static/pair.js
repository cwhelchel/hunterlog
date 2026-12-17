const getElement = (id) => document.getElementById(id);

let deviceToken = localStorage.getItem("device-token") || "";

function setStatus(message, isError = false) {
    const status = getElement("status");
    status.textContent = message;
    status.classList.toggle("error", isError);
}

async function apiRequest(path, options = {}) {
    const headers = {
        ...options.headers,
        Authorization: `Bearer ${deviceToken}`,
    };
    const response = await fetch(path, { ...options, headers });
    const data = await response.json();

    if (response.status === 401) {
        deviceToken = "";
        localStorage.removeItem("device-token");
        return null;
    }

    if (!response.ok) {
        throw new Error(data.message || "Request failed");
    }

    return data;
}

async function pair() {
    const code = getElement("code").value.trim();
    if (!code) {
        setStatus("Enter the access code shown on the desktop.", true);
        return;
    }

    console.log('paring with code', code);

    const params = new URLSearchParams({
        'code': code
    })

    const resp = await apiRequest(`/pair?${params}`, {
        method: "POST",
    });

    console.log('pair response', resp);

    if (resp.status === "paired") {
        const permanent_tok = resp.api_token;

        // update local var
        deviceToken = permanent_tok;

        // update storage
        localStorage.setItem("device-token", permanent_tok);

        const url = resp.redirect_url;
        console.log('redirect to', url);
        window.location.href = url;
    }
}

getElement("pair-btn").addEventListener("click", pair);
getElement("code").addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
        pair();
    }
});
