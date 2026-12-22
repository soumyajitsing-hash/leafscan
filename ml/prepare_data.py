"""Step 2: build train/val/test splits from PlantVillage.

Images are linked (not copied) into data/split/{train,val,test}/<class>/.
Each class is capped at MAX_PER_CLASS images so training fits on a CPU.

Usage: python ml/prepare_data.py
"""
import json
import os
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "pv" / "raw" / "color"
DST = ROOT / "data" / "split"
MAX_PER_CLASS = 600
SPLITS = {"train": 0.70, "val": 0.15, "test": 0.15}
SEED = 42


def main():
    random.seed(SEED)
    classes = sorted(d.name for d in SRC.iterdir() if d.is_dir())
    counts = {}
    for cls in classes:
        files = sorted(p for p in (SRC / cls).iterdir()
                       if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
        random.shuffle(files)
        files = files[:MAX_PER_CLASS]
        n = len(files)
        n_train = int(n * SPLITS["train"])
        n_val = int(n * SPLITS["val"])
        parts = {
            "train": files[:n_train],
            "val": files[n_train:n_train + n_val],
            "test": files[n_train + n_val:],
        }
        counts[cls] = {}
        for split, items in parts.items():
            out = DST / split / cls
            out.mkdir(parents=True, exist_ok=True)
            for f in items:
                link = out / f.name
                if not link.exists():
                    os.symlink(f, link)
            counts[cls][split] = len(items)

    (DST / "classes.json").write_text(json.dumps(classes, indent=2))
    print(f"{'class':55s} train  val test")
    for cls, c in counts.items():
        print(f"{cls:55s} {c['train']:5d} {c['val']:4d} {c['test']:4d}")
    tot = {s: sum(c[s] for c in counts.values()) for s in SPLITS}
    print(f"{'TOTAL':55s} {tot['train']:5d} {tot['val']:4d} {tot['test']:4d}")


if __name__ == "__main__":
    main()
