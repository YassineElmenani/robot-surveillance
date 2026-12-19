import os
import json
import uuid
import hmac
import math

from pathlib import Path

from flask import (
    Flask,
    jsonify,
    request,
    send_from_directory,
    render_template
)

from database import (
    init_db,
    update_robot_status,
    get_robot_status,
    add_detection_event,
    get_detection_events
)


app = Flask(__name__)

# Dashboard folders
BASE_DIR = Path(__file__).resolve().parent
CAPTURES_DIR = BASE_DIR / "captures"

# Server configuration
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

# Optional API key for Raspberry Pi requests
API_KEY = os.environ.get("DASHBOARD_API_KEY")

# Initialize database and captures folder
init_db()
CAPTURES_DIR.mkdir(parents=True, exist_ok=True)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health", methods=["GET"])
def health_check():
    return jsonify({
        "status": "OK",
        "message": "Backend is working"
    }), 200


# -----------------------------------------
# ROBOT STATUS
# -----------------------------------------


# Receive robot status from the Raspberry Pi (API-key protected).
@app.route("/api/robot/status", methods=["POST"])
def receive_robot_status():
    if API_KEY and not hmac.compare_digest(
        request.headers.get("X-API-Key", ""),
        API_KEY
    ):
        return jsonify({
            "ok": False,
            "error": "unauthorized"
        }), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "ok": False,
            "error": "Valid JSON required"
        }), 400

    device_id = data.get("device_id")
    state = data.get("status")
    pi_timestamp = data.get("timestamp")

    if not isinstance(device_id, str) or not device_id.strip():
        return jsonify({
            "ok": False,
            "error": "device_id is required"
        }), 400

    if state not in ["MOVING", "STOPPED"]:
        return jsonify({
            "ok": False,
            "error": "status must be MOVING or STOPPED"
        }), 400

    if not isinstance(pi_timestamp, str) or not pi_timestamp.strip():
        return jsonify({
            "ok": False,
            "error": "timestamp is required"
        }), 400

    update_robot_status(state, device_id.strip(), pi_timestamp.strip())

    return jsonify({
        "ok": True,
        "robot": get_robot_status()
    }), 200


# Manual demonstration control from the dashboard itself.
# This route is intentionally restricted to the local PC/browser.
@app.route("/api/robot/manual-status", methods=["POST"])
def set_manual_robot_status():
    if request.remote_addr not in {"127.0.0.1", "::1"}:
        return jsonify({
            "ok": False,
            "error": "Manual status control is only available locally"
        }), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "ok": False,
            "error": "Valid JSON required"
        }), 400

    state = data.get("status")

    if state not in ["MOVING", "STOPPED"]:
        return jsonify({
            "ok": False,
            "error": "status must be MOVING or STOPPED"
        }), 400

    # This is a presentation/demo value, not a measurement from the robot.
    # Keep the Pi's authenticated endpoint unchanged.
    update_robot_status(state, "manual-dashboard", None)

    return jsonify({
        "ok": True,
        "robot": get_robot_status()
    }), 200


@app.route("/api/robot/status", methods=["GET"])
def read_robot_status():
    status = get_robot_status()

    if status is None:
        return jsonify({
            "message": "No robot status received yet"
        }), 404

    return jsonify(status), 200


# -----------------------------------------
# HUMAN DETECTION EVENT
# -----------------------------------------


