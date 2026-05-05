const state = {
    websocket: null,
    heartbeat: null,
    summaryPoller: null,
    packets: [],
    paused: false,
    captureRunning: false,
    currentSessionId: null,
    currentSessionMeta: null,
    currentSummary: null,
    selectedPacketNo: null,
    renderQueued: false,
};

const refs = {
    connectionState: document.getElementById("connectionState"),
    captureState: document.getElementById("captureState"),
    heroInterface: document.getElementById("heroInterface"),
    heroSession: document.getElementById("heroSession"),
    heroPackets: document.getElementById("heroPackets"),
    interfaceSelect: document.getElementById("interfaceSelect"),
    sessionName: document.getElementById("sessionName"),
    captureFilter: document.getElementById("captureFilter"),
    captureFilterError: document.getElementById("captureFilterError"),
    importFile: document.getElementById("importFile"),
    importFileError: document.getElementById("importFileError"),
    importBtn: document.getElementById("importBtn"),
    displayFilter: document.getElementById("displayFilter"),
    displayFilterError: document.getElementById("displayFilterError"),
    searchInput: document.getElementById("searchInput"),
    startBtn: document.getElementById("startBtn"),
    stopBtn: document.getElementById("stopBtn"),
    pauseBtn: document.getElementById("pauseBtn"),
    clearBtn: document.getElementById("clearBtn"),
    applyFilterBtn: document.getElementById("applyFilterBtn"),
    clearFilterBtn: document.getElementById("clearFilterBtn"),
    exportPdfBtn: document.getElementById("exportPdfBtn"),
    exportCsvBtn: document.getElementById("exportCsvBtn"),
    downloadPcapBtn: document.getElementById("downloadPcapBtn"),
    saveSessionBtn: document.getElementById("saveSessionBtn"),
    discardSessionBtn: document.getElementById("discardSessionBtn"),
    tableBody: document.getElementById("packetTableBody"),
    tableStatus: document.getElementById("tableStatus"),
    packetDetails: document.getElementById("packetDetails"),
    summaryPanel: document.getElementById("summaryPanel"),
    sessionHistory: document.getElementById("sessionHistory"),
    toastStack: document.getElementById("toastStack"),
};

const statRefs = {
    total: document.getElementById("stat-total"),
    tcp: document.getElementById("stat-tcp"),
    udp: document.getElementById("stat-udp"),
    dns: document.getElementById("stat-dns"),
    http: document.getElementById("stat-http"),
    tls: document.getElementById("stat-tls"),
    arp: document.getElementById("stat-arp"),
    icmp: document.getElementById("stat-icmp"),
    other: document.getElementById("stat-other"),
};

const protocolClasses = {
    TCP: "tcp",
    UDP: "udp",
    DNS: "dns",
    HTTP: "http",
    TLS: "tls",
    ARP: "arp",
    ICMP: "icmp",
    OTHER: "other",
};

const validationConfig = {
    captureFilter: { label: "Capture filter", maxLength: 240 },
    displayFilter: { label: "Display filter", maxLength: 120 },
};

async function init() {
    bindEvents();
    connectWebSocket();
    await Promise.all([loadInterfaces(), loadSessions(), loadStatus()]);
}

function bindEvents() {
    refs.startBtn.addEventListener("click", startCapture);
    refs.importBtn.addEventListener("click", importCapture);
    refs.stopBtn.addEventListener("click", stopCapture);
    refs.pauseBtn.addEventListener("click", togglePause);
    refs.clearBtn.addEventListener("click", clearView);
    refs.applyFilterBtn.addEventListener("click", applyDisplayFilter);
    refs.clearFilterBtn.addEventListener("click", clearFilters);
    refs.searchInput.addEventListener("input", queueRender);
    refs.displayFilter.addEventListener("input", handleDisplayFilterInput);
    refs.captureFilter.addEventListener("input", validateCaptureFilterInput);
    refs.importFile.addEventListener("change", validateImportFileSelection);
    refs.exportPdfBtn.addEventListener("click", () => downloadArtifact("pdf"));
    refs.exportCsvBtn.addEventListener("click", () => downloadArtifact("csv"));
    refs.downloadPcapBtn.addEventListener("click", () => downloadArtifact("pcapng"));
    refs.saveSessionBtn.addEventListener("click", saveSession);
    refs.discardSessionBtn.addEventListener("click", discardSession);

    document.body.addEventListener("mousemove", (event) => {
        const x = (event.clientX / window.innerWidth - 0.5) * 2;
        const y = (event.clientY / window.innerHeight - 0.5) * 2;
        document.documentElement.style.setProperty("--mouse-x", x.toFixed(3));
        document.documentElement.style.setProperty("--mouse-y", y.toFixed(3));
    });
}

