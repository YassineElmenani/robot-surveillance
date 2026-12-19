import cv2
from pathlib import Path

# Load the image
image_path = Path(__file__).parent / "sample_screen.jpg"
image = cv2.imread(str(image_path))

if image is None:
    raise FileNotFoundError("Could not load the image!")

height, width = image.shape[:2]

print(f"Image dimensions: {width} x {height}")

# Create a copy to preserve the original image
annotated = image.copy()

# Define a test bounding box
x1 = int(width * 0.2)
y1 = int(height * 0.2)
x2 = int(width * 0.7)
y2 = int(height * 0.8)

# Draw the rectangle
cv2.rectangle(
    annotated,
    (x1, y1),
    (x2, y2),
    (0, 255, 0),
    2
)

# Add a label
cv2.putText(
    annotated,
    "TEST BOX - NOT AI DETECTION",
    (x1, max(y1 - 10, 20)),
    cv2.FONT_HERSHEY_SIMPLEX,
    0.5,
    (0, 255, 0),
    2
)

# Save the result
output_path = Path(__file__).parent / "annotated_test.jpg"
cv2.imwrite(str(output_path), annotated)

# Display the result
cv2.imshow("Bounding Box Test", annotated)
cv2.waitKey(0)
cv2.destroyAllWindows()

print(f"Annotated image saved: {output_path}")