@app.route("/api/events", methods=["POST"])
def receive_event():
    # Check API key only if authentication is enabled.
    if API_KEY and not hmac.compare_digest(
        request.headers.get("X-API-Key", ""),
        API_KEY
    ):
        return jsonify({
            "ok": False,
            "error": "unauthorized"
        }), 401

    # Read JSON event and uploaded snapshot.
    event_text = request.form.get("event")
    snapshot_file = request.files.get("snapshot")

    if not event_text or snapshot_file is None:
        return jsonify({
            "ok": False,
            "error": "Event JSON and snapshot are required"
        }), 400

    # Parse JSON.
    try:
        event = json.loads(event_text)
    except (ValueError, TypeError):
        return jsonify({
            "ok": False,
            "error": "Invalid event JSON"
        }), 400

    if not isinstance(event, dict):
        return jsonify({
            "ok": False,
            "error": "Event must be a JSON object"
        }), 400

    # Validate event ID.
    try:
        event_id = str(uuid.UUID(event.get("event_id", "")))
    except (ValueError, TypeError, AttributeError):
        return jsonify({
            "ok": False,
            "error": "A valid UUID event_id is required"
        }), 400

    event["event_id"] = event_id

    # Validate required text fields.
    device_id = event.get("device_id")
    event_type = event.get("event_type")
    pi_timestamp = event.get("timestamp")
    snapshot_filename = event.get("snapshot_filename")

    if not isinstance(device_id, str) or not device_id.strip():
        return jsonify({
            "ok": False,
            "error": "device_id is required"
        }), 400

    if event_type != "HUMAN_DETECTED":
        return jsonify({
            "ok": False,
            "error": "event_type must be HUMAN_DETECTED"
        }), 400

    if not isinstance(pi_timestamp, str) or not pi_timestamp.strip():
        return jsonify({
            "ok": False,
            "error": "timestamp is required"
        }), 400

    if not isinstance(snapshot_filename, str) or not snapshot_filename.strip():
        return jsonify({
            "ok": False,
            "error": "snapshot_filename is required"
        }), 400

    if len(device_id) > 100 or len(snapshot_filename) > 255:
        return jsonify({
            "ok": False,
            "error": "One of the text fields is too long"
        }), 400

    # Validate overall confidence score.
    score_value = event.get("score")

    if isinstance(score_value, bool):
        return jsonify({
            "ok": False,
            "error": "score must be a number"
        }), 400

    try:
        score = float(score_value)
    except (ValueError, TypeError):
        return jsonify({
            "ok": False,
            "error": "score must be a number"
        }), 400

    if not math.isfinite(score) or not 0 <= score <= 1:
        return jsonify({
            "ok": False,
            "error": "score must be between 0 and 1"
        }), 400

    event["score"] = score

    # Validate detection details.
    detections = event.get("detections")

    if not isinstance(detections, list) or not detections:
        return jsonify({
            "ok": False,
            "error": "At least one detection is required"
        }), 400

    for detection in detections:
        if not isinstance(detection, dict):
            return jsonify({
                "ok": False,
                "error": "Each detection must be a JSON object"
            }), 400

        if detection.get("class") != "person":
            return jsonify({
                "ok": False,
                "error": "Detection class must be person"
            }), 400

        try:
            detection_confidence = float(detection["confidence"])
            bbox = detection["bbox"]

            if (
                isinstance(detection["confidence"], bool)
                or not 0 <= detection_confidence <= 1
            ):
                raise ValueError

            if (
                not isinstance(bbox, list)
                or len(bbox) != 4
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, (int, float))
                    or not math.isfinite(value)
                    for value in bbox
                )
            ):
                raise ValueError

        except (KeyError, ValueError, TypeError, OverflowError):
            return jsonify({
                "ok": False,
                "error": "Invalid detection confidence or bounding box"
            }), 400

        detection["confidence"] = detection_confidence

    # Validate uploaded image.
    if not snapshot_file.filename:
        return jsonify({
            "ok": False,
            "error": "Snapshot filename is missing"
        }), 400

    extension = Path(snapshot_file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "ok": False,
            "error": "Only JPG, JPEG and PNG images are allowed"
        }), 400

    # Generate a safe server-side filename.
    filename = f"{uuid.uuid4().hex}{extension}"
    destination = CAPTURES_DIR / filename
    snapshot_path = f"captures/{filename}"

    # Save image and event information.
    try:
        snapshot_file.save(destination)

        database_event_id, inserted = add_detection_event(
            event,
            snapshot_path
        )

        if not inserted:
            destination.unlink(missing_ok=True)

        return jsonify({
            "ok": True,
            "event_id": database_event_id,
            "source_event_id": event_id,
            "duplicate": not inserted,
            "snapshot_path": snapshot_path if inserted else None
        }), 201 if inserted else 200

    except Exception:
        destination.unlink(missing_ok=True)
        app.logger.exception("Could not save detection event")

        return jsonify({
            "ok": False,
            "error": "Could not save detection event"
        }), 500


# -----------------------------------------
# DETECTION HISTORY
# -----------------------------------------


@app.route("/api/detections", methods=["GET"])
def read_detection_history():
    events = get_detection_events()

    for event in events:
        if event["snapshot_path"]:
            filename = Path(event["snapshot_path"]).name
            event["snapshot_url"] = f"/captures/{filename}"
        else:
            event["snapshot_url"] = None

        if event["detections_json"]:
            event["detections"] = json.loads(event["detections_json"])
        else:
            event["detections"] = []

        event.pop("detections_json", None)

    return jsonify({
        "count": len(events),
        "events": events
    }), 200


# -----------------------------------------
# DISPLAY SAVED SNAPSHOTS
# -----------------------------------------


@app.route("/captures/<filename>", methods=["GET"])
def get_snapshot(filename):
    return send_from_directory(CAPTURES_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
