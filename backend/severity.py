"""Step 8: severity = share of the leaf area that is not healthy green.

1. Leaf mask: plant-coloured pixels, then holes filled so dark lesions inside
   the leaf count as leaf.
2. Lesion pixels: leaf pixels that are not healthy green (yellow, brown, black
   or grey spots).
3. Severity % = lesion pixels / leaf pixels.

This is a colour-based estimate. It works best on one leaf against a plain
background, like PlantVillage photos.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

from backend.inference import plant_mask, png_b64


def _hsv(arr):
    hsv = np.asarray(Image.fromarray(arr.astype(np.uint8)).convert("HSV"),
                     dtype=np.float32)
    return hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255


def level(pct):
    if pct < 10:
        return "mild"
    if pct < 30:
        return "moderate"
    return "severe"


def estimate(arr: np.ndarray, is_healthy: bool):
    leaf = plant_mask(arr)
    leaf = ndimage.binary_closing(leaf, iterations=3)
    leaf = ndimage.binary_fill_holes(leaf)
    # keep the largest connected region = the main leaf
    lab, n = ndimage.label(leaf)
    if n == 0:
        return None
    sizes = ndimage.sum(leaf, lab, range(1, n + 1))
    leaf = lab == (int(np.argmax(sizes)) + 1)
    leaf_px = int(leaf.sum())
    if leaf_px < 0.05 * leaf.size:
        return None

    h, s, v = _hsv(arr)
    healthy_green = (h >= 65) & (h <= 170) & (s >= 0.20) & (v >= 0.20)
    inner = ndimage.binary_erosion(leaf, iterations=3)   # skip shadowy edges
    lesion = inner & ~healthy_green
    lesion = ndimage.binary_opening(lesion, iterations=1)  # drop speckles
    pct = 100.0 * lesion.sum() / leaf_px

    if is_healthy:
        # model says healthy: report the colour estimate but don't grade it
        return {"percent": round(pct, 1), "level": "none",
                "note": "Leaf classified as healthy."}

    out = arr.copy()
    out[~leaf] = out[~leaf] * 0.35                      # dim the background
    out[lesion] = out[lesion] * 0.4 + np.array([230, 30, 30]) * 0.6
    return {"percent": round(pct, 1), "level": level(pct),
            "mask_png": png_b64(out)}
