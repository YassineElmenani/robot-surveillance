
from pathlib import Path
import uuid

from flask import Flask, jsonify, request, send_from_directory, render_template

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

# Allow images up to 10 MB
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

# Accepted image formats
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

# Initialize the database and captures folder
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
    })


# Receive and save robot status
@app.route("/api/robot/status", methods=["POST"])
def receive_robot_status():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON required"}), 400

    state = data.get("state")

    if state not in ["MOVING", "STOPPED"]:
        return jsonify({
            "error": "State must be MOVING or STOPPED"
        }), 400

    update_robot_status(state)

    return jsonify({
        "message": "Robot status saved successfully",
        "robot": get_robot_status()
    }), 200


# Retrieve the latest robot status
@app.route("/api/robot/status", methods=["GET"])
def read_robot_status():

    status = get_robot_status()

    if status is None:
        return jsonify({
            "message": "No robot status received yet"
        }), 404

    return jsonify(status), 200


# Receive a human detection and its snapshot
@app.route("/api/detections", methods=["POST"])
def receive_detection():

    # Read the confidence value from the form data
    confidence_value = request.form.get("confidence")

    # Read the uploaded image
    snapshot_file = request.files.get("snapshot")

    # Validate that both fields exist
    if confidence_value is None:
        return jsonify({
            "error": "Confidence value is required"
        }), 400

    if snapshot_file is None or snapshot_file.filename == "":
        return jsonify({
            "error": "Snapshot image is required"
        }), 400

    # Convert confidence to a number
    try:
        confidence = float(confidence_value)
    except ValueError:
        return jsonify({
            "error": "Confidence must be a number"
        }), 400

    # Validate the confidence range
    if not 0 <= confidence <= 1:
        return jsonify({
            "error": "Confidence must be between 0 and 1"
        }), 400

    # Check the image extension
    extension = Path(snapshot_file.filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "error": "Only JPG, JPEG and PNG images are allowed"
        }), 400

    # Generate a unique filename
    filename = f"{uuid.uuid4().hex}{extension}"

    # Build the destination path
    destination = CAPTURES_DIR / filename

    # Save the actual image
    snapshot_file.save(destination)

    # Store a relative path in SQLite
    snapshot_path = f"captures/{filename}"

    try:
        event_id = add_detection_event(
            confidence,
            snapshot_path
        )

    except Exception:
        # Remove the image if the database insertion fails
        destination.unlink(missing_ok=True)

        return jsonify({
            "error": "Could not save detection event"
        }), 500

    return jsonify({
        "message": "Detection event saved successfully",
        "event_id": event_id,
        "confidence": confidence,
        "snapshot_path": snapshot_path
    }), 201

# Retrieve detection history
@app.route("/api/detections", methods=["GET"])
def read_detection_history():

    events = get_detection_events()

    # Add a URL for displaying each snapshot
    for event in events:
        filename = Path(event["snapshot_path"]).name
        event["snapshot_url"] = f"/captures/{filename}"

    return jsonify({
        "count": len(events),
        "events": events
    }), 200

# Display a saved snapshot
@app.route("/captures/<filename>", methods=["GET"])
def get_snapshot(filename):

    return send_from_directory(CAPTURES_DIR, filename)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
