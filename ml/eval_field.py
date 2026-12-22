"""Step 14: how well does the model work on real field photos?

Runs the trained model (with the app's "not sure" rules) on a folder of
labelled photos and compares the result with the lab (PlantVillage) test set.

Folder layout: <folder>/<class name>/<photos>
  - our own photos: class names exactly as in models/<arch>/metrics.json,
    e.g. field_photos/Tomato___Late_blight/IMG_0012.jpg
  - PlantDoc: use --plantdoc (its folder names are mapped to ours)

Usage:
  python ml/eval_field.py data/plantdoc/test data/plantdoc/train --plantdoc --name plantdoc
  python ml/eval_field.py field_photos --name our_field_photos

Writes models/<arch>/field_<name>/: metrics.json, report.txt,
confusion_matrix.png, predictions.csv
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.metrics import classification_report, confusion_matrix, f1_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from backend.inference import MIN_CONFIDENCE, MIN_PLANT_FRACTION, plant_fraction, to_array  # noqa: E402
import keras  # noqa: E402
from train import save_confusion  # noqa: E402

PLANTDOC = {
    "Potato leaf early blight": "Potato___Early_blight",
    "Potato leaf late blight": "Potato___Late_blight",
    "Tomato Early blight leaf": "Tomato___Early_blight",
    "Tomato Septoria leaf spot": "Tomato___Septoria_leaf_spot",
    "Tomato leaf": "Tomato___healthy",
    "Tomato leaf bacterial spot": "Tomato___Bacterial_spot",
    "Tomato leaf late blight": "Tomato___Late_blight",
    "Tomato leaf mosaic virus": "Tomato___Tomato_mosaic_virus",
    "Tomato leaf yellow virus": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato mold leaf": "Tomato___Leaf_Mold",
    "Tomato two spotted spider mites leaf": "Tomato___Spider_mites Two-spotted_spider_mite",
}
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def collect(folders, classes, plantdoc):
    items = []
    for folder in folders:
        for d in sorted(Path(folder).iterdir()):
            if not d.is_dir():
                continue
            label = PLANTDOC.get(d.name) if plantdoc else d.name
            if label not in classes:
                print(f"skipping folder '{d.name}' (not one of the model's classes)")
                continue
            items += [(f, label) for f in sorted(d.iterdir()) if f.suffix.lower() in EXTS]
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--arch", default="mobilenetv3")
    ap.add_argument("--plantdoc", action="store_true")
    ap.add_argument("--name", default="field")
    args = ap.parse_args()

    mdir = ROOT / "models" / args.arch
    meta = json.loads((mdir / "metrics.json").read_text())
    classes = meta["classes"]
    model = keras.models.load_model(mdir / "model.keras")
    items = collect(args.folders, classes, args.plantdoc)
    if not items:
        sys.exit("no labelled photos found")

    arrs, ys, fracs, paths = [], [], [], []
    for f, label in items:
        try:
            arr = to_array(Image.open(f).convert("RGB"))
        except Exception as e:
            print(f"cannot read {f}: {e}")
            continue
        arrs.append(arr)
        ys.append(classes.index(label))
        fracs.append(plant_fraction(arr))
        paths.append(f)
    x, y, fracs = np.stack(arrs), np.array(ys), np.array(fracs)
    probs = model.predict(x, batch_size=32, verbose=0)
    pred, conf = probs.argmax(1), probs.max(1)
    top3 = np.argsort(probs, 1)[:, ::-1][:, :3]
    sure = (fracs >= MIN_PLANT_FRACTION) & (conf >= MIN_CONFIDENCE)

    present = sorted(set(y.tolist()))
    acc = float((pred == y).mean())
    m = {
        "dataset": args.name,
        "model": args.arch,
        "n_photos": int(len(y)),
        "n_classes": len(present),
        "accuracy_all": round(acc, 4),
        "top3_accuracy": round(float(np.mean([y[i] in top3[i] for i in range(len(y))])), 4),
        "macro_f1": round(float(f1_score(y, pred, labels=present, average="macro")), 4),
        "answered_share": round(float(sure.mean()), 4),
        "accuracy_when_answered": round(float((pred[sure] == y[sure]).mean()), 4) if sure.any() else None,
        "lab_test_accuracy": meta["test_accuracy"],
    }
    out = mdir / f"field_{args.name}"
    out.mkdir(exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(m, indent=2))
    names = [classes[i] for i in present]
    (out / "report.txt").write_text(classification_report(
        y, pred, labels=present, target_names=names, digits=3, zero_division=0))
    cm = confusion_matrix(y, pred, labels=list(range(len(classes))))
    save_confusion(cm, classes, out / "confusion_matrix.png")
    with open(out / "predictions.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "true", "predicted", "confidence", "plant_fraction", "app_answer"])
        for i, p in enumerate(paths):
            w.writerow([str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p),
                        classes[y[i]], classes[pred[i]], round(float(conf[i]), 3),
                        round(float(fracs[i]), 3), "answer" if sure[i] else "not sure"])
    print(json.dumps(m, indent=2))
    print((out / "report.txt").read_text())


if __name__ == "__main__":
    main()