function connectWebSocket() {
    const protocol = window.location.protocol === "https:" ? "wss" : "ws";
    state.websocket = new WebSocket(`${protocol}://${window.location.host}/ws/packets`);

    state.websocket.addEventListener("open", () => {
        refs.connectionState.textContent = "WebSocket Online";
        refs.connectionState.style.color = "#7cffbd";
        if (state.heartbeat) {
            clearInterval(state.heartbeat);
        }
        state.heartbeat = window.setInterval(() => {
            if (state.websocket && state.websocket.readyState === WebSocket.OPEN) {
                state.websocket.send("ping");
            }
        }, 15000);
    });

    state.websocket.addEventListener("message", (event) => {
        const message = JSON.parse(event.data);
        if (message.type === "packet" && message.data) {
            ingestPacket(message.data);
        } else if (message.type === "summary" && message.data) {
            state.currentSummary = message.data;
            renderSummary();
            updateStats();
        } else if (message.type === "status") {
            showToast(message.message);
            if (message.message === "Capture stopped") {
                loadStatus();
            }
        }
    });

    state.websocket.addEventListener("close", () => {
        refs.connectionState.textContent = "WebSocket Reconnecting";
        refs.connectionState.style.color = "#ffbf5f";
        if (state.heartbeat) {
            clearInterval(state.heartbeat);
        }
        window.setTimeout(connectWebSocket, 1500);
    });
}

async function loadInterfaces() {
    try {
        const data = await fetchJSON("/interfaces");
        refs.interfaceSelect.innerHTML = "";
        data.interfaces.forEach((iface) => {
            const option = document.createElement("option");
            option.value = iface.id;
            option.textContent = `${iface.id} - ${iface.name}`;
            refs.interfaceSelect.appendChild(option);
        });
        if (refs.interfaceSelect.options.length) {
            refs.heroInterface.textContent = refs.interfaceSelect.options[refs.interfaceSelect.selectedIndex].textContent;
        }
        refs.interfaceSelect.addEventListener("change", () => {
            refs.heroInterface.textContent = refs.interfaceSelect.options[refs.interfaceSelect.selectedIndex].textContent;
        });
    } catch (error) {
        showToast(error.message, true);
    }
}

async function loadSessions() {
    try {
        const data = await fetchJSON("/sessions");
        renderSessionHistory(data.sessions || []);
    } catch (error) {
        showToast(error.message, true);
    }
}

async function loadStatus() {
    try {
        const data = await fetchJSON("/capture/status");
        state.captureRunning = Boolean(data.running);
        if (data.running) {
            state.currentSessionId = data.session_id;
            refs.heroSession.textContent = data.session_id;
            refs.captureState.textContent = "Capturing";
            refs.captureState.style.color = "#7cffbd";
            startSummaryPolling();
        } else {
            refs.captureState.textContent = "Idle";
            refs.captureState.style.color = "#8ba5c2";
            stopSummaryPolling();
            if (data.pending_session) {
                state.currentSessionId = data.pending_session.id;
                state.currentSessionMeta = data.pending_session;
                refs.heroSession.textContent = data.pending_session.id;
            } else {
                state.currentSessionId = null;
                state.currentSessionMeta = null;
                refs.heroSession.textContent = "No active session";
            }
        }
        updateControls();
        updateActionButtons();
    } catch (error) {
        showToast(error.message, true);
    }
}

