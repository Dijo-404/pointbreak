import io

import cv2
import numpy as np
from PIL import Image

_GLARE_RADIUS = 0.5
_BLUR_SIGMA = 2.5
_EDGE_MARGIN = 3


def degrade(image: Image.Image, d: float, rng: np.random.Generator) -> Image.Image:
    if not 0.0 <= d <= 1.0:
        raise ValueError(f"degradation must be in [0, 1], got {d}")
    cv2.setNumThreads(1)
    if d == 0:
        return image.copy()
    arr = np.asarray(image.convert("RGB"), dtype=np.uint8)
    box = _content_box(image, d)
    arr = _blur(arr, d)
    arr = _glare(arr, d, rng)
    arr = _warp(arr, d, rng, box)
    arr = _jpeg(arr, d)
    return Image.fromarray(arr)


def _content_box(image: Image.Image, d: float) -> np.ndarray | None:
    rgb = image.convert("RGB")
    _, paper = max(rgb.getcolors(rgb.width * rgb.height))
    ys, xs = np.nonzero(np.any(np.asarray(rgb) != paper, axis=2))
    if xs.size == 0:
        return None
    reach = np.ceil(2 * _BLUR_SIGMA * d)
    x0, y0 = xs.min() - reach, ys.min() - reach
    x1, y1 = xs.max() + reach, ys.max() + reach
    return np.float32([[x0, y0], [x1, y0], [x1, y1], [x0, y1]])


def _blur(arr: np.ndarray, d: float) -> np.ndarray:
    return cv2.GaussianBlur(arr, (0, 0), sigmaX=_BLUR_SIGMA * d)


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


def _warp(
    arr: np.ndarray, d: float, rng: np.random.Generator, box: np.ndarray | None = None
) -> np.ndarray:
    h, w = arr.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    shift = rng.uniform(-1.0, 1.0, size=(4, 2)) * (0.08 * d) * np.float32([w, h])
    dst = (src + shift).astype(np.float32)
    matrix = cv2.getPerspectiveTransform(src, dst)
    if box is not None:
        matrix = _fit(matrix, box, (w, h)) @ matrix
    return cv2.warpPerspective(
        arr,
        matrix,
        (w, h),
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    )


def _fit(matrix: np.ndarray, box: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    points = cv2.perspectiveTransform(box[None], matrix)[0]
    low, high = points.min(axis=0), points.max(axis=0)
    first = np.float64([_EDGE_MARGIN, _EDGE_MARGIN])
    last = np.float64(size) - 1 - _EDGE_MARGIN
    scale = min(1.0, float(((last - first) / (high - low)).min()))
    about_centre = (1 - scale) * (np.float64(size) - 1) / 2
    tx, ty = np.clip(about_centre, first - scale * low, last - scale * high)
    return np.float64([[scale, 0, tx], [0, scale, ty], [0, 0, 1]])


def _jpeg(arr: np.ndarray, d: float) -> np.ndarray:
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="JPEG", quality=round(95 - 60 * d))
    buf.seek(0)
    return np.asarray(Image.open(buf).convert("RGB"), dtype=np.uint8)
