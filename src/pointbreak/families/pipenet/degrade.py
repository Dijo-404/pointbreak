import io

import cv2
import numpy as np
from PIL import Image

_GLARE_RADIUS = 0.5


def degrade(image: Image.Image, d: float, rng: np.random.Generator) -> Image.Image:
    if not 0.0 <= d <= 1.0:
        raise ValueError(f"degradation must be in [0, 1], got {d}")
    cv2.setNumThreads(1)
    if d == 0:
        return image.copy()
    arr = np.asarray(image.convert("RGB"), dtype=np.uint8)
    arr = _blur(arr, d)
    arr = _glare(arr, d, rng)
    arr = _warp(arr, d, rng)
    arr = _jpeg(arr, d)
    return Image.fromarray(arr)


def _blur(arr: np.ndarray, d: float) -> np.ndarray:
    return cv2.GaussianBlur(arr, (0, 0), sigmaX=2.5 * d)


def _glare(arr: np.ndarray, d: float, rng: np.random.Generator) -> np.ndarray:
    h, w = arr.shape[:2]
    cx = rng.uniform(0, w)
    cy = rng.uniform(0, h)
    radius = _GLARE_RADIUS * max(h, w)
    ys, xs = np.mgrid[0:h, 0:w]
    dist = np.hypot(xs - cx, ys - cy)
    weight = np.maximum(0.0, 1.0 - dist / radius)
    alpha = (0.6 * d * weight)[..., None]
    out = arr + (255.0 - arr) * alpha
    return np.clip(out, 0, 255).astype(np.uint8)


def _warp(arr: np.ndarray, d: float, rng: np.random.Generator) -> np.ndarray:
    h, w = arr.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    shift = rng.uniform(-1.0, 1.0, size=(4, 2)) * (0.08 * d) * np.float32([w, h])
    dst = (src + shift).astype(np.float32)
    matrix = cv2.getPerspectiveTransform(src, dst)
    return cv2.warpPerspective(
        arr,
        matrix,
        (w, h),
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    )


def _jpeg(arr: np.ndarray, d: float) -> np.ndarray:
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="JPEG", quality=round(95 - 60 * d))
    buf.seek(0)
    return np.asarray(Image.open(buf).convert("RGB"), dtype=np.uint8)