async function startCapture() {
    if (!validateCaptureFilterInput()) {
        showToast(refs.captureFilterError.textContent || "Capture filter is invalid", true);
        return;
    }

    try {
        const response = await fetchJSON("/capture/start", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                interface_id: refs.interfaceSelect.value,
                capture_filter: refs.captureFilter.value.trim(),
                session_name: refs.sessionName.value.trim() || "Capture Session",
            }),
        });

        state.captureRunning = true;
        state.currentSessionId = response.session_id;
        state.currentSessionMeta = null;
        state.currentSummary = null;
        state.selectedPacketNo = null;
        state.packets = [];
        refs.heroSession.textContent = response.session_id;
        refs.heroPackets.textContent = "0";
        refs.captureState.textContent = "Capturing";
        refs.captureState.style.color = "#7cffbd";
        refs.tableStatus.textContent = "Streaming";
        refs.packetDetails.innerHTML = `<div class="detail-empty">Select a packet row to inspect its fields.</div>`;
        renderSummary();
        queueRender();
        updateControls();
        updateActionButtons();
        startSummaryPolling();
    } catch (error) {
        showToast(error.message, true);
    }
}

async function importCapture() {
    if (!validateImportFileSelection()) {
        showToast(refs.importFileError.textContent || "Select a CSV or JSON file to import", true);
        return;
    }

    try {
        const formData = new FormData();
        formData.append("file", refs.importFile.files[0]);
        formData.append("session_name", refs.sessionName.value.trim() || "Capture Session");

        const response = await fetchJSON("/capture/import", {
            method: "POST",
            body: formData,
        });

        hydrateSessionView(response.session, response.packets || [], response.summary, "Imported");
        refs.importFile.value = "";
        clearInputState(refs.importFile, refs.importFileError);
        await loadSessions();
        showToast(response.message || "Import complete");
    } catch (error) {
        showToast(error.message, true);
    }
}

async function stopCapture() {
    try {
        const response = await fetchJSON("/capture/stop", { method: "POST" });
        state.captureRunning = false;
        state.currentSessionId = response.session.id;
        state.currentSessionMeta = response.session;
        state.currentSummary = response.summary;
        refs.captureState.textContent = "Stopped";
        refs.captureState.style.color = "#ffbf5f";
        refs.tableStatus.textContent = "Frozen";
        refs.heroSession.textContent = response.session.id;
        renderSummary();
        updateStats();
        updateControls();
        updateActionButtons();
        stopSummaryPolling();
    } catch (error) {
        showToast(error.message, true);
    }
}

function togglePause() {
    state.paused = !state.paused;
    refs.pauseBtn.textContent = state.paused ? "Resume View" : "Pause View";
    refs.tableStatus.textContent = state.paused ? "Paused" : "Streaming";
    if (!state.paused) {
        queueRender();
    }
}

function clearView() {
    state.packets = [];
    state.selectedPacketNo = null;
    refs.heroPackets.textContent = "0";
    refs.packetDetails.innerHTML = `<div class="detail-empty">Select a packet row to inspect its fields.</div>`;
    queueRender();
}

function clearFilters() {
    refs.displayFilter.value = "";
    refs.searchInput.value = "";
    clearInputState(refs.displayFilter, refs.displayFilterError);
    queueRender();
}

function ingestPacket(packet) {
    state.packets.push(packet);
    if (state.packets.length > 5000) {
        state.packets = state.packets.slice(-5000);
    }
    refs.heroPackets.textContent = String(packet.no);
    if (!state.paused) {
        queueRender();
    }
}

function queueRender() {
    if (state.renderQueued) {
        return;
    }
    state.renderQueued = true;
    window.requestAnimationFrame(() => {
        state.renderQueued = false;
        renderTable();
    });
}

