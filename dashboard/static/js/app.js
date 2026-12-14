// =========================================
// VISIONGUARD — ROBOT SURVEILLANCE DASHBOARD
// =========================================

const POLLING_INTERVAL = 3000;

let lastEventsSignature = null;
const knownEventIds = new Set();
let hasLoadedInitialEvents = false;
let manualStatusRequestPending = false;

// -----------------------------------------
// Helper: Request JSON from Flask
// -----------------------------------------

async function fetchJSON(url, options = {}) {
    const headers = new Headers(options.headers || {});

    if (!headers.has("Accept")) {
        headers.set("Accept", "application/json");
    }

    const response = await fetch(url, {
        cache: "no-store",
        ...options,
        headers
    });

    let data = {};

    try {
        data = await response.json();
    } catch {
        // Keep an empty object when the response has no JSON body.
    }

    if (!response.ok) {
        const error = new Error(
            data.error || data.message || `Request failed (${response.status})`
        );
        error.status = response.status;
        throw error;
    }

    return data;
}


// -----------------------------------------
// Helper: Format date and time
// -----------------------------------------

function formatDate(value) {
    if (!value) {
        return "Time unavailable";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return date.toLocaleString();
}


// -----------------------------------------
// 1. Backend connection indicator
// -----------------------------------------

function updateConnectionStatus(isOnline) {
    const indicator = document.getElementById("connectionStatus");

    if (!indicator) return;

    if (isOnline) {
        indicator.textContent = "SYSTEM ONLINE";
        indicator.className = "system-label online";
    } else {
        indicator.textContent = "BACKEND OFFLINE";
        indicator.className = "system-label offline";
    }
}


// -----------------------------------------
// 2. Display robot status only
// -----------------------------------------

function updateRobotStatus(robot) {
    const stateBadge = document.getElementById("robotState");
    const stateText = document.getElementById("robotStateText");
    const track = document.getElementById("robotStateTrack");

    if (!stateBadge || !stateText || !track) return;

    const receivedState = robot && typeof robot.state === "string"
        ? robot.state.toUpperCase()
        : "MOVING";

    // The database accepts only MOVING or STOPPED. Use MOVING as the
    // display fallback if the status record has not been created yet.
    const state = receivedState === "STOPPED" ? "STOPPED" : "MOVING";
    const stateClass = state.toLowerCase();

    stateText.textContent = state;
    stateBadge.className = `status-badge ${stateClass}`;
    track.className = `robot-state-track-fill ${stateClass}`;
}


// -----------------------------------------
// 3. Hidden manual demo status shortcuts
// -----------------------------------------

async function setManualRobotStatus(state) {
    if (manualStatusRequestPending) return;

    if (state !== "MOVING" && state !== "STOPPED") return;

    manualStatusRequestPending = true;

    try {
        const data = await fetchJSON("/api/robot/manual-status", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ status: state })
        });

        updateRobotStatus(data.robot);
    } catch (error) {
        console.error("Could not update robot status:", error);
    } finally {
        manualStatusRequestPending = false;
    }
}

function initialiseManualStatusShortcuts() {
    document.addEventListener("keydown", event => {
        if (event.repeat || event.ctrlKey || event.altKey || event.metaKey) {
            return;
        }

        const activeElement = document.activeElement;
        const tagName = activeElement?.tagName;

        if (
            activeElement?.isContentEditable ||
            ["INPUT", "TEXTAREA", "SELECT"].includes(tagName)
        ) {
            return;
        }

        const key = event.key.toLowerCase();

        if (key === "m") {
            setManualRobotStatus("MOVING");
        } else if (key === "s") {
            setManualRobotStatus("STOPPED");
        }
    });
}


// -----------------------------------------
// 4. Display latest detection
// -----------------------------------------

function displayLatestDetection(event) {
    const emptyMessage = document.getElementById("emptySnapshot");
    const snapshot = document.getElementById("latestSnapshot");
    const info = document.getElementById("latestInfo");
    const confidence = document.getElementById("latestConfidence");
    const time = document.getElementById("latestTime");

    if (!event || !event.snapshot_url) {
        emptyMessage.hidden = false;
        emptyMessage.textContent = "No human detection received yet.";
        snapshot.hidden = true;
        info.hidden = true;
        return;
    }

    emptyMessage.hidden = true;
    snapshot.hidden = false;
    snapshot.src = event.snapshot_url;
    snapshot.alt = "Latest human detection snapshot";

    snapshot.onerror = function () {
        snapshot.hidden = true;
        emptyMessage.textContent = "Could not load the detection image.";
        emptyMessage.hidden = false;
    };

    const score = Number(event.confidence);
    confidence.textContent = Number.isFinite(score)
        ? `${(score * 100).toFixed(1)}%`
        : "Unavailable";

    time.textContent = formatDate(event.detected_at);
    info.hidden = false;
}


