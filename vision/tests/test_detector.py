import cv2
from pathlib import Path

from vision.detector import (
    draw_detections,
    get_detection_status
)

# Load test image
image_path = Path(__file__).parent / "sample_screen.jpg"
image = cv2.imread(str(image_path))

if image is None:
    raise FileNotFoundError("Could not load test image!")

# Test 1: Person detected
person_detections = [
    {
        "class": "person",
        "confidence": 0.87,
        "bbox": [130, 80, 460, 330]
    }
]

status = get_detection_status(person_detections)

assert status == "HUMAN_DETECTED"
print("Test 1 passed: HUMAN_DETECTED")

# Test 2: No person detected
no_detections = []

status = get_detection_status(no_detections)

assert status == "NO_HUMAN"
print("Test 2 passed: NO_HUMAN")

# Test 3: Bounding box visualization
annotated = draw_detections(image, person_detections)

assert annotated is not None
assert annotated.shape == image.shape

output_path = Path(__file__).parent / "test_result.jpg"
cv2.imwrite(str(output_path), annotated)

print("Test 3 passed: Bounding box visualization")

print("\nAll tests passed!")