function renderTable() {
    const filtered = getVisiblePackets();
    if (!filtered.length) {
        refs.tableBody.innerHTML = `
            <tr class="empty-row">
                <td colspan="7">No packets match the current view.</td>
            </tr>
        `;
        return;
    }

    refs.tableBody.innerHTML = filtered.map((packet) => {
        const protocol = normalizeProtocol(packet.protocol);
        const selected = packet.no === state.selectedPacketNo ? "selected" : "";
        return `
            <tr class="${selected}" data-packet-no="${packet.no}">
                <td class="mono">${packet.no}</td>
                <td class="mono">${escapeHtml(packet.time)}</td>
                <td>${escapeHtml(packet.source)}</td>
                <td>${escapeHtml(packet.destination)}</td>
                <td><span class="protocol-pill ${protocolClasses[protocol]}">${protocol}</span></td>
                <td class="mono">${packet.length}</td>
                <td>${escapeHtml(packet.info)}</td>
            </tr>
        `;
    }).join("");

    refs.tableBody.querySelectorAll("tr[data-packet-no]").forEach((row) => {
        row.addEventListener("click", () => {
            state.selectedPacketNo = Number(row.dataset.packetNo);
            renderPacketDetails();
            renderTable();
        });
    });
}

function renderPacketDetails() {
    const packet = state.packets.find((item) => item.no === state.selectedPacketNo);
    if (!packet) {
        refs.packetDetails.innerHTML = `<div class="detail-empty">Select a packet row to inspect its fields.</div>`;
        return;
    }

    refs.packetDetails.innerHTML = `
        ${detailField("Packet Number", packet.no, true)}
        ${detailField("Time", packet.time, true)}
        ${detailField("Source", packet.source)}
        ${detailField("Destination", packet.destination)}
        ${detailField("Protocol", packet.protocol, true)}
        ${detailField("Length", packet.length, true)}
        ${detailField("Info", packet.info, false, true)}
    `;
}

function renderSummary() {
    const summary = state.currentSummary;
    if (!summary) {
        refs.summaryPanel.innerHTML = `<div class="detail-empty">Summary appears live during capture and expands after stop.</div>`;
        return;
    }

    const protocolItems = Object.entries(summary.protocol_breakdown || {})
        .map(([name, count]) => `<li>${name}: <strong>${count}</strong></li>`)
        .join("");
    const sourceItems = listItems(summary.top_source_ips || [], "No source data yet");
    const destinationItems = listItems(summary.top_destination_ips || [], "No destination data yet");
    const portItems = listItems(summary.top_ports || [], "No port data yet");

    refs.summaryPanel.innerHTML = `
        <div class="summary-top">
            <div class="summary-metric">
                <span>Total Packets</span>
                <strong>${summary.total_packets ?? 0}</strong>
            </div>
            <div class="summary-metric">
                <span>Total Bytes</span>
                <strong>${summary.total_bytes ?? 0}</strong>
            </div>
            <div class="summary-metric">
                <span>Duration</span>
                <strong>${formatNumber(summary.capture_duration_seconds)} s</strong>
            </div>
            <div class="summary-metric">
                <span>Avg PPS</span>
                <strong>${formatNumber(summary.average_packets_per_second)}</strong>
            </div>
        </div>
        <div class="summary-list">
            <span>Protocol Breakdown</span>
            <ul>${protocolItems}</ul>
        </div>
        <div class="summary-list">
            <span>Top Source IPs</span>
            <ul>${sourceItems}</ul>
        </div>
        <div class="summary-list">
            <span>Top Destination IPs</span>
            <ul>${destinationItems}</ul>
        </div>
        <div class="summary-list">
            <span>Top Ports</span>
            <ul>${portItems}</ul>
        </div>
    `;
}

function updateStats() {
    const summary = state.currentSummary || { protocol_breakdown: {} };
    statRefs.total.textContent = String(summary.total_packets || 0);
    statRefs.tcp.textContent = String(summary.protocol_breakdown?.TCP || 0);
    statRefs.udp.textContent = String(summary.protocol_breakdown?.UDP || 0);
    statRefs.dns.textContent = String(summary.protocol_breakdown?.DNS || 0);
    statRefs.http.textContent = String(summary.protocol_breakdown?.HTTP || 0);
    statRefs.tls.textContent = String(summary.protocol_breakdown?.TLS || 0);
    statRefs.arp.textContent = String(summary.protocol_breakdown?.ARP || 0);
    statRefs.icmp.textContent = String(summary.protocol_breakdown?.ICMP || 0);
    statRefs.other.textContent = String(summary.protocol_breakdown?.OTHER || 0);
}

