
import numpy as np

from vision.detector import (
    draw_detections,
    get_detection_status
)


# Test 1: Human detection status
person_detections = [
    {
        "class": "person",
        "confidence": 0.87,
        "bbox": [100, 80, 300, 400]
    }
]

status = get_detection_status(person_detections)

assert status == "HUMAN_DETECTED"
print("Test 1 passed: HUMAN_DETECTED")


# Test 2: No human detected
no_detections = []

status = get_detection_status(no_detections)

assert status == "NO_HUMAN"
print("Test 2 passed: NO_HUMAN")


# Test 3: Draw bounding boxes
# Generate a synthetic black image (480x640 pixels)
image = np.zeros((480, 640, 3), dtype=np.uint8)

annotated = draw_detections(image, person_detections)

assert annotated is not None
assert annotated.shape == image.shape
assert np.any(annotated != image)

print("Test 3 passed: Bounding box visualization")


print("\nAll tests passed!")
