"""Conservative OCR image preprocessing that preserves financial symbols."""

from __future__ import annotations

from typing import Any


def grayscale_image(image: Any) -> Any:
    """Convert to 8-bit grayscale without resizing."""
    return image.convert("L")


def rotate_image(image: Any, clockwise_degrees: float) -> Any:
    """Rotate while retaining the full page and a white background."""
    if abs(clockwise_degrees) < 0.1:
        return image
    return image.rotate(-clockwise_degrees, expand=True, fillcolor=255)


def deskew_image(image: Any, maximum_angle: float = 15.0) -> Any:
    """Estimate a small text skew using OpenCV and rotate conservatively."""
    try:
        import cv2
        import numpy as np
        from PIL import Image
    except ImportError:
        return image
    gray = np.array(image.convert("L"))
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV | cv2.THRESH_OTSU)
    coordinates = cv2.findNonZero(binary)
    if coordinates is None:
        return image
    angle = float(cv2.minAreaRect(coordinates)[-1])
    angle = 90.0 + angle if angle < -45.0 else angle
    if angle > 45.0:
        angle -= 90.0
    if abs(angle) < 0.25 or abs(angle) > maximum_angle:
        return image
    center = (gray.shape[1] / 2, gray.shape[0] / 2)
    matrix = cv2.getRotationMatrix2D(center, angle, 1.0)
    corrected = cv2.warpAffine(
        gray, matrix, (gray.shape[1], gray.shape[0]),
        flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=255,
    )
    return Image.fromarray(corrected)


def threshold_image(image: Any) -> Any:
    """Apply optional Otsu binarization; disabled by default in config."""
    try:
        import cv2
        import numpy as np
        from PIL import Image
    except ImportError:
        return image
    gray = np.array(image.convert("L"))
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    return Image.fromarray(binary)
