
// =========================================
// ROBOT SURVEILLANCE DASHBOARD
// =========================================

const POLLING_INTERVAL = 3000;

let lastEventsSignature = null;
const knownEventIds = new Set();
let hasLoadedInitialEvents = false;

// -----------------------------------------
// Helper: Request JSON from Flask
// -----------------------------------------

async function fetchJSON(url) {

    const response = await fetch(url, {
        method: "GET",
        headers: {
            "Accept": "application/json"
        },
        cache: "no-store"
    });

    const data = await response.json();

    if (!response.ok) {
        const error = new Error(
            data.error || data.message || "Request failed"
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

    if (isOnline) {
        indicator.textContent = "SYSTEM ONLINE";
        indicator.className = "system-label online";
    } else {
        indicator.textContent = "BACKEND OFFLINE";
        indicator.className = "system-label offline";
    }
}


// -----------------------------------------
// 2. Display robot status
// -----------------------------------------

function updateRobotStatus(robot) {

    const stateBadge = document.getElementById("robotState");
    const updatedText = document.getElementById("robotUpdated");

    if (!robot || !robot.state) {

        stateBadge.textContent = "WAITING FOR DATA";
        stateBadge.className = "status-badge unknown";

        updatedText.textContent = "No robot status received yet";

        return;
    }

    const state = robot.state.toUpperCase();

    stateBadge.textContent = state;

    if (state === "MOVING") {
        stateBadge.className = "status-badge moving";
    } else if (state === "STOPPED") {
        stateBadge.className = "status-badge stopped";
    } else {
        stateBadge.className = "status-badge unknown";
    }

    updatedText.textContent =
        "Last update: " + formatDate(robot.updated_at);
}


// -----------------------------------------
// 3. Display latest detection
// -----------------------------------------

function displayLatestDetection(event) {

    const emptyMessage = document.getElementById("emptySnapshot");
    const snapshot = document.getElementById("latestSnapshot");
    const info = document.getElementById("latestInfo");

    const confidence = document.getElementById("latestConfidence");
    const time = document.getElementById("latestTime");

    if (!event) {

        emptyMessage.hidden = false;
        snapshot.hidden = true;
        info.hidden = true;

        return;
    }

    emptyMessage.hidden = true;

    snapshot.src = event.snapshot_url;
    snapshot.hidden = false;

    snapshot.alt = "Human detection snapshot";

    snapshot.onerror = function () {
        snapshot.hidden = true;
        emptyMessage.textContent = "Could not load the detection image.";
        emptyMessage.hidden = false;
    };

    const score = Number(event.confidence);

    confidence.textContent =
        Number.isFinite(score)
            ? (score * 100).toFixed(1) + "%"
            : "Unavailable";

    time.textContent =
        "Detected: " + formatDate(event.detected_at);

    info.hidden = false;
}


// -----------------------------------------
// 4. Display detection history
// -----------------------------------------

function displayDetectionHistory(events) {

    const historyList = document.getElementById("historyList");

    historyList.replaceChildren();

    if (events.length === 0) {

        const message = document.createElement("p");

        message.className = "empty-message";
        message.textContent = "No detection events recorded yet.";

        historyList.appendChild(message);

        return;
    }

    events.forEach(event => {

        // Create the history row
        const item = document.createElement("div");
        item.className = "history-item";

        // Create a clickable image
        const link = document.createElement("a");
        link.href = event.snapshot_url;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        const image = document.createElement("img");

        image.src = event.snapshot_url;
        image.alt = "Human detection snapshot";

        link.appendChild(image);

        // Create event information
        const details = document.createElement("div");

        const title = document.createElement("strong");
        title.textContent = "Human detected";

        const time = document.createElement("p");
        time.textContent = formatDate(event.detected_at);

        const score = document.createElement("p");

        const confidence = Number(event.confidence);

        score.textContent = Number.isFinite(confidence)
            ? "Confidence: " + (confidence * 100).toFixed(1) + "%"
            : "Confidence unavailable";

        details.append(title, time, score);

        item.append(link, details);

        historyList.appendChild(item);
    });
}


// -----------------------------------------
// 5. Retrieve detection events
// -----------------------------------------


async function refreshDetections() {

    const data = await fetchJSON("/api/detections");

    const events = Array.isArray(data.events)
        ? data.events
        : [];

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

    // Identify events that arrived since the last update
    const newEvents = [];

    events.forEach(event => {

        const id = String(event.event_id);

        if (hasLoadedInitialEvents && !knownEventIds.has(id)) {
            newEvents.push(event);
        }

        knownEventIds.add(id);
    });

    // Display the latest detection and history
    displayLatestDetection(events.length > 0 ? events[0] : null);

    displayDetectionHistory(events);

    // Notify only about newly received events
    if (hasLoadedInitialEvents) {
        newEvents.reverse().forEach(showDetectionAlert);
    }

    hasLoadedInitialEvents = true;
}


// -----------------------------------------
// 6. Refresh all dashboard information
// -----------------------------------------

async function refreshDashboard() {

    try {

        // Check backend connection
        await fetchJSON("/api/health");

        updateConnectionStatus(true);

    } catch (error) {

        updateConnectionStatus(false);

        console.error("Backend connection error:", error);

        return;
    }


    // Retrieve robot status
    try {

        const robot = await fetchJSON("/api/robot/status");

        updateRobotStatus(robot);

    } catch (error) {

        if (error.status === 404) {

            updateRobotStatus(null);

        } else {

            console.error("Robot status error:", error);

            updateRobotStatus(null);
        }
    }


    // Retrieve detection history
    try {

        await refreshDetections();

    } catch (error) {

        console.error("Detection history error:", error);
    }
}


function showDetectionAlert(event) {

    const container = document.getElementById("alertContainer");

    const notification = document.createElement("div");
    notification.className = "detection-toast";

    const title = document.createElement("strong");
    title.textContent = "Human detected!";

    const confidence = document.createElement("p");
    confidence.textContent =
        "Confidence: " +
        (Number(event.confidence) * 100).toFixed(1) + "%";

    const timestamp = document.createElement("p");
    timestamp.textContent = formatDate(event.detected_at);

    notification.append(title, confidence, timestamp);
    container.prepend(notification);

    // Remove notification after 5 seconds
    setTimeout(() => {
        notification.classList.add("hide");

        setTimeout(() => notification.remove(), 300);
    }, 5000);
}

// -----------------------------------------
// 7. Start dashboard
// -----------------------------------------

refreshDashboard();

setInterval(refreshDashboard, POLLING_INTERVAL);
