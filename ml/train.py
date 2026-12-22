"""Steps 3-4: train and evaluate a model on the PlantVillage splits.

The backbone (pretrained on ImageNet) is frozen. Its pooled features are
computed once and cached, then only the small classifier head is trained. This makes
training fast enough for a CPU.

Usage:
    python ml/train.py --arch mobilenetv3
    python ml/train.py --arch efficientnet
    python ml/train.py --arch resnet50

Outputs in models/<arch>/: model.keras, metrics.json, confusion_matrix.png,
classification_report.txt
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np
import keras
import tensorflow as tf
from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, precision_recall_fscore_support)

from model_lib import IMG_SIZE, assemble, make_backbone, make_head

ROOT = Path(__file__).resolve().parent.parent
SPLIT = ROOT / "data" / "split"
SEED = 42


def load_split(name, classes):
    return keras.utils.image_dataset_from_directory(
        SPLIT / name, labels="inferred", label_mode="int", class_names=classes,
        image_size=(IMG_SIZE, IMG_SIZE), batch_size=32, shuffle=False)


def extract(ds, preprocess, backbone, augment=None):
    feats, labels = [], []
    for x, y in ds:
        if augment is not None:
            x = augment(x, training=True)
        fmap = backbone(preprocess(x), training=False)
        feats.append(tf.reduce_mean(fmap, axis=(1, 2)).numpy())  # GAP
        labels.append(y.numpy())
    return np.concatenate(feats), np.concatenate(labels)


def field_features(folders, classes, preprocess, backbone, augment, copies):
    """Features for labelled field photos: one clean pass + `copies` augmented."""
    from eval_field import collect
    from PIL import Image
    items = []
    for folder in folders:
        items += collect([folder], classes, plantdoc=True) + collect([folder], classes, plantdoc=False)
    xs = np.stack([np.asarray(Image.open(f).convert("RGB").resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR),
                              dtype=np.float32) for f, _ in items])
    ys = np.array([classes.index(l) for _, l in items])
    ds = tf.data.Dataset.from_tensor_slices((xs, ys)).batch(32)
    feats, labels = extract(ds, preprocess, backbone)
    for _ in range(copies):
        fa, la = extract(ds, preprocess, backbone, augment)
        feats, labels = np.concatenate([feats, fa]), np.concatenate([labels, la])
    print(f"field photos: {len(items)} images -> {len(labels)} training rows")
    return feats, labels


def save_confusion(cm, classes, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    short = [c.replace("___", ": ").replace("_", " ")[:28] for c in classes]
    fig, ax = plt.subplots(figsize=(11, 9))
    ax.imshow(cm, cmap="Greens")
    ax.set_xticks(range(len(classes)), short, rotation=60, ha="right", fontsize=8)
    ax.set_yticks(range(len(classes)), short, fontsize=8)
    for i in range(len(classes)):
        for j in range(len(classes)):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=7,
                        color="white" if cm[i, j] > cm.max() / 2 else "black")
    ax.set_xlabel("Predicted")
    ax.set_ylabel("True")
    ax.set_title("Confusion matrix (test set)")
    fig.tight_layout()
    fig.savefig(path, dpi=130)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", default="mobilenetv3",
                    choices=["mobilenetv3", "efficientnet", "resnet50"])
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--aug-copies", type=int, default=1,
                    help="extra augmented passes over the training set")
    ap.add_argument("--field-train", nargs="*", default=[],
                    help="folders of labelled field photos to add to training "
                         "(<folder>/<class>/<photo>; PlantDoc names are mapped)")
    ap.add_argument("--field-aug-copies", type=int, default=3,
                    help="augmented passes over the field photos (they are few)")
    ap.add_argument("--out", default=None, help="output folder name (default: arch)")
    args = ap.parse_args()
    keras.utils.set_random_seed(SEED)

    classes = json.loads((SPLIT / "classes.json").read_text())
    out = ROOT / "models" / (args.out or args.arch)
    out.mkdir(parents=True, exist_ok=True)

    backbone, preprocess = make_backbone(args.arch)
    augment = keras.Sequential([
        keras.layers.RandomFlip("horizontal_and_vertical"),
        keras.layers.RandomRotation(0.15),
        keras.layers.RandomZoom(0.15),
        keras.layers.RandomBrightness(0.2, value_range=(0, 255)),
        keras.layers.RandomContrast(0.2),
    ])

    t0 = time.time()
    train_ds = load_split("train", classes)
    xtr, ytr = extract(train_ds, preprocess, backbone)
    for _ in range(args.aug_copies):
        xa, ya = extract(train_ds, preprocess, backbone, augment)
        xtr, ytr = np.concatenate([xtr, xa]), np.concatenate([ytr, ya])
    if args.field_train:
        xf, yf = field_features(args.field_train, classes, preprocess, backbone,
                                augment, args.field_aug_copies)
        xtr, ytr = np.concatenate([xtr, xf]), np.concatenate([ytr, yf])
    xva, yva = extract(load_split("val", classes), preprocess, backbone)
    xte, yte = extract(load_split("test", classes), preprocess, backbone)
    print(f"features: train {xtr.shape} val {xva.shape} test {xte.shape} "
          f"({time.time() - t0:.0f}s)")

    # balance classes (e.g. Potato healthy has few images)
    counts = np.bincount(ytr, minlength=len(classes))
    class_weight = {i: len(ytr) / (len(classes) * c) for i, c in enumerate(counts)}

    head = make_head(xtr.shape[1], len(classes))
    head.compile(optimizer=keras.optimizers.Adam(1e-3),
                 loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    head.fit(xtr, ytr, validation_data=(xva, yva), epochs=args.epochs,
             batch_size=64, class_weight=class_weight, verbose=2,
             callbacks=[keras.callbacks.EarlyStopping(
                 monitor="val_accuracy", patience=6, restore_best_weights=True)])

    probs = head.predict(xte, verbose=0)
    pred = probs.argmax(1)
    acc = accuracy_score(yte, pred)
    p, r, f1, _ = precision_recall_fscore_support(yte, pred, average="macro")
    cm = confusion_matrix(yte, pred)

    model = assemble(backbone, preprocess, head)
    model_path = out / "model.keras"
    model.save(model_path)

    # speed: average time per single image on this CPU
    dummy = tf.random.uniform((1, IMG_SIZE, IMG_SIZE, 3), 0, 255)
    model(dummy)
    t = time.time()
    for _ in range(20):
        model(dummy, training=False)
    ms = (time.time() - t) / 20 * 1000

    metrics = {
        "arch": args.arch,
        "test_accuracy": round(acc, 4),
        "macro_precision": round(p, 4),
        "macro_recall": round(r, 4),
        "macro_f1": round(f1, 4),
        "params_millions": round(model.count_params() / 1e6, 2),
        "model_size_mb": round(model_path.stat().st_size / 1e6, 1),
        "cpu_ms_per_image": round(ms, 1),
        "n_test_images": int(len(yte)),
        "classes": classes,
    }
    (out / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (out / "classification_report.txt").write_text(
        classification_report(yte, pred, target_names=classes, digits=3))
    save_confusion(cm, classes, out / "confusion_matrix.png")
    print(json.dumps({k: v for k, v in metrics.items() if k != "classes"}, indent=2))


if __name__ == "__main__":
    main()
