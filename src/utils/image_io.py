from pathlib import Path

import cv2
import numpy as np


def read_bgr(path: str | Path):
    """Read an image through a Unicode-safe Windows file path."""
    try:
        encoded = np.fromfile(str(path), dtype=np.uint8)
    except OSError:
        return None
    if encoded.size == 0:
        return None
    return cv2.imdecode(encoded, cv2.IMREAD_COLOR)