function renderSessionHistory(sessions) {
    if (!sessions.length) {
        refs.sessionHistory.innerHTML = `<div class="detail-empty">Saved sessions will appear here.</div>`;
        return;
    }

    refs.sessionHistory.innerHTML = sessions.map((session) => `
        <div class="session-card">
            <div>
                <strong>${escapeHtml(session.name)}</strong>
                <span class="session-meta">${escapeHtml(session.id)}</span>
            </div>
            <div>
                <strong>${escapeHtml(session.interface_name)}</strong>
                <span class="session-meta">${formatDate(session.start_time)}</span>
            </div>
            <div>
                <strong>${session.total_packets}</strong>
                <span class="session-meta">Packets</span>
            </div>
            <div>
                <strong>${formatNumber(session.duration_seconds)} s</strong>
                <span class="session-meta">Duration</span>
            </div>
            <div class="session-actions">
                <button class="mini-btn" data-action="view" data-session-id="${session.id}">View Summary</button>
                <button class="mini-btn" data-action="csv" data-session-id="${session.id}">CSV</button>
                <button class="mini-btn" data-action="pdf" data-session-id="${session.id}">PDF</button>
                <button class="mini-btn" data-action="delete" data-session-id="${session.id}">Delete</button>
            </div>
        </div>
    `).join("");

    refs.sessionHistory.querySelectorAll("button[data-action]").forEach((button) => {
        button.addEventListener("click", async () => {
            const sessionId = button.dataset.sessionId;
            const action = button.dataset.action;
            if (action === "view") {
                await loadSessionDetails(sessionId);
            } else if (action === "delete") {
                await deleteSavedSession(sessionId);
            } else {
                downloadArtifact(action, sessionId);
            }
        });
    });
}

async function loadSessionDetails(sessionId) {
    try {
        const session = await fetchJSON(`/sessions/${sessionId}`);
        hydrateSessionView(session, session.packets || [], session.summary, "Reviewing");
    } catch (error) {
        showToast(error.message, true);
    }
}

async function saveSession() {
    if (!state.currentSessionId) {
        return;
    }
    try {
        const response = await fetchJSON(`/sessions/${state.currentSessionId}/save`, { method: "POST" });
        state.currentSessionMeta = response.session;
        updateActionButtons();
        await loadSessions();
        showToast("Session saved");
    } catch (error) {
        showToast(error.message, true);
    }
}

async function discardSession() {
    if (!state.currentSessionId) {
        return;
    }
    try {
        await fetchJSON(`/sessions/${state.currentSessionId}`, { method: "DELETE" });
        if (state.currentSessionMeta?.saved) {
            await loadSessions();
        }
        state.currentSessionId = null;
        state.currentSessionMeta = null;
        state.currentSummary = null;
        refs.heroSession.textContent = "No active session";
        renderSummary();
        updateStats();
        updateActionButtons();
        showToast("Session discarded");
    } catch (error) {
        showToast(error.message, true);
    }
}

async function deleteSavedSession(sessionId) {
    try {
        await fetchJSON(`/sessions/${sessionId}`, { method: "DELETE" });
        await loadSessions();
        if (state.currentSessionId === sessionId) {
            state.currentSessionId = null;
            state.currentSessionMeta = null;
            state.currentSummary = null;
            renderSummary();
            updateStats();
            updateActionButtons();
        }
        showToast("Session deleted");
    } catch (error) {
        showToast(error.message, true);
    }
}

