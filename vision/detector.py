
import cv2

def get_detection_status(detections):
    """
    Determine whether a person was detected.
    """
    has_person = any(
        detection.get("class") == "person"
        for detection in detections
    )

    return "HUMAN_DETECTED" if has_person else "NO_HUMAN"

def draw_detections(image, detections):
    """
    Draw bounding boxes and confidence scores on an image.

    Args:
        image: Original OpenCV image.
        detections: List of detected objects with their coordinates
                    and confidence scores.

    Returns:
        Annotated image.
    """

    if image is None:
        raise ValueError("Invalid image")

    # Work on a copy to preserve the original image
    annotated_image = image.copy()

    for detection in detections:

        # Get bounding box coordinates
        x1, y1, x2, y2 = detection["bbox"]

        # Get detection information
        confidence = detection["confidence"]
        label = detection.get("class", "person")

        # Convert coordinates to integers
        x1, y1, x2, y2 = map(int, (x1, y1, x2, y2))

        # Draw bounding box
        cv2.rectangle(
            annotated_image,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

        # Prepare label
        text = f"{label}: {confidence:.2f}"

        # Display label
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
