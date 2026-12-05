# Vision Module — Human Detection

**Module developer:** Personne 4  
**Camera integration:** Personne 3  
**Model:** pretrained YOLO26n  
**Current status:** Functional tests passed on Windows. Raspberry Pi 4 integration and performance are not yet validated.

## 1. Purpose

This module receives one image, detects people, and returns:

- a list of detected people;
- each person's confidence score;
- each person's bounding-box coordinates;
- a status: `HUMAN_DETECTED` or `NO_HUMAN`;
- an annotated copy of the image with bounding boxes and confidence labels.

The model is already pretrained. **Do not train it.** The camera application provides images; this module analyzes them.

### Responsibilities

**Personne 4:** maintains `detector.py`, the pretrained model, and the detection tests.  
**Personne 3:** connects the camera frames to this module, runs it on the Raspberry Pi, and saves/sends snapshots when required.

This module does not initialize the camera, control the motors, perform navigation, or send HTTP requests to the dashboard. The exact snapshot/API transfer is agreed between Personne 3 and Personne 5.

## 2. Files Personne 3 needs

```text
vision/
├── models/
│   └── yolo26n.pt
├── tests/
│   ├── test_detector.py
│   └── test_yolo.py
├── __init__.py
├── detector.py
├── requirements.txt
└── README.md
```

Personne 3 needs the whole `vision/` folder, especially:

- `vision/detector.py` — reusable functions;
- `vision/models/yolo26n.pt` — pretrained weights;
- `vision/requirements.txt` — Windows development package versions (see Raspberry Pi note below).

Personne 3 does **not** need to run `test_yolo.py`, `test_image.py`, or use Personne 4's private test photographs in the camera application. Those are development tests. The model file must remain at `vision/models/yolo26n.pt`, because `load_model()` looks for it there.

### Getting the folder from GitHub

Personne 4 develops this module on `feature/vision-dashboard`. The `vision/` folder will appear in `main` only after the changes are merged.

Recommended workflow: Personne 4 opens a Pull Request from `feature/vision-dashboard` into `main`. After it is merged, Personne 3 updates their own branch (replace `feature/camera` if the team uses another branch name):

```bash
git fetch origin
git switch feature/camera
git pull origin feature/camera
git merge origin/main
```

Then confirm that `vision/detector.py` and `vision/models/yolo26n.pt` exist. If the Pull Request has not yet been merged, ask Personne 4 before copying or importing the module.

## 3. The four functions in `detector.py`

### `load_model()`

Loads the model weights from `vision/models/yolo26n.pt` and returns the model. **Call it once when the camera application starts, not inside the camera loop.**

```python
model = load_model()
```

### `detect_people(model, image, confidence_threshold=0.25)`

Runs inference on one image and returns only detections classified as `person` with confidence at or above the threshold.

```python
detections = detect_people(model, frame)
```

The image must be a valid NumPy image array. The Ultralytics input convention for an OpenCV NumPy image is HWC, BGR, `uint8` (0–255). Check the Picamera2 stream format. If the frame is RGB, convert it to BGR before calling the function; do not convert it if it is already BGR.

### `get_detection_status(detections)`

Returns `HUMAN_DETECTED` if the list contains at least one person; otherwise returns `NO_HUMAN`.

```python
status = get_detection_status(detections)
```

### `draw_detections(image, detections)`

Returns a copy of the image with bounding boxes and confidence labels. The original frame is not modified.

```python
annotated_frame = draw_detections(frame, detections)
```

## 4. Input and output format

Example detection result when one person is found:

```python
[
    {
        "class": "person",
        "confidence": 0.907,
        "bbox": [272, 0, 741, 491]
    }
]
```

- `class`: detected class name;
- `confidence`: model confidence score (0 to 1);
- `bbox`: `[x1, y1, x2, y2]` pixel coordinates (left, top, right, bottom).

If no person is found, the function returns `[]` and the status is `NO_HUMAN`. The example confidence above came from one Windows test; it is not a guaranteed result for other images.

## 5. Integrating with the existing Picamera2 code

This is an example of where to connect the module. **Do not replace Personne 3's existing camera application with this snippet.** Keep the current camera initialization and frame-capture code, then add the import and calls below.

### A. Import the module

Run the camera application from the repository root so Python can find the `vision` package.

```python
import cv2
from pathlib import Path
from vision.detector import (
    load_model,
    detect_people,
    get_detection_status,
    draw_detections,
)
```

### B. Load the model once at startup

Place this after the imports and before the camera-processing loop:

```python
model = load_model()
```

### C. Use the frame that the camera code already captures

For example, if the existing code has:

```python
frame = picam2.capture_array()
```

Add the detection calls after that line:

```python
detections = detect_people(model, frame)
status = get_detection_status(detections)
annotated_frame = draw_detections(frame, detections)
print(status)
```

Before inference, confirm that `frame` is not `None`, has three channels, uses `uint8`, and is in BGR order. If Picamera2 supplies RGB, convert it:

```python
frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
```

Only do this conversion if the configured camera stream is RGB.

### D. Save an annotated snapshot when a person is detected

The detection module returns the annotated image. Personne 3's camera application decides when and where to save it. Simple example:

```python
if status == "HUMAN_DETECTED":
    snapshot_path = Path("data/captures") / "human_detection.jpg"
    snapshot_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(snapshot_path), annotated_frame)
```

This example overwrites the same filename. For the final application, use a timestamp in the filename and avoid saving/sending a new alert for every consecutive frame containing the same person. Agree on an event/cooldown rule with Personne 5.