// -----------------------------------------
// 5. Display detection history
// -----------------------------------------

function displayDetectionHistory(events) {
    const historyList = document.getElementById("historyList");
    const historyCount = document.getElementById("historyCount");

    historyList.replaceChildren();

    if (historyCount) {
        historyCount.textContent = `${events.length} ${events.length === 1 ? "EVENT" : "EVENTS"}`;
    }

    if (events.length === 0) {
        const message = document.createElement("p");
        message.className = "empty-message";
        message.textContent = "No detection events recorded yet.";
        historyList.appendChild(message);
        return;
    }

    events.forEach(event => {
        const item = document.createElement("div");
        item.className = "history-item";

        if (event.snapshot_url) {
            const link = document.createElement("a");
            link.href = event.snapshot_url;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.setAttribute("aria-label", "Open detection snapshot in a new tab");

            const image = document.createElement("img");
            image.src = event.snapshot_url;
            image.alt = "Human detection snapshot";
            link.appendChild(image);
            item.appendChild(link);
        }

        const details = document.createElement("div");
        details.className = "history-details";

        const title = document.createElement("strong");
        title.textContent = "Human detected";

        const time = document.createElement("p");
        time.textContent = formatDate(event.detected_at);

        const score = document.createElement("p");
        const confidence = Number(event.confidence);
        score.textContent = Number.isFinite(confidence)
            ? `Confidence: ${(confidence * 100).toFixed(1)}%`
            : "Confidence unavailable";

        details.append(title, time, score);
        item.appendChild(details);
        historyList.appendChild(item);
    });
}


// -----------------------------------------
// 6. Retrieve detection events
// -----------------------------------------

async function refreshDetections() {
    const data = await fetchJSON("/api/detections");
    const events = Array.isArray(data.events) ? data.events : [];

    const signature = JSON.stringify(
        events.map(event => [
            event.event_id,
            event.snapshot_url,
            event.confidence,
            event.detected_at
        ])
    );

    if (signature === lastEventsSignature) {
        return;
    }

    lastEventsSignature = signature;
    const newEvents = [];

    events.forEach(event => {
        const id = String(event.event_id);

        if (hasLoadedInitialEvents && !knownEventIds.has(id)) {
            newEvents.push(event);
        }

        knownEventIds.add(id);
    });

    displayLatestDetection(events.length > 0 ? events[0] : null);
    displayDetectionHistory(events);

    if (hasLoadedInitialEvents) {
        newEvents.reverse().forEach(showDetectionAlert);
    }

    hasLoadedInitialEvents = true;
}


// -----------------------------------------
// 7. Detection notifications
// -----------------------------------------

function showDetectionAlert(event) {
    const container = document.getElementById("alertContainer");
    const notification = document.createElement("div");
    notification.className = "detection-toast";

    const title = document.createElement("strong");
    title.textContent = "Human detected!";

    const confidence = document.createElement("p");
    const score = Number(event.confidence);
    confidence.textContent = "Confidence: " + (
        Number.isFinite(score) ? (score * 100).toFixed(1) + "%" : "Unavailable"
    );

    const timestamp = document.createElement("p");
    timestamp.textContent = formatDate(event.detected_at);

    notification.append(title, confidence, timestamp);
    container.prepend(notification);

    setTimeout(() => {
        notification.classList.add("hide");
        setTimeout(() => notification.remove(), 300);
    }, 5000);
}


// -----------------------------------------
// 8. Refresh dashboard data
// -----------------------------------------

async function refreshDashboard() {
    try {
        await fetchJSON("/api/health");
        updateConnectionStatus(true);
    } catch (error) {
        updateConnectionStatus(false);
        console.error("Backend connection error:", error);
        return;
    }

    try {
        const robot = await fetchJSON("/api/robot/status");
        updateRobotStatus(robot);
    } catch (error) {
        console.error("Robot status error:", error);
        updateRobotStatus(null);
    }

    try {
        await refreshDetections();
    } catch (error) {
        console.error("Detection history error:", error);
    }
}


// -----------------------------------------
// 9. Start dashboard
// -----------------------------------------

initialiseManualStatusShortcuts();
refreshDashboard();
setInterval(refreshDashboard, POLLING_INTERVAL);
