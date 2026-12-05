
from pathlib import Path

import cv2
from ultralytics import YOLO


# Default location of the pretrained model
MODEL_PATH = Path(__file__).parent / "models" / "yolo26n.pt"


def load_model(model_path=MODEL_PATH):
    """
    Load the pretrained YOLO model.

    The model is loaded once and reused for multiple images.
    """

    model_path = Path(model_path)

    if not model_path.is_file():
        raise FileNotFoundError(
            f"Model weights not found: {model_path}"
        )

    return YOLO(str(model_path))


def detect_people(model, image, confidence_threshold=0.25):
    """
    Detect people in an image using the pretrained YOLO model.

    Returns a list of dictionaries containing:
    - class
    - confidence
    - bbox
    """

    if image is None:
        raise ValueError("Invalid image")

    if not 0 <= confidence_threshold <= 1:
        raise ValueError("Confidence threshold must be between 0 and 1")

    # Find the person class ID
    person_class_id = next(
        (
            class_id
            for class_id, name in model.names.items()
            if name == "person"
        ),
        None
    )

    if person_class_id is None:
        raise ValueError("The model does not contain a person class")

    # Run AI inference
    result = model.predict(
        source=image,
        classes=[person_class_id],
        conf=confidence_threshold,
        verbose=False
    )[0]

    detections = []

    if result.boxes is None:
        return detections

    # Extract detection information
    for bbox, confidence in zip(
        result.boxes.xyxy.cpu().tolist(),
        result.boxes.conf.cpu().tolist()
    ):
        detections.append({
            "class": "person",
            "confidence": float(confidence),
            "bbox": [int(value) for value in bbox]
        })

    return detections


def get_detection_status(detections):
    """Determine whether a person was detected."""

    has_person = any(
        detection.get("class") == "person"
        for detection in detections
    )

    return "HUMAN_DETECTED" if has_person else "NO_HUMAN"


def draw_detections(image, detections):
    """Draw bounding boxes and confidence scores on an image."""

    if image is None:
        raise ValueError("Invalid image")

    annotated_image = image.copy()

    for detection in detections:

        x1, y1, x2, y2 = detection["bbox"]
        confidence = detection["confidence"]
        label = detection.get("class", "person")

        x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))

        cv2.rectangle(
            annotated_image,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        text = f"{label}: {confidence:.2f}"

        cv2.putText(
            annotated_image,
            text,
            (x1, max(y1 - 10, 20)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2
        )

    return annotated_image
