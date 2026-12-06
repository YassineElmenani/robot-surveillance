# Backend and dashboard – notes for integration

I prepared the Flask backend and the dashboard so the robot can send its status and human-detection events to one place.

The dashboard has three main things to show:

- whether the robot is `MOVING` or `STOPPED`;
- an alert when a human is detected;
- the image saved for that detection, with the previous detections in the history.

The backend receives the information, saves the robot status and detection details in SQLite, and stores the actual images in `dashboard/captures/`. The database keeps the path of each image, not the image itself.

The idea for integration is that you keep your existing camera and YOLO code. You only need to send the information from your code to the endpoints I prepared below. The Raspberry Pi does not need to access SQLite directly.

---

## 1. First, get the backend working on your computer

Before connecting anything to the Raspberry Pi, I suggest testing the backend on your own computer. This way, you can check that it works independently and understand what it expects.

Clone the branch that contains the backend and dashboard:

```bash
git clone --branch feature/vision-dashboard https://github.com/YassineElmenani/robot-surveillance.git
cd robot-surveillance
```

If you already cloned the repository, switch to the branch and get the latest version:

```bash
git switch feature/vision-dashboard
git pull
```

Create and activate a Python virtual environment.

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

On Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install the backend dependency:

```bash
python -m pip install -r dashboard/requirements.txt
```

Create the database:

```bash
python dashboard/database.py
```

Then start Flask:

```bash
python dashboard/app.py
```

Keep this terminal open while testing. Open the dashboard in your browser:

```text
http://127.0.0.1:5000/
```

You can check that Flask is running by opening:

```text
http://127.0.0.1:5000/api/health
```

At this point, you should see the dashboard page. The database and captures folder are created locally by the application setup.

## 2. Test it manually before connecting your code

These tests do not need the Raspberry Pi. They just send sample information to Flask so you can see how the backend responds.

Keep Flask running in one terminal and use a second terminal for the requests.

### Test the robot status

In Windows PowerShell, send `MOVING`:

```powershell
$body = @{ state = "MOVING" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/robot/status" -Method POST -ContentType "application/json" -Body $body
```

Send `STOPPED` by changing the value:

```powershell
$body = @{ state = "STOPPED" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/robot/status" -Method POST -ContentType "application/json" -Body $body
```

Read the latest saved status:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/robot/status" -Method GET
```

The status table keeps only the latest state. When a new state arrives, the existing record is updated.

### Test a detection image

Use any JPG or PNG image available on your computer. It does not need to come from the Raspberry Pi for this test. Replace the example path with the real path to your image:

```powershell
curl.exe -X POST "http://127.0.0.1:5000/api/detections" -F "confidence=0.87" -F "snapshot=@C:\path\to\test-image.jpg"
```

Flask should return a message with an `event_id` and a `snapshot_path`. It saves the image in `dashboard/captures/` and stores the confidence, timestamp and image path in SQLite.

To see the saved detection history:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/api/detections" -Method GET | ConvertTo-Json -Depth 5
```

The image can be opened using the `snapshot_url` returned in the history. The dashboard should also show the new image and event.

These are only manual tests: the confidence is entered by us and the image is chosen from the computer. This test does not run YOLO.

---

## 3. Endpoints prepared in the backend

These are the endpoints your code will use:

| Method | Endpoint | What it is for |
|---|---|---|
| `GET` | `/api/health` | Check that the backend is running |
| `POST` | `/api/robot/status` | Send the robot state (`MOVING` or `STOPPED`) |
| `GET` | `/api/robot/status` | Get the latest saved robot state |
| `POST` | `/api/detections` | Send a detection confidence value and its image |
| `GET` | `/api/detections` | Get the detection history |
| `GET` | `/captures/<filename>` | Open a saved detection image |

### Sending the robot state

The endpoint expects JSON with one field called `state`. Its value must be `MOVING` or `STOPPED`:

```json
{
    "state": "MOVING"
}
```

### Sending a detection

The endpoint expects a `multipart/form-data` request with two fields:

