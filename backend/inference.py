"""Model loading, prediction, "not sure" checks and Grad-CAM.

Kept separate from the web layer so it can be tested and reused directly.
"""
import base64
import io
import json
import sys
from pathlib import Path

import numpy as np
import tensorflow as tf
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ml"))
import model_lib  # noqa: E402  (registers the custom preprocessing layers)
import keras  # noqa: E402

IMG_SIZE = model_lib.IMG_SIZE

# "Not sure" thresholds
MIN_CONFIDENCE = 0.60   # below this, the top prediction is not trusted
MIN_PLANT_FRACTION = 0.10  # below this share of plant-coloured pixels: not a leaf
                           # (rejects <1% of real test leaves)


def pretty(name):
    """'Tomato___Late_blight' -> ('Tomato', 'Late blight')."""
    crop, _, disease = name.partition("___")
    return crop.replace("_", " ").replace(",", ""), disease.replace("_", " ")


def load_image(data: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(data))
    img = img.convert("RGB")
    return img


def to_array(img: Image.Image) -> np.ndarray:
    return np.asarray(img.resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR),
                      dtype=np.float32)


def plant_mask(arr: np.ndarray) -> np.ndarray:
    """Pixels whose colour looks like leaf tissue.

    Simple HSV rule on a lightly blurred image: green, yellow or brown hues
    with real colour saturation. The blur removes pixel noise, so only
    connected coloured regions count. Grey/white/blue backgrounds, sky and
    most objects fail it. It is a basic check, not a leaf detector: a photo
    of grass would pass.
    """
    img = Image.fromarray(arr.astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))
    hsv = np.asarray(img.convert("HSV"), dtype=np.float32)
    h = hsv[..., 0] * 360 / 255
    s = hsv[..., 1] / 255
    v = hsv[..., 2] / 255
    return (h >= 15) & (h <= 170) & (s >= 0.18) & (v >= 0.12)


def plant_fraction(arr: np.ndarray) -> float:
    return float(plant_mask(arr).mean())


class Predictor:
    def __init__(self, arch="mobilenetv3"):
        mdir = ROOT / "models" / arch
        self.arch = arch
        self.model = keras.models.load_model(mdir / "model.keras")
        meta = json.loads((mdir / "metrics.json").read_text())
        self.classes = meta["classes"]
        self.metrics = {k: v for k, v in meta.items() if k != "classes"}
        m = self.model
        self._pre = m.get_layer("preprocess")
        self._backbone = m.get_layer("backbone")
        self._gap = m.get_layer("gap")
        self._head = m.get_layer("head")

    # ---------- prediction ----------
    def _forward(self, batch):
        """Return (feature map, class probabilities)."""
        feats = self._backbone(self._pre(batch), training=False)
        probs = self._head(self._gap(feats))
        return feats, probs

    def predict(self, img: Image.Image, with_heatmap=True):
        arr = to_array(img)
        batch = tf.convert_to_tensor(arr[None])

        if with_heatmap:
            with tf.GradientTape() as tape:
                feats, probs = self._forward(batch)
                tape.watch(feats)
                top = tf.argmax(probs[0])
                score = probs[0, top]
            grads = tape.gradient(score, feats)
        else:
            feats, probs = self._forward(batch)

        p = probs.numpy()[0]
        order = np.argsort(p)[::-1]
        top_i = int(order[0])
        conf = float(p[top_i])
        frac = plant_fraction(arr)

        status, reason, reason_code = "ok", None, None
        if frac < MIN_PLANT_FRACTION:
            status, reason_code = "not_sure", "not_leaf"
            reason = ("This doesn't look like a plant leaf. Take a close, clear "
                      "photo of a single leaf.")
        elif conf < MIN_CONFIDENCE:
            status, reason_code = "not_sure", "low_confidence"
            reason = ("The model is not confident. Try a sharper photo in good "
                      "light, with the leaf filling most of the frame.")

        crop, disease = pretty(self.classes[top_i])
        result = {
            "status": status,
            "reason": reason,
            "reason_code": reason_code,
            "label": self.classes[top_i],
            "crop": crop,
            "disease": disease,
            "is_healthy": disease.lower() == "healthy",
            "confidence": round(conf, 4),
            "top3": [
                {"label": self.classes[i], "crop": pretty(self.classes[i])[0],
                 "disease": pretty(self.classes[i])[1],
                 "confidence": round(float(p[i]), 4)}
                for i in order[:3]
            ],
            "plant_fraction": round(frac, 3),
            "model": self.arch,
        }
        if with_heatmap:
            cam = self._gradcam(feats, grads)
            result["heatmap_png"] = overlay_png(arr, cam)
            result["_cam"] = cam  # kept for severity; removed before JSON
        return result

    @staticmethod
    def _gradcam(feats, grads):
        """Grad-CAM: weight each feature channel by its average gradient."""
        weights = tf.reduce_mean(grads, axis=(1, 2))           # (1, C)
        cam = tf.reduce_sum(feats * weights[:, None, None, :], axis=-1)[0]
        cam = tf.nn.relu(cam).numpy()
        if cam.max() > 0:
            cam = cam / cam.max()
        cam_img = Image.fromarray((cam * 255).astype(np.uint8)).resize(
            (IMG_SIZE, IMG_SIZE), Image.BILINEAR)
        return np.asarray(cam_img, dtype=np.float32) / 255


def colormap(cam):
    """Map 0..1 to a blue -> green -> yellow -> red palette."""
    stops = np.array([[0, 0, 140], [0, 180, 255], [0, 220, 90],
                      [255, 230, 0], [230, 30, 0]], dtype=np.float32)
    x = np.clip(cam, 0, 1) * (len(stops) - 1)
    i = np.minimum(x.astype(int), len(stops) - 2)
    t = (x - i)[..., None]
    return stops[i] * (1 - t) + stops[i + 1] * t


def overlay_png(arr, cam, alpha=0.45):
    color = colormap(cam)
    a = (alpha * np.clip(cam * 1.5, 0, 1))[..., None]
    out = arr * (1 - a) + color * a
    return png_b64(out)


def png_b64(arr):
    buf = io.BytesIO()
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