function hydrateSessionView(session, packets, summary, captureStateLabel) {
    state.captureRunning = false;
    state.currentSessionId = session.id;
    state.currentSessionMeta = session;
    state.currentSummary = summary || null;
    state.selectedPacketNo = null;
    state.packets = Array.isArray(packets) ? packets : [];
    refs.heroInterface.textContent = session.interface_name || "Imported session";
    refs.heroSession.textContent = session.id;
    refs.heroPackets.textContent = String(summary?.total_packets ?? state.packets.length);
    refs.captureState.textContent = captureStateLabel;
    refs.captureState.style.color = "#8fd9ff";
    refs.tableStatus.textContent = state.packets.length ? "Loaded" : "Empty";
    refs.packetDetails.innerHTML = `<div class="detail-empty">Select a packet row to inspect its fields.</div>`;
    renderSummary();
    updateStats();
    queueRender();
    updateControls();
    updateActionButtons();
}

function handleDisplayFilterInput() {
    validateDisplayFilterInput();
    queueRender();
}

function applyDisplayFilter() {
    if (!validateDisplayFilterInput()) {
        showToast(refs.displayFilterError.textContent || "Display filter is invalid", true);
        return;
    }
    queueRender();
}

function updateControls() {
    refs.startBtn.disabled = state.captureRunning;
    refs.importBtn.disabled = state.captureRunning;
    refs.importFile.disabled = state.captureRunning;
    refs.stopBtn.disabled = !state.captureRunning;
    refs.pauseBtn.disabled = !state.captureRunning && state.packets.length === 0;
}

function updateActionButtons() {
    const hasSession = Boolean(state.currentSessionId);
    const saved = Boolean(state.currentSessionMeta?.saved);
    const hasPcap = Boolean(state.currentSessionMeta?.pcapng_path);
    refs.exportPdfBtn.disabled = !hasSession || state.captureRunning;
    refs.exportCsvBtn.disabled = !hasSession || state.captureRunning;
    refs.downloadPcapBtn.disabled = !hasPcap || state.captureRunning;
    refs.saveSessionBtn.disabled = !hasSession || state.captureRunning || saved;
    refs.discardSessionBtn.disabled = !hasSession || state.captureRunning;
}

function downloadArtifact(kind, sessionId = state.currentSessionId) {
    if (!sessionId) {
        return;
    }
    window.open(`/sessions/${sessionId}/download/${kind}`, "_blank");
}

function getVisiblePackets() {
    const displayFilter = validateDisplayFilterInput(false) ? refs.displayFilter.value.trim().toLowerCase() : "";
    const search = refs.searchInput.value.trim().toLowerCase();

    return state.packets
        .filter((packet) => matchesDisplayFilter(packet, displayFilter))
        .filter((packet) => matchesSearch(packet, search))
        .slice(-1000);
}

function matchesDisplayFilter(packet, filter) {
    if (!filter) {
        return true;
    }
    return [
        packet.protocol,
        packet.source,
        packet.destination,
        packet.info,
    ].some((value) => String(value).toLowerCase().includes(filter));
}

function matchesSearch(packet, search) {
    if (!search) {
        return true;
    }
    return [
        packet.source,
        packet.destination,
        packet.protocol,
        packet.length,
        packet.info,
    ].some((value) => String(value).toLowerCase().includes(search));
}

function startSummaryPolling() {
    stopSummaryPolling();
    state.summaryPoller = window.setInterval(async () => {
        try {
            const response = await fetchJSON("/summary/current");
            if (response.summary) {
                state.currentSummary = response.summary;
                renderSummary();
                updateStats();
            }
        } catch (error) {
            stopSummaryPolling();
        }
    }, 1500);
}

function stopSummaryPolling() {
    if (state.summaryPoller) {
        clearInterval(state.summaryPoller);
        state.summaryPoller = null;
    }
}

async function fetchJSON(url, options = {}) {
    const response = await fetch(url, options);
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(payload.detail || "Request failed");
    }
    return payload;
}

function showToast(message, isError = false) {
    const toast = document.createElement("div");
    toast.className = `toast ${isError ? "error" : ""}`;
    toast.textContent = message;
    refs.toastStack.appendChild(toast);
    window.setTimeout(() => {
        toast.remove();
    }, 3500);
}