### Processing frequency

Do not assume the Raspberry Pi must analyze every camera frame. Start by analyzing selected frames periodically (for example, once per second), measure the real inference time on the Pi 4, and adjust the interval. This is only a starting test value, not a validated performance setting.

## 6. Sending an event and snapshot to the Dashboard

After a detection, Personne 3's application sends the event information and the annotated image to Personne 5's Flask backend. The exact URL and request format must be agreed between Personne 3 and Personne 5.

Suggested event data:

```json
{
  "event_type": "HUMAN_DETECTED",
  "timestamp": "YYYY-MM-DD HH:MM:SS",
  "detections": [
    {
      "class": "person",
      "confidence": 0.907,
      "bbox": [272, 0, 741, 491]
    }
  ],
  "snapshot_filename": "human_YYYYMMDD_HHMMSS.jpg"
}
```

The image itself must also be uploaded or otherwise made accessible to Flask. A filename or a local Raspberry Pi path alone is not enough when Flask runs on another machine. Ask Personne 5 for the agreed endpoint and upload method before implementing this part.

When no person is detected, `get_detection_status()` returns `NO_HUMAN`. The team should decide whether to send these status updates or only send actual detection events.

## 7. Installation and Raspberry Pi notes

### Windows versions used by Personne 4

The current `vision/requirements.txt` records the versions used in the Windows development environment. From the repository root:

```powershell
python -m pip install -r vision/requirements.txt
```

These exact pins are **not yet validated for Raspberry Pi OS**. Do not assume the Windows environment can be copied unchanged to the Pi.

### Raspberry Pi 4 — Personne 3 must verify

First record the Pi's software details:

```bash
cat /etc/os-release
uname -m
python3 --version
```

Picamera2 depends on Raspberry Pi camera system packages. On Raspberry Pi OS, install Picamera2 through `apt` and create a virtual environment that can access system packages. A typical starting setup is:

```bash
sudo apt update
sudo apt install -y python3-full python3-picamera2 python3-opencv
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install ultralytics
```

Then check imports:

```bash
python -c "import cv2; import picamera2; from ultralytics import YOLO; print('Imports OK')"
```

If an import fails, stop and share the full error and the Pi's OS/Python details before changing versions. Do not use `sudo pip install` or force packages into the system Python.

Start by testing the supplied `.pt` model on the Pi. Measure inference time. If it is too slow, discuss exporting to NCNN as a separate optimization step. Ultralytics documents NCNN deployment for Raspberry Pi; the current `load_model()` function expects the `.pt` file, so switching to an exported NCNN model will require a small, tested change to the loading path.

## 8. Tests already performed by Personne 4

On Windows, the following tests passed:

- model loading;
- `NO_HUMAN` on the phone photograph of the laptop screen showing the Raspberry Pi camera feed;
- `HUMAN_DETECTED` on a separate photograph containing one person;
- extraction of confidence and bounding-box coordinates;
- drawing and saving annotated images;
- loading the model once and reusing it for multiple images.

The positive photograph returned one person with confidence `0.907`. This is a result for that test image only, not a general accuracy guarantee. The phone photograph is not an original image file captured directly by Picamera2.

Run the independent function tests from the repository root:

```bash
python -m vision.tests.test_detector
```

This test uses a synthetic image and does not need the camera or private test photographs. `test_yolo.py` expects Personne 4's local test images, which are not included in the handoff. Personne 3 should test real inference using a frame captured by his own camera.

## 9. Personne 3's integration checklist

- [ ] Obtain the latest repository changes containing `vision/`.
- [ ] Confirm `vision/models/yolo26n.pt` exists.
- [ ] Record Raspberry Pi OS, architecture and Python version.
- [ ] Install compatible dependencies without breaking Picamera2.
- [ ] Confirm the existing camera code captures a frame.
- [ ] Check frame shape, dtype and colour-channel order.
- [ ] Import the four functions from `vision.detector`.
- [ ] Load the model once at startup.
- [ ] Run detection on a camera frame.
- [ ] Test both positive and negative cases with actual camera images.
- [ ] Save an annotated snapshot when a person is detected.
- [ ] Measure inference time and select a suitable analysis interval.
- [ ] Agree with Personne 5 on event submission and snapshot upload.
- [ ] Send errors, package versions and performance results to Personne 4.

## 10. Known limitations

- The module has passed functional tests on Windows; it has not yet been validated on the team's Raspberry Pi 4.
- Detection accuracy in the robot's real lighting, distance and camera angle has not yet been measured.
- Raspberry Pi inference speed has not yet been measured.
- A confidence score is not a guarantee that a detection is correct.
- The module detects people in images; it does not detect generic motion and is not the same as a PIR sensor.

**If integration fails:** do not immediately rewrite `detector.py`. Share the full error message, Python version, Raspberry Pi OS version, architecture and frame format. Personne 3 and Personne 4 can then investigate the interface together.

## Official references

- [Ultralytics — Raspberry Pi setup and YOLO26 deployment](https://docs.ultralytics.com/guides/raspberry-pi)
- [Ultralytics — Prediction inputs and results](https://docs.ultralytics.com/modes/predict)
- [Raspberry Pi — Picamera2 and camera software](https://www.raspberrypi.com/documentation/accessories/camera-software.html)
- [Raspberry Pi — Python virtual environments](https://www.raspberrypi.com/documentation/computers/os.html)
