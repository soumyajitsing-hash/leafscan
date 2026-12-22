"""Step 12: export the model for offline use in the browser (ONNX).

Writes frontend/public/model/{model.onnx, classes.json} and checks that the
exported model gives the same answers as the Keras model on the test set.
With --quantize it also tries an 8-bit version and keeps it only if accuracy
drops by less than 1 point.

Usage: python ml/export_web.py [--arch mobilenetv3] [--quantize]
"""
import argparse
import glob
import json
import os
import shutil
from pathlib import Path

import numpy as np
from PIL import Image

import model_lib  # noqa: F401  (registers custom layers)
import keras
import onnxruntime as ort

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "frontend" / "public" / "model"


def test_set(classes):
    xs, ys = [], []
    for i, c in enumerate(classes):
        for f in sorted(glob.glob(str(ROOT / "data" / "split" / "test" / c / "*"))):
            img = Image.open(f).convert("RGB").resize((224, 224), Image.BILINEAR)
            xs.append(np.asarray(img, dtype=np.float32))
            ys.append(i)
    if not xs:
        return None, np.array([])
    return np.stack(xs), np.array(ys)


def onnx_predict(path, x):
    s = ort.InferenceSession(str(path))
    name = s.get_inputs()[0].name
    return np.concatenate([s.run(None, {name: x[i:i + 64]})[0]
                           for i in range(0, len(x), 64)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", default="mobilenetv3_field")  # app model, decision D-026
    ap.add_argument("--quantize", action="store_true")
    args = ap.parse_args()

    mdir = ROOT / "models" / args.arch
    classes = json.loads((mdir / "metrics.json").read_text())["classes"]
    model = keras.models.load_model(mdir / "model.keras")
    x, y = test_set(classes)
    have_data = len(y) > 0
    if not have_data:  # e.g. a fresh copy without data/: check ONNX against Keras on random images instead
        print("no test images in data/split/test: comparing outputs on random images instead of accuracy")
        x = np.random.default_rng(0).uniform(0, 255, (8, 224, 224, 3)).astype(np.float32)
    model.predict(x[:2], verbose=0)  # the model must be called before export

    tmp = mdir / "web"
    tmp.mkdir(exist_ok=True)
    fp32 = tmp / "model.onnx"
    model.export(str(fp32), format="onnx", verbose=False)

    ref = model.predict(x, batch_size=64, verbose=0)
    out = onnx_predict(fp32, x)
    if not have_data:
        print(f"max difference Keras vs ONNX: {np.abs(ref - out).max():.2e} "
              f"| size {fp32.stat().st_size / 1e6:.1f} MB")
        if args.quantize:
            print("--quantize needs the test images; keeping fp32")
        OUT.mkdir(parents=True, exist_ok=True)
        shutil.copy(fp32, OUT / "model.onnx")
        (OUT / "classes.json").write_text(json.dumps(classes))
        print(f"wrote {OUT / 'model.onnx'}")
        return
    acc_keras = (ref.argmax(1) == y).mean()
    acc_fp32 = (out.argmax(1) == y).mean()
    print(f"keras acc {acc_keras:.4f} | onnx fp32 acc {acc_fp32:.4f} "
          f"| size {fp32.stat().st_size / 1e6:.1f} MB")
    chosen = fp32

    if args.quantize:
        from onnxruntime.quantization import QuantType, quantize_dynamic
        q8 = tmp / "model.int8.onnx"
        quantize_dynamic(str(fp32), str(q8), weight_type=QuantType.QUInt8)
        acc_q8 = (onnx_predict(q8, x).argmax(1) == y).mean()
        print(f"onnx int8 acc {acc_q8:.4f} | size {q8.stat().st_size / 1e6:.1f} MB")
        if acc_fp32 - acc_q8 < 0.01:
            chosen = q8
        else:
            print("int8 loses too much accuracy; keeping fp32")

    OUT.mkdir(parents=True, exist_ok=True)
    shutil.copy(chosen, OUT / "model.onnx")
    (OUT / "classes.json").write_text(json.dumps(classes))
    print(f"wrote {OUT / 'model.onnx'} ({os.path.getsize(OUT / 'model.onnx') / 1e6:.1f} MB) "
          f"from {chosen.name}")


if __name__ == "__main__":
    main()