function listItems(items, fallback) {
    if (!items.length) {
        return `<li>${fallback}</li>`;
    }
    return items.map(([name, count]) => `<li>${escapeHtml(String(name))}: <strong>${count}</strong></li>`).join("");
}

function detailField(label, value, mono = false, full = false) {
    return `
        <div class="detail-item ${full ? "full" : ""}">
            <span class="detail-label">${label}</span>
            <span class="detail-value ${mono ? "mono" : ""}">${escapeHtml(String(value))}</span>
        </div>
    `;
}

function escapeHtml(value) {
    return value
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

function formatNumber(value) {
    const number = Number(value || 0);
    return number.toFixed(number >= 10 || number === 0 ? 0 : 2);
}

function formatDate(value) {
    if (!value) {
        return "-";
    }
    return new Date(value).toLocaleString();
}

function normalizeProtocol(protocol) {
    const upper = String(protocol || "").toUpperCase();
    if (upper.includes("DNS")) return "DNS";
    if (upper.includes("HTTP")) return "HTTP";
    if (upper.includes("TLS") || upper.includes("SSL")) return "TLS";
    if (upper.includes("ARP")) return "ARP";
    if (upper.includes("ICMP")) return "ICMP";
    if (upper.includes("UDP")) return "UDP";
    if (upper.includes("TCP")) return "TCP";
    return "OTHER";
}

function validateCaptureFilterInput(showFeedback = true) {
    return validateTextInput(
        refs.captureFilter,
        refs.captureFilterError,
        validationConfig.captureFilter,
        showFeedback,
    );
}

function validateDisplayFilterInput(showFeedback = true) {
    return validateTextInput(
        refs.displayFilter,
        refs.displayFilterError,
        validationConfig.displayFilter,
        showFeedback,
    );
}

function validateImportFileSelection(showFeedback = true) {
    const file = refs.importFile.files?.[0];
    if (!file) {
        return applyInputValidation(
            refs.importFile,
            refs.importFileError,
            showFeedback ? "Select a CSV or JSON file to import" : "",
        );
    }

    const extension = file.name.toLowerCase().split(".").pop();
    const isValid = extension === "csv" || extension === "json";
    return applyInputValidation(
        refs.importFile,
        refs.importFileError,
        isValid ? "" : "Imported file must use the .csv or .json extension",
    );
}

function validateTextInput(input, feedback, config, showFeedback = true) {
    const value = input.value.trim();
    const error = getTextValidationError(value, config);
    return applyInputValidation(input, feedback, showFeedback ? error : "");
}

function getTextValidationError(value, config) {
    if (!value) {
        return "";
    }
    if (value.length > config.maxLength) {
        return `${config.label} must be ${config.maxLength} characters or less`;
    }
    for (const char of value) {
        const codePoint = char.charCodeAt(0);
        if (codePoint < 32 || codePoint === 127) {
            return `${config.label} contains unsupported control characters`;
        }
    }
    return getDelimiterError(value, config.label);
}

function getDelimiterError(value, label) {
    const stack = [];
    const pairs = { ")": "(", "]": "[", "}": "{" };
    let quoteState = "";

    for (const char of value) {
        if (char === "'" || char === '"') {
            if (quoteState === char) {
                quoteState = "";
            } else if (!quoteState) {
                quoteState = char;
            }
            continue;
        }
        if (quoteState) {
            continue;
        }
        if (char === "(" || char === "[" || char === "{") {
            stack.push(char);
            continue;
        }
        if (pairs[char]) {
            if (!stack.length || stack[stack.length - 1] !== pairs[char]) {
                return `${label} has mismatched brackets or parentheses`;
            }
            stack.pop();
        }
    }

    if (quoteState) {
        return `${label} has an unclosed quote`;
    }
    if (stack.length) {
        return `${label} has unclosed brackets or parentheses`;
    }
    return "";
}

function applyInputValidation(input, feedback, error) {
    if (error) {
        input.classList.add("invalid");
        feedback.textContent = error;
        return false;
    }
    clearInputState(input, feedback);
    return true;
}

function clearInputState(input, feedback) {
    input.classList.remove("invalid");
    feedback.textContent = "";
}

init();
