const ROADS = ["north", "south", "east", "west"];
let currentModalRoad = null;

// ---------- Buttons ----------
document.getElementById("btn-mobile-on").addEventListener("click", async () => {
    await fetch("/api/source/mobile_on", { method: "POST" });
    setTimeout(() => location.reload(), 500);
});

document.getElementById("btn-mobile-off").addEventListener("click", async () => {
    await fetch("/api/source/mobile_off", { method: "POST" });
    setTimeout(() => location.reload(), 500);
});

document.getElementById("btn-recompute").addEventListener("click", async () => {
    await fetch("/api/recompute", { method: "POST" });
    await loadState();
    await loadHistory();
});

document.getElementById("btn-start").addEventListener("click", async () => {
    await fetch("/api/signal/start", { method: "POST" });
});

document.getElementById("btn-stop").addEventListener("click", async () => {
    await fetch("/api/signal/stop", { method: "POST" });
    await loadState();
});

// ---------- Modal controls ----------
document.getElementById("btn-modal-close").addEventListener("click", closeModal);
document.getElementById("btn-modal-fullscreen").addEventListener("click", () => {
    const img = document.getElementById("modal-img");
    if (img.requestFullscreen) {
        img.requestFullscreen();
    } else if (img.webkitRequestFullscreen) {
        img.webkitRequestFullscreen();
    }
});
document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeModal();
});

function openModal(road) {
    currentModalRoad = road;
    const modal = document.getElementById("modal");
    document.getElementById("modal-title").textContent = road.toUpperCase() + " ROAD";
    document.getElementById("modal-img").src = `/video/${road}?t=${Date.now()}`;
    modal.classList.add("active");
    updateModalStats();
}

function closeModal() {
    document.getElementById("modal").classList.remove("active");
    document.getElementById("modal-img").src = "";
    currentModalRoad = null;
    if (document.fullscreenElement) {
        document.exitFullscreen();
    }
}

function updateModalStats() {
    if (!currentModalRoad) return;
    fetch("/api/state")
        .then(r => r.json())
        .then(data => {
            const road = currentModalRoad;
            const stats = `
                <div>Vehicles: <span>${data.counts[road]}</span></div>
                <div>Density: <span class="density-${data.densities[road]}">${data.densities[road]}</span></div>
                <div>Green Time: <span>${data.green_times[road]}s</span></div>
                <div>Signal: <span>${data.current_signal[road]}</span></div>
            `;
            document.getElementById("modal-stats").innerHTML = stats;
        });
}

// ---------- Render ----------
function render(data) {
    const dash = document.getElementById("dashboard");

    if (dash.children.length === 0) {
        for (const road of ROADS) {
            const card = document.createElement("div");
            card.className = "card";
            card.id = `card-${road}`;
            card.innerHTML = `
                <div class="card-header">
                    <h2>${road.toUpperCase()} ROAD</h2>
                    <span class="source-badge ${data.source[road]}" id="source-${road}">
                        ${sourceLabel(data.source[road])}
                    </span>
                </div>
                <div class="video-wrap">
                    <img src="/video/${road}" alt="${road}">
                    <button class="maximize-btn" data-road="${road}" title="Maximize">🔍</button>
                </div>
                <div class="card-stats">
                    <div class="stat">
                        <div class="stat-value" id="vehicles-${road}">0</div>
                        <div class="stat-label">Vehicles</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value density-LOW" id="density-${road}">LOW</div>
                        <div class="stat-label">Density</div>
                    </div>
                    <div class="stat">
                        <div class="stat-value" id="green-${road}">15s</div>
                        <div class="stat-label">Green Time</div>
                    </div>
                </div>
                <div class="signal-row">
                    <div class="signal RED" id="signal-${road}">RED</div>
                    <div class="timer" id="timer-${road}">0s</div>
                </div>
            `;
            dash.appendChild(card);
        }

        // Maximize buttons के लिए click handler
        document.querySelectorAll(".maximize-btn").forEach(btn => {
            btn.addEventListener("click", (e) => {
                e.stopPropagation();
                openModal(btn.dataset.road);
            });
        });
    }

    let total = 0;
    for (const road of ROADS) {
        const card = document.getElementById(`card-${road}`);
        const signal = data.current_signal[road] || "RED";
        const isActive = data.running_signal === road;
        const remaining = isActive && (signal === "GREEN" || signal === "YELLOW")
                            ? data.remaining_time : 0;

        document.getElementById(`vehicles-${road}`).textContent = data.counts[road];
        total += data.counts[road];

        const dEl = document.getElementById(`density-${road}`);
        dEl.textContent = data.densities[road];
        dEl.className = `stat-value density-${data.densities[road]}`;

        document.getElementById(`green-${road}`).textContent = data.green_times[road] + "s";

        const sigEl = document.getElementById(`signal-${road}`);
        sigEl.textContent = signal;
        sigEl.className = `signal ${signal}`;

        document.getElementById(`timer-${road}`).textContent = remaining > 0 ? remaining + "s" : "—";

        const srcEl = document.getElementById(`source-${road}`);
        srcEl.textContent = sourceLabel(data.source[road]);
        srcEl.className = `source-badge ${data.source[road]}`;

        if (isActive) card.classList.add("active");
        else card.classList.remove("active");
    }

    document.getElementById("total-vehicles").textContent = total;
    document.getElementById("last-updated").textContent = data.last_updated || "—";

    const sig = data.running_signal
        ? `${data.running_signal.toUpperCase()} → ${data.current_state} (${data.remaining_time}s)`
        : "—";
    document.getElementById("signal-status").textContent = sig;

    // Modal खुला है तो stats update करें
    if (currentModalRoad) updateModalStats();
}

function sourceLabel(src) {
    return { "mobile": "📱 Mobile", "webcam": "📷 Webcam", "video": "🎞 Video" }[src] || src;
}

async function loadState() {
    try {
        const res = await fetch("/api/state");
        const data = await res.json();
        render(data);
    } catch (e) {}
}

async function loadHistory() {
    const res = await fetch("/api/history");
    const history = await res.json();

    if (history.length === 0) {
        document.getElementById("history").innerHTML = "<p>कोई record नहीं।</p>";
        return;
    }

    let html = "<table><tr><th>Time</th>";
    for (const r of ROADS) html += `<th>${r.toUpperCase()}</th>`;
    for (const r of ROADS) html += `<th>Green ${r.toUpperCase()}</th>`;
    html += "</tr>";

    for (const row of history) {
        html += `<tr><td>${row.timestamp}</td>`;
        for (const r of ROADS) html += `<td>${row.counts[r]}</td>`;
        for (const r of ROADS) html += `<td>${row.green_times[r]}s</td>`;
        html += "</tr>";
    }
    html += "</table>";
    document.getElementById("history").innerHTML = html;
}

setInterval(loadState, 1000);
loadState();
loadHistory();