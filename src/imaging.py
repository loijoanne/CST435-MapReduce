"""OpenCV processing for one image and the per-worker map/combiner."""

import hashlib
from pathlib import Path

import cv2 as cv
import numpy as np

cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)


def stages(path, side, threshold):
    """Return the four processing stages and the binary mask used for counting."""
    photo = cv.imread(str(path), cv.IMREAD_COLOR)
    if photo is None:
        raise ValueError(f"Unable to decode {path}")
    resized = cv.resize(photo, (side, side), interpolation=cv.INTER_AREA)
    gray = cv.cvtColor(resized, cv.COLOR_BGR2GRAY)
    blur = cv.GaussianBlur(gray, (5, 5), sigmaX=1.0)
    dx = cv.Sobel(blur, cv.CV_16S, 1, 0, ksize=3)
    dy = cv.Sobel(blur, cv.CV_16S, 0, 1, ksize=3)
    # The two absolute gradients are clipped to 8 bits and weighted equally.
    edges = cv.addWeighted(cv.convertScaleAbs(dx), 0.5, cv.convertScaleAbs(dy), 0.5, 0)
    mask = cv.compare(edges, threshold, cv.CMP_GT)
    return resized, gray, blur, edges, mask


def map_image(item, side, threshold, root=Path("data")):
    """Emit a category key, four additive values and a per-image verification record."""
    filename, key = item
    _, gray, _, edges, mask = stages(root / filename, side, threshold)
    brightness = int(cv.sumElems(gray)[0])
    edge_pixels = cv.countNonZero(mask)
    values = (1, gray.size, brightness, edge_pixels)
    fingerprint = hashlib.sha256(edges.tobytes() + mask.tobytes()).hexdigest()
    record = (filename, key, gray.size, brightness, edge_pixels, fingerprint)
    return key, values, record


def combine_local(items, categories, side, threshold, root=Path("data")):
    """Pre-combine values by category before the network reduction."""
    totals = np.zeros((categories, 4), dtype=np.int64)
    audit = []
    for item in items:
        key, values, record = map_image(item, side, threshold, root)
        totals[key] += values
        audit.append(record)
    return totals, audit
