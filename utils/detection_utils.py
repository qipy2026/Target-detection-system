import cv2
import numpy as np


CLASS_COLORS = {
    'person': (255, 56, 56),       # Red
    'bicycle': (255, 157, 151),    # Pink
    'car': (255, 157, 151),        # Pink
    'motorcycle': (255, 157, 151), # Pink
    'bus': (255, 157, 151),        # Pink
    'truck': (255, 157, 151),      # Pink
    'dog': (255, 215, 0),          # Yellow
    'cat': (255, 215, 0),          # Yellow
    'bird': (255, 215, 0),         # Yellow
    'horse': (255, 215, 0),        # Yellow
    'cow': (255, 215, 0),          # Yellow
    'default': (0, 200, 200),      # Cyan
}


def get_color(label):
    """Get BGR color for a detection label."""
    return CLASS_COLORS.get(label.lower(), CLASS_COLORS['default'])


def draw_bboxes(image, detections, line_width=2):
    """Draw bounding boxes on an image.

    Args:
        image: numpy array (H, W, 3) in BGR format
        detections: list of dicts with 'label', 'confidence', 'bbox'
        line_width: thickness of bounding box lines

    Returns:
        Image with bounding boxes and labels drawn
    """
    img = image.copy()
    height, width = img.shape[:2]

    for det in detections:
        label = det['label']
        confidence = det['confidence']
        bbox = det['bbox']

        x1, y1, x2, y2 = map(int, bbox[:4])
        x1 = max(0, min(x1, width - 1))
        y1 = max(0, min(y1, height - 1))
        x2 = max(0, min(x2, width - 1))
        y2 = max(0, min(y2, height - 1))

        color = get_color(label)

        cv2.rectangle(img, (x1, y1), (x2, y2), color, line_width)

        text = f"{label} {confidence:.2f}"
        font_scale = max(0.4, min(0.8, (x2 - x1) / 200))
        (text_w, text_h), baseline = cv2.getTextSize(
            text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, line_width
        )

        label_y = max(y1, text_h + 5)
        cv2.rectangle(
            img,
            (x1, label_y - text_h - baseline - 2),
            (x1 + text_w + 4, label_y + baseline - 2),
            color,
            -1,
        )
        cv2.putText(
            img,
            text,
            (x1 + 2, label_y - 2),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (255, 255, 255),
            max(1, line_width - 1),
        )

    return img


def draw_detection_stats(image, detections):
    """Add detection statistics overlay to the image.

    Args:
        image: numpy array (H, W, 3)
        detections: list of detection dicts
    """
    img = image.copy()
    overlay = img.copy()
    cv2.rectangle(overlay, (0, 0), (300, 50 + len(detections) * 25), (0, 0, 0), -1)
    img = cv2.addWeighted(overlay, 0.5, img, 0.5, 0)

    y = 25
    cv2.putText(img, f"Targets: {len(detections)}", (10, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
    y += 25

    label_counts = {}
    for d in detections:
        label_counts[d['label']] = label_counts.get(d['label'], 0) + 1

    for label, count in label_counts.items():
        cv2.putText(img, f"  {label}: {count}", (10, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, get_color(label), 1)
        y += 25

    return img