- `confidence`: the confidence value returned by YOLO, between `0` and `1`;
- `snapshot`: the annotated image file (the image with the bounding box).

The image is sent as a file, not included inside the JSON. Flask saves the image and then records its path in SQLite.

---

## 4. Add the requests to your existing code

Once the manual tests work, you can connect these requests to your existing Raspberry Pi program. You do not need to rewrite the camera or YOLO part. The examples below show the small part that needs to communicate with Flask.

Install the Python `requests` package in the environment used by the program that will send the requests:

```bash
python -m pip install requests
```

### Send the state received from ESP32

When your code receives the robot state from the ESP32, convert it to `MOVING` or `STOPPED` and send it to the backend:

```python
import requests

BASE_URL = "http://127.0.0.1:5000"


def send_robot_status(state):
    response = requests.post(
        f"{BASE_URL}/api/robot/status",
        json={"state": state},
        timeout=5
    )
    response.raise_for_status()
    return response.json()
```

Call this function with the state received from the ESP32, for example:

```python
send_robot_status("MOVING")
send_robot_status("STOPPED")
```

These two calls are just examples. In the real program, pass the state received from the ESP32. The ESP32-to-Raspberry-Pi communication stays as you and Personne 2 have implemented it. This function sends the received state from the Pi to Flask.

### Send the YOLO detection and annotated image

When YOLO detects a person and your code has saved the annotated image, send the confidence value and image path:

```python
from pathlib import Path
import requests

BASE_URL = "http://127.0.0.1:5000"


def send_detection(confidence, image_path):
    image_path = Path(image_path)

    with image_path.open("rb") as image_file:
        response = requests.post(
            f"{BASE_URL}/api/detections",
            data={"confidence": str(float(confidence))},
            files={"snapshot": (image_path.name, image_file)},
            timeout=20
        )

    response.raise_for_status()
    return response.json()
```

Call it after saving the annotated image. Use the confidence returned by YOLO and the path of the image that your program saved.

One thing to handle in the YOLO loop: do not send an event on every frame while the same person stays in view. Send one event when a person is detected, then wait until the person has been absent for a few consecutive frames before allowing another event. This avoids repeated alerts for the same continuous detection.

---

## 5. Important: the BASE_URL

This is the main thing to change depending on where Flask is running and where the code sending the requests is running.

`BASE_URL` must point to the computer that is running Flask. It is not automatically the address of the Raspberry Pi; it depends on where the backend is started.

If the Python code sending the requests and Flask are running on the **same computer**, use:

```python
BASE_URL = "http://127.0.0.1:5000"
```

If the Python code is running on a **different device** from Flask, replace `127.0.0.1` with the local IP address of the computer running Flask. For example, if Flask is running on a laptop with IP `192.168.1.25`:

```python
BASE_URL = "http://192.168.1.25:5000"
```

In that case, both devices need to be on the same network, and the computer running Flask must allow incoming connections on port `5000`. The Flask app is already configured to listen on `0.0.0.0`, which allows other devices to reach it through its network IP.

So, before testing the communication, check where Flask is running:

- If Flask and the code sending requests are on the same device, `127.0.0.1` is correct.
- If they are on different devices, use the IP address of the device running Flask.

The dashboard frontend already uses relative API paths, so it automatically sends its requests to the same host from which the dashboard page was opened. You do not need to change the frontend base URL for this.

---

## What I tested / what remains

I tested the backend and dashboard locally on Windows:

- Flask starts and the dashboard opens in the browser.
- The backend receives `MOVING` and `STOPPED`, saves the latest status and returns it through the GET endpoint.
- The backend receives a test image and confidence value, saves the image in `dashboard/captures/` and stores the information in SQLite.
- The history endpoint returns the saved events, and the saved image can be opened through Flask.
- The dashboard displays the robot status, latest image and history, refreshes automatically and shows a notification when a new event arrives.

The YOLO model has also been tested on the Raspberry Pi. What remains is to connect the existing Pi code to these endpoints and test the full communication with the ESP32 and the dashboard. The examples in this document show how to send the information; the final connection still needs to be tested with the actual robot.
